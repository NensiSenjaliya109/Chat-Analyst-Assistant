import os
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import our backend engine modules
from backend.parser import parse_chat_log, split_into_sessions
from backend.analyzer import analyze_session_intelligence
from backend.database import (
    add_document_to_vector_store,
    query_vector_store,
    generate_chat_summary,
    query_rag_chatbot
)

app = FastAPI(title="Chat Analyst Backend")

# Enable CORS for local browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Request Models
class SummarizeRequest(BaseModel):
    chat_log: str
    api_key: Optional[str] = None

class QueryRequest(BaseModel):
    question: str
    session_id: str
    api_key: Optional[str] = None

@app.post("/api/analyze-chat")
async def analyze_chat(
    file: Optional[UploadFile] = File(None),
    chat_text: Optional[str] = Form(None)
):
    """
    Ingests WhatsApp chat logs (either uploaded file or pasted text),
    runs the regex parser, groups messages into sessions, and analyzes
    them for PII, keywords, sentiments, topic clusters, and intent.
    """
    raw_log_content = ""
    
    # 1. Read input data
    if file:
        try:
            bytes_content = await file.read()
            # Try decoding as UTF-8, fallback to Latin-1 for standard text exports
            try:
                raw_log_content = bytes_content.decode("utf-8")
            except UnicodeDecodeError:
                raw_log_content = bytes_content.decode("latin-1")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")
    elif chat_text:
        raw_log_content = chat_text
    else:
        raise HTTPException(status_code=400, detail="No chat log data provided. Upload a file or paste text.")

    if not raw_log_content.strip():
        raise HTTPException(status_code=400, detail="Provided chat log content is empty.")

    # 2. Parse raw text into message list
    parsed_messages = parse_chat_log(raw_log_content)
    if not parsed_messages:
        return {
            "status": "success",
            "sessions": []
        }

    # 3. Group messages into session threads (gap > 1 hour)
    sessions = split_into_sessions(parsed_messages)

    # 4. Analyze each session thread for metrics & security compliance
    analyzed_sessions = []
    for sess in sessions:
        analyzed_sess = analyze_session_intelligence(sess)
        analyzed_sessions.append(analyzed_sess)

    return {
        "status": "success",
        "sessions": analyzed_sessions
    }

@app.post("/api/upload-kb")
async def upload_kb(file: UploadFile = File(...)):
    """
    Ingests Knowledge Base document, reads its text, chunks it,
    and indexes it in the local ChromaDB vector database.
    """
    filename = file.filename
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    
    if ext not in ["txt", "md", "csv", "pdf"]:
        raise HTTPException(status_code=400, detail="Unsupported file extension. Please upload .txt, .md, .csv, or .pdf files.")
        
    try:
        bytes_content = await file.read()
        
        # If it is a PDF file, check if pypdf is installed to extract text,
        # otherwise raise instructions to upload text-based alternatives.
        if ext == "pdf":
            try:
                import pypdf
                from io import BytesIO
                pdf_reader = pypdf.PdfReader(BytesIO(bytes_content))
                text_content = ""
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"
            except ImportError:
                raise HTTPException(
                    status_code=400,
                    detail="PDF parsing requires the 'pypdf' package. Please install it ('pip install pypdf') or upload a plain .txt/.md file instead."
                )
        else:
            # Text based formats (TXT, MD, CSV)
            try:
                text_content = bytes_content.decode("utf-8")
            except UnicodeDecodeError:
                text_content = bytes_content.decode("latin-1")
                
        if not text_content.strip():
            raise HTTPException(status_code=400, detail="The uploaded document contains no readable text.")

        # Chunk and insert to ChromaDB collection
        num_chunks = add_document_to_vector_store(text_content, filename)
        
        return {
            "status": "success",
            "filename": filename,
            "message": f"Successfully chunked into {num_chunks} items and stored in Chroma database."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

@app.post("/api/summarize-thread")
async def summarize_thread(request: SummarizeRequest):
    """
    Generates a thread summary utilizing Groq completions model: openai/gpt-oss-120b.
    """
    api_key = request.api_key or os.getenv("GROQ_API_KEY")
    if not api_key or not api_key.strip() or "your_actual_key" in api_key:
        raise HTTPException(
            status_code=400, 
            detail="Groq API key is not configured. Please set GROQ_API_KEY in the project's .env file."
        )
        
    try:
        summary_text = generate_chat_summary(request.chat_log, api_key)
        return {
            "status": "success",
            "summary": summary_text
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Groq API error: {str(e)}")

@app.post("/api/query-rag")
async def query_rag(request: QueryRequest):
    """
    Queries ChromaDB for vector matches, retrieves context source passages,
    and prompts Groq completions using: openai/gpt-oss-120b.
    """
    api_key = request.api_key or os.getenv("GROQ_API_KEY")
    if not api_key or not api_key.strip() or "your_actual_key" in api_key:
        raise HTTPException(
            status_code=400, 
            detail="Groq API key is not configured. Please set GROQ_API_KEY in the project's .env file."
        )
        
    try:
        # 1. Fast-path: Intercept basic greetings so the bot acts like ChatGPT
        # instead of searching the DB for a customer support welcome menu
        q_lower = request.question.strip().lower()
        greetings = ["hi", "hii", "hello", "hey", "how are you", "good morning", "good evening"]
        if q_lower in greetings or (len(q_lower) < 10 and any(g in q_lower for g in greetings)):
            return {
                "status": "success",
                "answer": "Hi! How can I help you today? Please paste your chat history here so I can analyze it and extract the POC details for you.",
                "sources": []
            }

        # 2. Search ChromaDB vector store
        matched_sources = query_vector_store(request.question, n_results=3)
        context_chunks = [s["content"] for s in matched_sources]
        
        # 2. Query Groq with context
        answer_text = query_rag_chatbot(request.question, context_chunks, api_key)
        
        return {
            "status": "success",
            "answer": answer_text,
            "sources": matched_sources
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG execution error: {str(e)}")

@app.on_event("startup")
async def startup_event():
    """
    Event handler running on FastAPI startup to automatically
    scan and index local documents inside the 'knowledge_base' folder.
    """
    from backend.database import index_local_knowledge_base
    index_local_knowledge_base()

# Mount Static Frontend
if os.path.exists("frontend"):
    app.mount("/", StaticFiles(directory="frontend", html=True), name="static")
else:
    print("Warning: Static frontend directory not found.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)

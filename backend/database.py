import os
import time
import chromadb
from groq import Groq
from typing import List, Dict, Any
from google import genai
from google.genai import types

# ==========================================================
# GEMINI EMBEDDING CONFIGURATION
# Model: gemini-embedding-exp-03-07  (Gemini Embedding 2)
# Output dimensions: 3072 per vector — rich semantic embeddings
# SDK: google-genai (new official SDK, not deprecated google.generativeai)
# ==========================================================
GEMINI_EMBEDDING_MODEL = "gemini-embedding-2"

# Load Gemini API key from environment
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Create a reusable Gemini client
_gemini_client = None

def _get_gemini_client():
    """
    Returns a cached Gemini client using GEMINI_API_KEY from .env.
    Explicitly removes any system-level GOOGLE_API_KEY to prevent
    the google.genai SDK from picking up the wrong key.
    """
    global _gemini_client
    if _gemini_client is None:
        # Remove system GOOGLE_API_KEY to avoid conflict with our GEMINI_API_KEY
        os.environ.pop("GOOGLE_API_KEY", None)
        key = os.getenv("GEMINI_API_KEY", "")
        if not key or key == "your_gemini_api_key_here":
            raise RuntimeError(
                "GEMINI_API_KEY is not set in your .env file.\n"
                "Get a free key at: https://aistudio.google.com/app/apikey\n"
                "Then set: GEMINI_API_KEY=your_actual_key"
            )
        _gemini_client = genai.Client(api_key=key)
        print(f"[OK] Gemini client initialized - model: {GEMINI_EMBEDDING_MODEL}")
    return _gemini_client


# ==========================================================
# EMBEDDING FUNCTIONS  (called manually — NEVER registered on ChromaDB)
# ==========================================================
def compute_embeddings(texts: List[str], task_type: str = "RETRIEVAL_DOCUMENT") -> List[List[float]]:
    """
    Generates real semantic embeddings using Google Gemini Embedding 2.
    - task_type='RETRIEVAL_DOCUMENT'  when indexing KB chunks
    - task_type='RETRIEVAL_QUERY'     when embedding a search query
    Processes in batches of 50 texts per call to stay under free-tier
    rate limit of 100 requests/minute. Automatically waits and retries
    on 429 RESOURCE_EXHAUSTED responses.
    """
    client = _get_gemini_client()
    all_embeddings = []

    # Stay well under the 100 req/min free tier by using batch_size=50
    batch_size = 50
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = client.models.embed_content(
                    model=GEMINI_EMBEDDING_MODEL,
                    contents=batch,
                    config=types.EmbedContentConfig(task_type=task_type),
                )
                batch_vectors = [e.values for e in response.embeddings]
                all_embeddings.extend(batch_vectors)
                break  # success — move to next batch
            except Exception as e:
                err_str = str(e)
                # Handle 429 rate limit: wait 65s and retry
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    wait_secs = 65
                    print(f"  [Rate limit] Waiting {wait_secs}s before retry (attempt {attempt+1}/{max_retries})...")
                    time.sleep(wait_secs)
                    if attempt == max_retries - 1:
                        raise RuntimeError(f"Gemini rate limit exceeded after {max_retries} retries: {err_str}")
                else:
                    raise RuntimeError(f"Gemini embedding API error on batch {i//batch_size + 1}: {err_str}")

        # Small pause between successful batches to avoid hitting rate limits
        if i + batch_size < len(texts):
            time.sleep(1.5)

    return all_embeddings


def compute_query_embedding(query: str) -> List[float]:
    """
    Generates a single Gemini semantic embedding for a search query.
    Uses RETRIEVAL_QUERY task type (optimized for asymmetric search).
    """
    client = _get_gemini_client()
    response = client.models.embed_content(
        model=GEMINI_EMBEDDING_MODEL,
        contents=query,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )
    return response.embeddings[0].values


# ==========================================================
# CHROMADB SETUP
# NO embedding_function registered — all vectors pre-computed via Gemini.
# ==========================================================
DB_DIR = os.path.join("backend", "chroma_db")
os.makedirs(DB_DIR, exist_ok=True)

chroma_client = chromadb.PersistentClient(path=DB_DIR)
# No embedding_function= — ChromaDB is used purely as a vector store
collection = chroma_client.get_or_create_collection(name="knowledge_base")


# ==========================================================
# TEXT CHUNKING
# ==========================================================
def split_text_into_chunks(text: str, chunk_size: int = 600, overlap: int = 150) -> List[str]:
    """
    Splits document text into overlapping chunks (~chunk_size chars each)
    to preserve sentence context across chunk boundaries.
    """
    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += (chunk_size - overlap)

    return chunks


# ==========================================================
# VECTOR STORE OPERATIONS
# ==========================================================
def add_document_to_vector_store(text: str, source_name: str) -> int:
    """
    Chunks the document text, generates Gemini Embedding 2 vectors,
    and upserts into ChromaDB using explicit embeddings= parameter.
    ChromaDB stores the raw vectors and never calls any embedding function.
    """
    chunks = split_text_into_chunks(text)
    if not chunks:
        return 0

    ids = [f"{source_name}_chunk_{i}" for i in range(len(chunks))]
    
    # Check if these chunks already exist to avoid redundant API calls on startup
    existing = collection.get(ids=ids)
    if existing and existing["ids"] and len(existing["ids"]) == len(chunks):
        print(f"  >> Skipping embedding: {len(chunks)} chunks from '{source_name}' are already in the database.")
        return len(chunks)

    print(f"  >> Generating Gemini embeddings for {len(chunks)} chunks from '{source_name}'...")
    embeddings = compute_embeddings(chunks, task_type="RETRIEVAL_DOCUMENT")

    metadatas = [{"source": source_name} for _ in range(len(chunks))]

    # Upsert with explicit embeddings — no internal embedding dispatch ever happens
    collection.upsert(
        documents=chunks,
        embeddings=embeddings,
        ids=ids,
        metadatas=metadatas,
    )
    return len(chunks)


def query_vector_store(query_text: str, n_results: int = 3) -> List[Dict[str, Any]]:
    """
    Computes a Gemini query embedding for the question, then performs
    pure vector similarity search via ChromaDB query_embeddings= path.
    ChromaDB never calls any embedding function internally.
    """
    if collection.count() == 0:
        return []

    # Embed the query with Gemini (RETRIEVAL_QUERY task type)
    query_vector = compute_query_embedding(query_text)

    results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(n_results, collection.count()),
    )

    retrieved_sources = []
    if results and "documents" in results and results["documents"]:
        documents = results["documents"][0]
        metadatas = results["metadatas"][0] if "metadatas" in results else []

        for idx, doc in enumerate(documents):
            source = metadatas[idx]["source"] if idx < len(metadatas) else "Unknown Document"
            retrieved_sources.append({"source": source, "content": doc})

    return retrieved_sources


# ==========================================================
# GROQ LLM — CHAT SUMMARY + RAG CHATBOT
# ==========================================================
def generate_chat_summary(chat_log: str, api_key: str) -> str:
    """
    Retrieves relevant KB context via Gemini-powered vector search,
    then asks Groq (openai/gpt-oss-120b) to summarize the chat log
    and evaluate KB compliance.
    """
    query_snippet = chat_log[:500] if len(chat_log) > 500 else chat_log
    matched_sources = []
    try:
        matched_sources = query_vector_store(query_snippet, n_results=3)
    except Exception as e:
        print(f"Warning: Vector retrieval failed: {e}")

    if matched_sources:
        context_text = "\n\n".join(
            [f"Source: {s['source']}\n{s['content']}" for s in matched_sources]
        )
    else:
        context_text = "No relevant knowledge base guidelines found."

    client = Groq(api_key=api_key)
    prompt = (
        "You are an expert QA Support Analyst. Analyze the chat transcript and cross-reference the Knowledge Base to produce a formal QA report.\n"
        "You MUST output your analysis EXACTLY in this format with markdown tables. Do not deviate.\n\n"
        "## 1. Point of Contact (POC) Details\n"
        "| Field | Information |\n"
        "|---|---|\n"
        "| **Full Name** | [Extract from chat] |\n"
        "| **Phone Number** | [Extract from chat] |\n"
        "| **Email ID** | [Extract from chat] |\n"
        "| **Ticket Numbers Mentioned** | <ul><li>**#ID** - Description (Status)</li></ul> (MUST use HTML list tags for multiple tickets) |\n"
        "| **Primary Issue(s)** | <ul><li>Issue description</li></ul> (MUST use HTML list tags for multiple issues) |\n"
        "| **Priority Levels** | [Assign priorities to tickets] |\n\n"
        "## 2. Evaluation Against Knowledge Base (KB)\n"
        "| KB Procedure | Bot Action | Compliance |\n"
        "|---|---|---|\n"
        "| [KB Rule/Checklist Name] | [What the bot actually did] | [✅ Compliant / ❌ Non-compliant / ⚠️ Partial] |\n\n"
        "## 3. Agent (Bot) Performance\n"
        "**Strengths**\n"
        "- [Bullet points of what the bot did right]\n"
        "**Areas for Improvement**\n"
        "- [Bullet points of deviations or missed steps]\n\n"
        "## 4. Resolution Status\n"
        "| Ticket | Current Status | Resolution |\n"
        "|---|---|---|\n"
        "| [Ticket #] | [Open/Closed/etc] | [Next steps or final outcome] |\n\n"
        "---\n"
        "RULES:\n"
        "- Use markdown tables for sections 1, 2, and 4.\n"
        "- Flag bot deviations from KB clearly with ❌ in section 2.\n"
        "- 'Cannot close ticket' = system limit, not bot error.\n"
        "- Do NOT output any conversational sign-offs, closing statements, or offers for further assistance at the end of the report.\n"
    )

    completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"Here is the WhatsApp Chat Log:\n{chat_log}"},
        ],
        model="openai/gpt-oss-120b",
        temperature=0.2,
    )
    return completion.choices[0].message.content


def query_rag_chatbot(question: str, context_chunks: List[str], api_key: str) -> str:
    """
    Constructs a RAG prompt from retrieved Gemini-embedded KB context
    and queries Groq LLM for a professional, polished grounded answer.
    """
    client = Groq(api_key=api_key)
    context_text = "\n\n".join(context_chunks)

    system_prompt = (
        "You are an expert QA Support Analyst and Senior Support Specialist. "
        "You have access to the company's Knowledge Base Context below.\n\n"
        "Depending on the user's input, follow one of these THREE behaviors:\n\n"
        "SCENARIO A: The user says a basic greeting or conversational phrase (e.g., 'hello', 'hi', 'how are you', 'hey').\n"
        "1. Respond in a friendly, conversational manner like a helpful AI assistant.\n"
        "2. State something like: 'Hi, how can I help you today? Please paste or upload your chat history so I can analyze it and extract the POC details for you.'\n\n"
        "SCENARIO B: The user provides a Customer Support Chat History (a conversation between a user/agent).\n"
        "You are an expert QA Support Analyst. Analyze the chat transcript and cross-reference the Knowledge Base to produce a formal QA report.\n"
        "You MUST output your analysis EXACTLY in this format with markdown tables. Do not deviate.\n\n"
        "## 1. Point of Contact (POC) Details\n"
        "| Field | Information |\n"
        "|---|---|\n"
        "| **Full Name** | [Extract from chat] |\n"
        "| **Phone Number** | [Extract from chat] |\n"
        "| **Email ID** | [Extract from chat] |\n"
        "| **Ticket Numbers Mentioned** | <ul><li>**#ID** - Description (Status)</li></ul> (MUST use HTML list tags for multiple tickets) |\n"
        "| **Primary Issue(s)** | <ul><li>Issue description</li></ul> (MUST use HTML list tags for multiple issues) |\n"
        "| **Priority Levels** | [Assign priorities to tickets] |\n\n"
        "## 2. Evaluation Against Knowledge Base (KB)\n"
        "| KB Procedure | Bot Action | Compliance |\n"
        "|---|---|---|\n"
        "| [KB Rule/Checklist Name] | [What the bot actually did] | [✅ Compliant / ❌ Non-compliant / ⚠️ Partial] |\n\n"
        "## 3. Agent (Bot) Performance\n"
        "**Strengths**\n"
        "- [Bullet points of what the bot did right]\n"
        "**Areas for Improvement**\n"
        "- [Bullet points of deviations or missed steps]\n\n"
        "## 4. Resolution Status\n"
        "| Ticket | Current Status | Resolution |\n"
        "|---|---|---|\n"
        "| [Ticket #] | [Open/Closed/etc] | [Next steps or final outcome] |\n\n"
        "---\n"
        "RULES FOR SCENARIO B:\n"
        "- Use markdown tables for sections 1, 2, and 4.\n"
        "- Flag bot deviations from KB clearly with ❌ in section 2.\n"
        "- 'Cannot close ticket' = system limit, not bot error.\n"
        "- Do NOT output any conversational sign-offs, closing statements, or offers for further assistance at the end of the report.\n\n"
        "SCENARIO C: The user asks a direct support question.\n"
        "1. Answer the question professionally and clearly, referring ONLY to the Knowledge Base context.\n"
        "2. Structure your response with clear numbered steps if listing actions.\n"
        "3. If the answer is not in the context, politely state you don't have that information.\n\n"
        "RESPONSE FORMATTING GUIDELINES:\n"
        "- Use formal enterprise tone throughout. No casual language.\n"
        "- Use standard markdown formatting (e.g., bolding, bullet points, and headers).\n"
        "- For Scenario B (POC Report), strictly follow the section headers and include the compliance emojis (✅, ❌, ⚠️) to flag gaps clearly.\n\n"
        f"Knowledge Base Context:\n{context_text}"
    )

    completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        model="openai/gpt-oss-120b",
        temperature=0.3,
    )
    return completion.choices[0].message.content


# ==========================================================
# STARTUP AUTO-INDEXER
# ==========================================================
def index_local_knowledge_base():
    """
    Scans the 'knowledge_base/' folder at server startup.
    Generates Gemini embeddings for every supported file
    (.txt, .md, .csv, .pdf) and upserts into ChromaDB.
    """
    kb_dir = "knowledge_base"
    if not os.path.exists(kb_dir):
        os.makedirs(kb_dir, exist_ok=True)
        print(f"Created knowledge_base directory: {kb_dir}")
        return

    files = [f for f in os.listdir(kb_dir) if os.path.isfile(os.path.join(kb_dir, f))]
    if not files:
        print(f"Knowledge base directory '{kb_dir}' is empty.")
        return

    print(f"Scanning '{kb_dir}' - embedding with Gemini Embedding 2...")
    for filename in files:
        filepath = os.path.join(kb_dir, filename)
        ext = filename.split(".")[-1].lower() if "." in filename else ""

        if ext not in ["txt", "md", "csv", "pdf"]:
            continue

        try:
            text_content = ""
            if ext == "pdf":
                try:
                    import pypdf
                    with open(filepath, "rb") as f:
                        pdf_reader = pypdf.PdfReader(f)
                        for page in pdf_reader.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text_content += page_text + "\n"
                except ImportError:
                    print(f"  Error: pypdf not installed — cannot parse '{filename}'.")
                    continue
            else:
                for encoding in ("utf-8", "latin-1"):
                    try:
                        with open(filepath, "r", encoding=encoding) as f:
                            text_content = f.read()
                        break
                    except UnicodeDecodeError:
                        continue

            if not text_content.strip():
                print(f"  Skipping empty file: {filename}")
                continue

            num_chunks = add_document_to_vector_store(text_content, filename)
            print(f"  [OK] Indexed '{filename}' - {num_chunks} chunks embedded with Gemini and stored.")

        except Exception as e:
            print(f"  [FAIL] Failed to index '{filename}': {str(e)}")

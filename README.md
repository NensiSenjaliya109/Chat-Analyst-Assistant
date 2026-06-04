# 🕵️ Chat Analyst - WhatsApp Intelligence

Welcome to **Chat Analyst Assistant**, an advanced AI-powered QA Sandbox and Log Analyzer. This application ingests customer support chats, parses them, and leverages cutting-edge LLMs (Large Language Models) to extract insights, flag compliance issues, and generate hyper-structured Quality Assurance (QA) reports.

---

## 🚀 The Flow of the Project

1. **Upload / Paste**: Users upload a WhatsApp chat log file (TXT/CSV/PDF) or paste transcript text directly into the web UI.
2. **Local Parsing**: The backend (`FastAPI`) runs regex-based parsers to chunk the conversation into structured message objects, separating them by timestamps to identify discrete sessions.
3. **Knowledge Base (RAG)**: Users can upload PDF SOPs/Checklists. The backend creates vector embeddings (using Google Gemini API) and stores them in a local ChromaDB database.
4. **AI QA Analysis**: The parsed session is sent to the LLM (via Groq API) along with relevant Knowledge Base procedures. The LLM performs a strict checklist evaluation, identifying issues and grading bot compliance.
5. **Real-time Feedback**: The beautifully structured Markdown QA report is streamed back to the frontend, complete with charts, sentiment analysis, and a persistent history sidebar.

---

## 🔑 API Keys & AI Models Used

This project relies on two separate APIs to maintain high speed and accuracy:

1. **Groq API (`GROQ_API_KEY`)**
   - **Use Case**: Powers the main LLM analysis and chat reasoning.
   - **Model Used**: `openai/gpt-oss-120b` (Extremely fast, highly capable of outputting strict JSON and markdown tables).
2. **Google Gemini API (`GEMINI_API_KEY`)**
   - **Use Case**: Used strictly for generating text embeddings. It vectorizes the Knowledge Base SOPs so the backend can perform semantic searches.
   - **Model Used**: `models/embedding-001` (via `google-genai`).

> **Note**: Both of these keys must be placed inside your `.env` file at the root of the project.

---

## ✨ Best Features of the Frontend

The frontend is built using Vanilla JS, HTML, and CSS to remain lightweight while offering a premium, "Grok-inspired" dark-mode aesthetic. 

- **Live QA Sandbox**: A dedicated sandbox where you can chat naturally or paste raw transcripts to watch the AI stream back a structured QA table in real time.
- **Persistent Local History**: Every chat you have is automatically saved to your browser's `localStorage`. Refreshing the page keeps your history perfectly intact.
- **Smart Auto-naming**: Chat sessions automatically rename themselves using the first 32 characters of your initial query.
- **Real-Time Sidebar Search**: A built-in search bar allows you to instantly filter through your past QA sessions.
- **Clean State Management**: Deleting an active history item seamlessly auto-switches to the next available chat, or gives you a fresh UI slate.
- **Interactive Analytics**: Powered by Chart.js, the dashboard dynamically displays volume trends and peak hour graphs based on the uploaded data.

---

## 💻 How to Run the Project (For Beginners)

Follow these steps to get the project running on your local Windows machine:

### 1. Clone or Open the Repository
Ensure you have all the files (like `main.py`, `database.py`, `frontend/`, etc.) in your current directory.

### 2. Set Up a Virtual Environment (Recommended)
A virtual environment keeps your project dependencies isolated.
Open PowerShell or Command Prompt in the project folder and run:
```powershell
python -m venv venv
```
Activate the virtual environment:
```powershell
.\venv\Scripts\activate
```
*(You should see `(venv)` appear at the start of your terminal prompt).*

### 3. Install Requirements
With the virtual environment active, install all the required Python packages:
```powershell
pip install -r requirements.txt
```

### 4. Configure API Keys
If it doesn't exist, create a file named `.env` in the root folder and add your keys:
```env
GROQ_API_KEY=your_groq_key_here
GEMINI_API_KEY=your_gemini_key_here
```

### 5. Run the Server
Start the FastAPI backend server using Uvicorn:
```powershell
uvicorn backend.main:app --reload
```

### 6. Open the App
Open your web browser and go to:
[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

---

## 💡 Real Use-Cases & Suggestions

- **Call Center QA Automation**: Automatically ingest hundreds of daily chat transcripts to flag non-compliant agents who skipped necessary verification steps.
- **SOP Testing**: Upload a newly drafted PDF procedure to the Knowledge Base, then run a simulated customer chat in the QA Sandbox to see if the AI successfully retrieves and follows the new rules.
- **PII Leakage Detection**: The built-in regex parsers locally flag phone numbers, emails, and passwords *before* deep analysis, allowing security teams to audit restricted data handling.

**Pro-Tip**: If you ever experience weird UI caching issues while developing the frontend, remember to do a **Hard Refresh** (`Ctrl + F5` on Windows) to force your browser to fetch the latest JavaScript and CSS files!

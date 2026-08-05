# 📊 DataChat AI — Modern React + FastAPI Data Chat Agent

A production-grade, full-stack natural-language-to-SQL chat application. Built with a **React (Vite + Tailwind CSS)** frontend, a **FastAPI** Python REST backend, and **LangGraph** orchestrating **Groq's Llama 3.3 70B**.

> **Portfolio Project**: Demonstrates decoupled microservice architecture, dynamic tabular ingestion (CSV/Excel → SQLite), self-correcting agentic retry loops, and strict SQL security validation.

---

## 🏗️ Architecture Split Overview

```
┌─────────────────────────────────────────────────────────────┐
│                 React Frontend (Vite)                       │
│  - Tailwind CSS Glassmorphism UI                            │
│  - Drag-and-Drop Ingestion Zone                             │
│  - Formatted Data Table Preview                             │
│  - Animated Chat Stream & Collapsible SQL Viewer            │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP JSON (CORS Enabled)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                 FastAPI REST Backend                        │
│  - POST /api/upload  ──► Parses file to isolated SQLite DB  │
│  - POST /api/chat    ──► Executes question in LangGraph    │
│  - GET /api/session  ──► Retrieves metadata & preview table │
│  - DELETE /api/session ──► Cleanly closes SQLite Connection │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│             LangGraph SQL Agent Core (graph.py)              │
│  generate_sql ──► validate_sql ──► execute_sql ──► format   │
└─────────────────────────────────────────────────────────────┘
```

---

## ✨ Key Features

1. **Modern React UI**: Built with React 18, Vite, Tailwind CSS, Lucide icons, and custom glassmorphic styling.
2. **Dynamic Data Ingestion**: Drag-and-drop CSV or Excel (`.xlsx`) files to create isolated in-memory SQLite tables automatically.
3. **LangGraph Self-Correction**: If a SQL query fails, the error message is fed back to Llama 3.3 70B for up to **3 automated retries**.
4. **Strict SQL Validation**: Blocks destructive SQL operations (`DROP`, `DELETE`, `UPDATE`, `ALTER`, `INSERT`, multi-statement queries) after stripping comments.
5. **Rate-Limit Prevention**: Enforces DDL-only schema generation (`sample_rows_in_table_info=0`) and schema truncation caps to stay under Groq's 12,000 TPM limit.

---

## 🛠️ Stack Components

- **Frontend**: React 18, Vite, Tailwind CSS, Lucide Icons, Axios, React Markdown.
- **Backend API**: FastAPI, Uvicorn, Python-Multipart, Pydantic.
- **Orchestration**: LangGraph (`StateGraph`), LangChain.
- **LLM**: Llama 3.3 70B via Groq (`langchain-groq`).
- **Data Engine**: Pandas, OpenPyXL, SQLite (In-Memory).

---

## 🚀 Setup & Run Instructions

### 1. Backend Setup (FastAPI)

1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install backend dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your `.env` file in the root or `backend/` folder:
   ```env
   GROQ_API_KEY=gsk_your_real_groq_api_key_here
   ```
5. Launch the FastAPI server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   The backend API will run at `http://localhost:8000`. You can inspect interactive API docs at `http://localhost:8000/docs`.

---

### 2. Frontend Setup (React + Vite)

1. Open a second terminal and navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```
2. Install Node.js dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Open your browser and navigate to `http://localhost:5173`.

---

## 🧪 Testing the Pipeline

### Backend Unit & Integration Tests
To test node logic and dynamic DB creation without starting the web UI, run:
```bash
python test_agent.py
```

### Manual Verification Flow
1. Open `http://localhost:5173`.
2. Drag and drop any CSV or Excel file.
3. Observe the loading state and the generated table preview.
4. Click **"🚀 Ask Questions"**.
5. Type questions like *"Which category has the highest sales?"* or *"What is the average price?"*.
6. Expand the **"🔍 Generated SQL"** accordion to inspect the exact query executed.
7. Click **"New File"** in the navigation bar to reset the session and upload a new dataset.

---

## 🔒 Security Architecture

- **Comment Stripping**: Removes `--` and `/* */` comments before checking keywords.
- **Word-Boundary Match**: Matches `\bDROP\b`, `\bDELETE\b`, etc., without falsely flagging columns like `update_date`.
- **Session Isolation**: Each uploaded file receives a unique UUID session with its own isolated SQLite in-memory connection.

---

## 📄 License

MIT License.

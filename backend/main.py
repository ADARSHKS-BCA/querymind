"""
main.py — FastAPI REST Backend for SQL Chat Agent

Endpoints:
  - POST /api/upload           Upload CSV or Excel file -> Creates dynamic SQLite DB & session
  - POST /api/chat             Execute natural language question through LangGraph pipeline
  - GET  /api/session/{id}     Retrieve session metadata & preview table
  - DELETE /api/session/{id}   Destroy session & release DB connection
  - GET  /api/health           Health check endpoint
"""

import io
import re
from typing import List, Dict, Any, Optional

import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from graph import run_agent_pipeline
from session_store import session_manager

# ── FastAPI App Init ─────────────────────────────────────────────────────────
app = FastAPI(
    title="SQL Chat Agent API",
    description="Backend API wrapping LangGraph natural language to SQL pipeline",
    version="2.0.0",
)

# ── CORS Middleware ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows React dev server (e.g. http://localhost:5173)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response Schemas ───────────────────────────────────────────────
class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Active session ID from /api/upload")
    question: str = Field(..., description="Natural language question about the dataset")


class ChatResponse(BaseModel):
    answer: str
    sql_query: str
    query_result: str
    retry_count: int
    error: str


class SessionInfoResponse(BaseModel):
    session_id: str
    file_name: str
    table_name: str
    rows: int
    cols: int
    columns: List[str]
    preview: List[Dict[str, Any]]
    schema: str


# ── Helpers ──────────────────────────────────────────────────────────────────
def sanitize_table_name(filename: str) -> str:
    name = filename.rsplit(".", 1)[0] if "." in filename else filename
    name = re.sub(r"[^a-zA-Z0-9]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    if not name or not name[0].isalpha():
        name = "data_" + name
    return name.lower()


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "SQL Chat Agent Backend"}


@app.post("/api/upload", response_model=SessionInfoResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(file: UploadFile = File(...)):
    """Upload CSV or Excel file, parse into Pandas DataFrame, and instantiate SQLite session."""
    filename = file.filename or "data.csv"
    filename_lower = filename.lower()

    if not (filename_lower.endswith(".csv") or filename_lower.endswith(".xlsx") or filename_lower.endswith(".xls")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a .csv or .xlsx file."
        )

    try:
        contents = await file.read()
        file_bytes = io.BytesIO(contents)

        if filename_lower.endswith(".csv"):
            try:
                df = pd.read_csv(file_bytes)
            except UnicodeDecodeError:
                file_bytes.seek(0)
                df = pd.read_csv(file_bytes, encoding="latin-1")
        else:
            df = pd.read_excel(file_bytes, engine="openpyxl")

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not parse file. It may be corrupted or malformed. Error: {str(exc)}"
        )

    if df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty or has no readable columns."
        )

    table_name = sanitize_table_name(filename)
    session = session_manager.create_session(
        file_name=filename,
        table_name=table_name,
        df=df,
    )

    return SessionInfoResponse(
        session_id=session.session_id,
        file_name=session.file_name,
        table_name=session.table_name,
        rows=session.rows,
        cols=session.cols,
        columns=session.columns,
        preview=session.df_preview,
        schema=session.schema,
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process natural language query against session database."""
    session = session_manager.get_session(request.session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_444_NOT_FOUND if hasattr(status, "HTTP_444_NOT_FOUND") else 404,
            detail="Session not found or expired. Please upload your file again."
        )

    if not request.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty."
        )

    try:
        result = run_agent_pipeline(
            question=request.question,
            db=session.db,
            schema=session.schema,
        )

        return ChatResponse(
            answer=result.get("final_answer", "No answer generated."),
            sql_query=result.get("sql_query", ""),
            query_result=result.get("query_result", ""),
            retry_count=result.get("retry_count", 0),
            error=result.get("error", ""),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error executing agent pipeline: {str(exc)}"
        )


@app.get("/api/session/{session_id}", response_model=SessionInfoResponse)
async def get_session_info(session_id: str):
    """Retrieve session details."""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    return SessionInfoResponse(
        session_id=session.session_id,
        file_name=session.file_name,
        table_name=session.table_name,
        rows=session.rows,
        cols=session.cols,
        columns=session.columns,
        preview=session.df_preview,
        schema=session.schema,
    )


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Delete session and close connection."""
    success = session_manager.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"message": "Session cleanly terminated."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

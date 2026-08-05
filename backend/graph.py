"""
graph.py — LangGraph SQL Chat Agent Pipeline

Core agent nodes & graph orchestration:
  1. SQLAgentState — TypedDict state for questions, schema, SQL, results, error, retries
  2. generate_sql_node — Asks Llama 3.3 70B via Groq to write a SELECT query
  3. validate_sql_node — Enforces security (SELECT-only, blocks DROP/DELETE/UPDATE/ALTER/INSERT, strips comments)
  4. execute_sql_node — Runs query against the dynamic SQLDatabase connection
  5. format_answer_node — Converts raw SQL result into natural language response
  6. route_after_validation & route_after_execution — Conditional routing with 3-retry cap
"""

from __future__ import annotations

import re
import time
from typing import TypedDict

from dotenv import load_dotenv
from langchain_community.utilities import SQLDatabase
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph

# ── Environment ──────────────────────────────────────────────────────────────
load_dotenv()

# ── LLM Initialisation ───────────────────────────────────────────────────────
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    max_tokens=1024,
)

# ── Constants ────────────────────────────────────────────────────────────────
MAX_RETRIES = 3
MAX_SCHEMA_CHARS = 6000

FORBIDDEN_SQL_KEYWORDS = [
    "DROP", "DELETE", "UPDATE", "ALTER", "INSERT",
    "TRUNCATE", "CREATE", "REPLACE", "GRANT", "REVOKE",
    "EXEC", "EXECUTE",
]


# ═════════════════════════════════════════════════════════════════════════════
# 1. STATE DEFINITION
# ═════════════════════════════════════════════════════════════════════════════

class SQLAgentState(TypedDict):
    question: str
    schema: str
    sql_query: str
    query_result: str
    error: str
    retry_count: int
    final_answer: str


# ═════════════════════════════════════════════════════════════════════════════
# 2. HELPER UTILITIES
# ═════════════════════════════════════════════════════════════════════════════

def _strip_sql_comments(sql: str) -> str:
    """Strip SQL comments to prevent keyword obfuscation."""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    sql = re.sub(r"--[^\n]*", " ", sql)
    return sql


def _extract_sql(llm_output: str) -> str:
    """Extract raw SQL statement from LLM response."""
    match = re.search(r"```(?:sql)?\s*(.*?)```", llm_output, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    for keyword in ("SELECT", "WITH"):
        idx = llm_output.upper().find(keyword)
        if idx != -1:
            rest = llm_output[idx:]
            semi = rest.find(";")
            if semi != -1:
                return rest[: semi + 1].strip()
            return rest.strip()

    return llm_output.strip()


def _truncate_schema(schema: str) -> str:
    """Cap schema length to stay within LLM token budget."""
    if len(schema) <= MAX_SCHEMA_CHARS:
        return schema
    return schema[:MAX_SCHEMA_CHARS] + "\n\n-- [SCHEMA TRUNCATED — some columns omitted due to size limits]"


def _invoke_llm_with_retry(messages, max_retries: int = 2, delay: float = 4.0):
    """Call ChatGroq with rate-limit retry logic."""
    for attempt in range(max_retries):
        try:
            return llm.invoke(messages)
        except Exception as exc:
            error_str = str(exc)
            is_rate_limit = any(code in error_str for code in ["413", "429", "rate_limit"])
            if is_rate_limit and attempt < max_retries - 1:
                time.sleep(delay)
                continue
            raise


# ═════════════════════════════════════════════════════════════════════════════
# 3. NODE FUNCTIONS
# ═════════════════════════════════════════════════════════════════════════════

def generate_sql_node(state: SQLAgentState) -> dict:
    schema = _truncate_schema(state['schema'])

    system_prompt = (
        "You are an expert SQL analyst. Given a database schema and a user's "
        "question, write a single valid SQLite SELECT query that answers the "
        "question. Return ONLY the SQL query, no explanation.\n\n"
        "Rules:\n"
        "- Use ONLY tables and columns that exist in the schema below.\n"
        "- Always use SELECT — never use INSERT, UPDATE, DELETE, DROP, etc.\n"
        "- If the question cannot be answered from the schema, write a SELECT "
        "that returns an informative message, e.g.: SELECT 'No matching data' AS answer;\n"
        "- Use proper SQLite syntax.\n"
        "- Pay careful attention to exact table and column names.\n\n"
        f"DATABASE SCHEMA:\n{schema}"
    )

    human_parts = [f"Question: {state['question']}"]

    error = state.get("error", "")
    if error and error != "BLOCKED":
        retry_num = state.get("retry_count", 0)
        human_parts.append(
            f"\n⚠ Previous attempt #{retry_num} failed with this error:\n{error}\n"
            "Please fix the SQL query to avoid this error."
        )
        prev_sql = state.get("sql_query", "")
        if prev_sql:
            human_parts.append(f"Failed query was:\n{prev_sql}")

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="\n".join(human_parts)),
    ]

    response = _invoke_llm_with_retry(messages)
    raw_sql = _extract_sql(response.content)

    return {"sql_query": raw_sql}


def validate_sql_node(state: SQLAgentState) -> dict:
    sql = state.get("sql_query", "")
    cleaned = _strip_sql_comments(sql)
    normalized = " ".join(cleaned.upper().split())

    for keyword in FORBIDDEN_SQL_KEYWORDS:
        pattern = rf"\b{keyword}\b"
        if re.search(pattern, normalized):
            return {
                "error": "BLOCKED",
                "final_answer": (
                    f"🚫 Query blocked: Destructive operation (`{keyword}`) detected. "
                    "Only read-only SELECT queries are allowed for safety."
                ),
            }

    stripped = sql.strip().rstrip(";")
    if ";" in stripped:
        return {
            "error": "BLOCKED",
            "final_answer": "🚫 Query blocked: Multiple SQL statements detected. Only single SELECT queries are allowed.",
        }

    return {"error": ""}


def execute_sql_node(state: SQLAgentState, db: SQLDatabase) -> dict:
    sql = state.get("sql_query", "")
    retry_count = state.get("retry_count", 0)

    try:
        if db is None:
            raise RuntimeError("No database connection available.")
        result = db.run(sql)
        return {
            "query_result": str(result),
            "error": "",
        }
    except Exception as exc:
        return {
            "query_result": "",
            "error": str(exc),
            "retry_count": retry_count + 1,
        }


def format_answer_node(state: SQLAgentState) -> dict:
    error = state.get("error", "")
    retry_count = state.get("retry_count", 0)

    if error == "BLOCKED":
        return {}

    if error and retry_count >= MAX_RETRIES:
        return {
            "final_answer": (
                f"😔 Unable to answer after {MAX_RETRIES} retries. "
                f"Last database error:\n\n`{error}`\n\n"
                "Please try rephrasing your question or checking column names."
            )
        }

    question = state.get("question", "")
    sql_query = state.get("sql_query", "")
    query_result = state.get("query_result", "")

    messages = [
        SystemMessage(
            content=(
                "You are a helpful data analyst. The user asked a question, "
                "and a SQL query was executed against their uploaded data to "
                "get the answer. Convert the raw query result into a clear, "
                "natural-language response.\n\n"
                "Rules:\n"
                "- Be concise but informative.\n"
                "- If the result is a table of rows, format it cleanly.\n"
                "- If the result is empty, state that clearly.\n"
                "- Highlight key metrics and numbers."
            )
        ),
        HumanMessage(
            content=(
                f"User's question: {question}\n\n"
                f"SQL query used: {sql_query}\n\n"
                f"Query result: {query_result}"
            )
        ),
    ]

    response = _invoke_llm_with_retry(messages)
    return {"final_answer": response.content}


# ═════════════════════════════════════════════════════════════════════════════
# 4. ROUTING FUNCTIONS
# ═════════════════════════════════════════════════════════════════════════════

def route_after_validation(state: SQLAgentState) -> str:
    if state.get("error") == "BLOCKED":
        return "blocked"
    return "safe"


def route_after_execution(state: SQLAgentState) -> str:
    error = state.get("error", "")
    retry_count = state.get("retry_count", 0)

    if not error:
        return "success"
    if retry_count < MAX_RETRIES:
        return "retry"
    return "fail"


# ═════════════════════════════════════════════════════════════════════════════
# 5. GRAPH BUILDER & EXECUTION
# ═════════════════════════════════════════════════════════════════════════════

def build_graph(db: SQLDatabase):
    """Build and compile the StateGraph bound to the specific session database."""
    workflow = StateGraph(SQLAgentState)

    # Bind db parameter to execute_sql_node
    def _execute(state: SQLAgentState):
        return execute_sql_node(state, db)

    workflow.add_node("generate_sql", generate_sql_node)
    workflow.add_node("validate_sql", validate_sql_node)
    workflow.add_node("execute_sql", _execute)
    workflow.add_node("format_answer", format_answer_node)

    workflow.set_entry_point("generate_sql")
    workflow.add_edge("generate_sql", "validate_sql")

    workflow.add_conditional_edges(
        "validate_sql",
        route_after_validation,
        {
            "blocked": "format_answer",
            "safe": "execute_sql",
        },
    )

    workflow.add_conditional_edges(
        "execute_sql",
        route_after_execution,
        {
            "success": "format_answer",
            "retry": "generate_sql",
            "fail": "format_answer",
        },
    )

    workflow.add_edge("format_answer", END)
    return workflow.compile()


def run_agent_pipeline(question: str, db: SQLDatabase, schema: str) -> dict:
    """Execute question against session database."""
    compiled_graph = build_graph(db)
    initial_state: SQLAgentState = {
        "question": question,
        "schema": schema,
        "sql_query": "",
        "query_result": "",
        "error": "",
        "retry_count": 0,
        "final_answer": "",
    }
    return compiled_graph.invoke(initial_state)

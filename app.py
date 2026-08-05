"""
app.py — Dynamic File-Upload SQL Chat Agent (Streamlit UI)

Run with:
    streamlit run app.py

Two-screen application:
  1. HOME screen — Upload a CSV or Excel file, preview data, start chatting
  2. CHAT screen — Ask questions in natural language, get SQL-powered answers

The uploaded file is converted to an in-memory SQLite database at upload
time, then the existing LangGraph pipeline (generate → validate → execute →
retry → format) runs against it — same architecture, dynamic data.
"""

import io
import re
import sqlite3

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from langchain_community.utilities import SQLDatabase

# ── Page Config (must be first Streamlit call) ───────────────────────────────
st.set_page_config(
    page_title="Data Chat Agent",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── Safe CSS: fonts and colors only — NO positioning that fights Streamlit ───
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    /* Global font override */
    html, body, [class*="st-"] {
        font-family: 'Inter', sans-serif;
    }

    /* Hide default Streamlit header/footer for cleaner look */
    #MainMenu { visibility: hidden; }
    header { visibility: hidden; }
    footer { visibility: hidden; }

    /* Upload zone dashed border */
    [data-testid="stFileUploader"] > div:first-child {
        border: 2px dashed rgba(102, 126, 234, 0.35) !important;
        border-radius: 12px !important;
        transition: border-color 0.3s ease;
    }
    [data-testid="stFileUploader"] > div:first-child:hover {
        border-color: rgba(102, 126, 234, 0.7) !important;
    }

    /* Style the primary button with a gradient */
    [data-testid="stButton"] > button[kind="primary"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border: none !important;
        color: white !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.5rem !important;
        border-radius: 8px !important;
        transition: opacity 0.2s ease, transform 0.15s ease !important;
    }
    [data-testid="stButton"] > button[kind="primary"]:hover {
        opacity: 0.9 !important;
        transform: translateY(-1px) !important;
    }
    [data-testid="stButton"] > button[kind="primary"]:disabled {
        opacity: 0.4 !important;
        cursor: not-allowed !important;
    }

    /* Info bar on chat screen */
    .file-info-bar {
        background: linear-gradient(135deg, rgba(102,126,234,0.08), rgba(118,75,162,0.08));
        border-left: 3px solid #667eea;
        border-radius: 0 8px 8px 0;
        padding: 0.6rem 1rem;
        margin-bottom: 1rem;
        font-size: 0.85rem;
        color: #aaa;
    }
    .file-info-bar strong {
        color: #ccc;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ═════════════════════════════════════════════════════════════════════════════
# SESSION STATE INITIALIZATION
# ═════════════════════════════════════════════════════════════════════════════

def init_session_state():
    """Initialize all session state keys with safe defaults."""
    defaults = {
        "current_view": "home",     # "home" or "chat"
        "messages": [],             # chat history
        "db": None,                 # SQLDatabase instance
        "schema": None,             # schema string from get_table_info()
        "db_conn": None,            # raw sqlite3 connection (kept alive)
        "file_name": None,          # uploaded file name
        "table_name": None,         # sanitized table name in SQLite
        "df_preview": None,         # first 5 rows for display
        "df_shape": None,           # (rows, cols) tuple
        "upload_ready": False,      # True when file is parsed + DB created
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


init_session_state()


# ═════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═════════════════════════════════════════════════════════════════════════════

def sanitize_table_name(filename: str) -> str:
    """Convert a filename into a valid SQLite table name.

    Example: 'Sales Data (2024).xlsx' → 'sales_data_2024'
    """
    # Remove file extension
    name = filename.rsplit(".", 1)[0] if "." in filename else filename
    # Replace non-alphanumeric characters with underscores
    name = re.sub(r"[^a-zA-Z0-9]", "_", name)
    # Collapse multiple underscores
    name = re.sub(r"_+", "_", name).strip("_")
    # Ensure it starts with a letter
    if not name or not name[0].isalpha():
        name = "data_" + name
    # Lowercase for consistency
    return name.lower()


def parse_uploaded_file(uploaded_file) -> pd.DataFrame:
    """Parse an uploaded CSV or Excel file into a DataFrame.

    Raises ValueError with a user-friendly message on failure.
    """
    name = uploaded_file.name.lower()

    try:
        if name.endswith(".csv"):
            # Try UTF-8 first, fallback to latin-1
            try:
                df = pd.read_csv(uploaded_file)
            except UnicodeDecodeError:
                uploaded_file.seek(0)
                df = pd.read_csv(uploaded_file, encoding="latin-1")
        elif name.endswith(".xlsx") or name.endswith(".xls"):
            df = pd.read_excel(uploaded_file, engine="openpyxl")
        else:
            raise ValueError(
                f"Unsupported file type: `{name.rsplit('.', 1)[-1]}`. "
                f"Please upload a `.csv` or `.xlsx` file."
            )
    except ValueError:
        raise  # Re-raise our own ValueError
    except Exception as exc:
        raise ValueError(
            f"Could not parse this file — it may be corrupted or in an "
            f"unexpected format.\n\nDetails: `{exc}`"
        )

    if df.empty or len(df.columns) == 0:
        raise ValueError(
            "This file appears to be empty or has no readable columns."
        )

    return df


def create_dynamic_db(df: pd.DataFrame, table_name: str):
    """Convert a DataFrame into an in-memory SQLite database.

    Returns (SQLDatabase, schema_string, sqlite3_connection).
    The connection is returned so it can be kept alive in session_state
    (in-memory SQLite databases are lost when the connection closes).
    """
    # Create an in-memory SQLite connection
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql(table_name, conn, index=False, if_exists="replace")

    # Wrap with SQLAlchemy engine using the existing connection
    engine = create_engine(
        "sqlite://",
        creator=lambda: conn,
    )

    # Wrap with LangChain's SQLDatabase
    # sample_rows_in_table_info=0 skips sample data rows in the schema,
    # which dramatically reduces token count. The Groq free tier has a
    # 12,000 TPM limit — with 3 sample rows (default), wide tables can
    # easily exceed this. The DDL alone is sufficient for SQL generation.
    db = SQLDatabase(engine=engine, sample_rows_in_table_info=0)
    schema = db.get_table_info()

    return db, schema, conn


def clear_upload_state():
    """Reset all upload-related state for a fresh start."""
    # Close the previous DB connection if it exists
    if st.session_state.get("db_conn"):
        try:
            st.session_state.db_conn.close()
        except Exception:
            pass

    st.session_state.db = None
    st.session_state.schema = None
    st.session_state.db_conn = None
    st.session_state.file_name = None
    st.session_state.table_name = None
    st.session_state.df_preview = None
    st.session_state.df_shape = None
    st.session_state.upload_ready = False
    st.session_state.messages = []


# ═════════════════════════════════════════════════════════════════════════════
# HOME SCREEN
# ═════════════════════════════════════════════════════════════════════════════

def render_home_screen():
    """Render the file-upload landing page."""

    # ── Title section ────────────────────────────────────────────────────
    st.markdown("")  # spacing
    col_left, col_center, col_right = st.columns([1, 3, 1])
    with col_center:
        st.markdown(
            "<h1 style='text-align:center; font-size:2.4rem; "
            "background: linear-gradient(135deg, #667eea, #764ba2); "
            "-webkit-background-clip: text; -webkit-text-fill-color: transparent;'>"
            "📊 Data Chat Agent</h1>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<p style='text-align:center; color:#888; margin-top:-0.5rem;'>"
            "Upload your data file and ask questions in plain English</p>",
            unsafe_allow_html=True,
        )

    st.divider()

    # ── File uploader ────────────────────────────────────────────────────
    st.markdown("#### 📁 Upload Your Data")
    st.caption("Drag and drop or click to browse — supports **CSV** and **Excel (.xlsx)** files")

    uploaded_file = st.file_uploader(
        "Upload a file",
        type=["csv", "xlsx"],
        label_visibility="collapsed",
        key="file_uploader",
    )

    # ── Process uploaded file ────────────────────────────────────────────
    if uploaded_file is not None:
        # Only re-process if it's a new file
        if st.session_state.file_name != uploaded_file.name:
            clear_upload_state()
            st.session_state.file_name = uploaded_file.name

            try:
                with st.spinner("Parsing file…"):
                    df = parse_uploaded_file(uploaded_file)
                    table_name = sanitize_table_name(uploaded_file.name)
                    db, schema, conn = create_dynamic_db(df, table_name)

                # Store everything in session state
                st.session_state.db = db
                st.session_state.schema = schema
                st.session_state.db_conn = conn
                st.session_state.table_name = table_name
                st.session_state.df_preview = df.head(5)
                st.session_state.df_shape = df.shape
                st.session_state.upload_ready = True

            except ValueError as exc:
                st.error(f"⚠️ {exc}")
                st.session_state.upload_ready = False

            except Exception as exc:
                st.error(f"❌ Unexpected error: {exc}")
                st.session_state.upload_ready = False

    # ── Show preview if file is loaded ───────────────────────────────────
    if st.session_state.upload_ready:
        st.success(
            f"✅ **{st.session_state.file_name}** loaded successfully — "
            f"{st.session_state.df_shape[0]:,} rows × "
            f"{st.session_state.df_shape[1]} columns"
        )

        st.markdown("##### Preview (first 5 rows)")
        st.dataframe(
            st.session_state.df_preview,
            use_container_width=True,
            hide_index=True,
        )

        # Show the table name that will be used in SQL
        st.caption(f"🏷️ Table name in SQL: `{st.session_state.table_name}`")

        st.markdown("")  # spacing

    # ── "Ask Questions" button ───────────────────────────────────────────
    can_proceed = st.session_state.upload_ready

    if st.button(
        "🚀 Ask Questions",
        disabled=not can_proceed,
        type="primary",
        use_container_width=True,
    ):
        st.session_state.current_view = "chat"
        st.rerun()

    if not can_proceed and uploaded_file is None:
        st.caption("Upload a file to get started")

    # ── Footer ───────────────────────────────────────────────────────────
    st.divider()
    st.caption(
        "Built with **LangGraph** · **LangChain** · **Groq (Llama 3.3 70B)** · **Streamlit**"
    )


# ═════════════════════════════════════════════════════════════════════════════
# CHAT SCREEN
# ═════════════════════════════════════════════════════════════════════════════

def render_chat_screen():
    """Render the chat interface for querying the uploaded data."""

    # ── Sidebar: file info + navigation ──────────────────────────────────
    with st.sidebar:
        st.markdown("### 📊 Data Chat Agent")
        st.divider()

        # File info
        if st.session_state.file_name:
            st.markdown(f"**📁 File:** {st.session_state.file_name}")
            if st.session_state.df_shape:
                st.markdown(
                    f"**📏 Size:** {st.session_state.df_shape[0]:,} rows × "
                    f"{st.session_state.df_shape[1]} columns"
                )
            if st.session_state.table_name:
                st.markdown(f"**🏷️ Table:** `{st.session_state.table_name}`")

        st.divider()

        # Navigation back to home
        if st.button("📁 Upload New File", use_container_width=True):
            clear_upload_state()
            st.session_state.current_view = "home"
            st.rerun()

        st.divider()

        # About section
        st.markdown("#### ℹ️ How it works")
        st.markdown(
            "1. Your file is converted to a SQLite database\n"
            "2. The AI generates SQL from your question\n"
            "3. SQL is validated (read-only, no destructive ops)\n"
            "4. Query runs against your data\n"
            "5. Results are formatted as a natural-language answer\n\n"
            "If a query fails, the agent **retries up to 3 times** "
            "by learning from the error."
        )

    # ── Verify database is still connected ───────────────────────────────
    if st.session_state.db is None or st.session_state.schema is None:
        st.warning(
            "⚠️ No data loaded. Please upload a file first."
        )
        if st.button("← Go to Home", type="primary"):
            st.session_state.current_view = "home"
            st.rerun()
        return

    # ── File info bar ────────────────────────────────────────────────────
    st.markdown(
        f'<div class="file-info-bar">'
        f'Querying <strong>{st.session_state.file_name}</strong> '
        f'({st.session_state.df_shape[0]:,} rows × '
        f'{st.session_state.df_shape[1]} columns) '
        f'· Table: <code>{st.session_state.table_name}</code>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── Render conversation history ──────────────────────────────────────
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

            # Show SQL for assistant messages (overlap-free: pure Streamlit)
            if msg["role"] == "assistant" and msg.get("sql_query"):
                retries = msg.get("retry_count", 0)
                label = "🔍 Generated SQL"
                if retries > 0:
                    label += f" (retried {retries}×)"
                with st.expander(label):
                    st.code(msg["sql_query"], language="sql")

    # ── Chat input ───────────────────────────────────────────────────────
    user_input = st.chat_input("Ask a question about your data…")

    if user_input:
        # Display user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        # Run the agent
        with st.chat_message("assistant"):
            with st.spinner("🤔 Analyzing your data…"):
                try:
                    from graph import ask

                    result = ask(
                        question=user_input,
                        db=st.session_state.db,
                        schema=st.session_state.schema,
                    )

                    answer = result.get("final_answer", "I couldn't generate an answer.")
                    sql_query = result.get("sql_query", "")
                    retry_count = result.get("retry_count", 0)

                    # Display the answer
                    st.markdown(answer)

                    # Show SQL in expander
                    if sql_query:
                        label = "🔍 Generated SQL"
                        if retry_count > 0:
                            label += f" (retried {retry_count}×)"
                        with st.expander(label):
                            st.code(sql_query, language="sql")

                    # Store in session for history
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": answer,
                            "sql_query": sql_query,
                            "retry_count": retry_count,
                        }
                    )

                except Exception as e:
                    error_msg = f"❌ **Error:** {e}"
                    st.error(error_msg)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": error_msg}
                    )


# ═════════════════════════════════════════════════════════════════════════════
# MAIN ROUTER
# ═════════════════════════════════════════════════════════════════════════════

if st.session_state.current_view == "home":
    render_home_screen()
else:
    render_chat_screen()

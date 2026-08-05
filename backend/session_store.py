"""
session_store.py — In-Memory Session Manager

Manages isolated SQLite connections, LangChain SQLDatabase instances, and session metadata.
"""

from __future__ import annotations

import sqlite3
import uuid
from typing import Dict, Any, Optional
import pandas as pd
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase


class SessionData:
    def __init__(
        self,
        session_id: str,
        file_name: str,
        table_name: str,
        conn: sqlite3.Connection,
        db: SQLDatabase,
        schema: str,
        df_preview: list[dict],
        rows: int,
        cols: int,
        columns: list[str],
    ):
        self.session_id = session_id
        self.file_name = file_name
        self.table_name = table_name
        self.conn = conn
        self.db = db
        self.schema = schema
        self.df_preview = df_preview
        self.rows = rows
        self.cols = cols
        self.columns = columns

    def close(self):
        """Close SQLite database connection cleanly."""
        try:
            if self.conn:
                self.conn.close()
        except Exception:
            pass


class SessionManager:
    def __init__(self):
        self._sessions: Dict[str, SessionData] = {}

    def create_session(self, file_name: str, table_name: str, df: pd.DataFrame) -> SessionData:
        """Create a new session from a pandas DataFrame and store in memory."""
        session_id = str(uuid.uuid4())

        # In-memory SQLite connection
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        df.to_sql(table_name, conn, index=False, if_exists="replace")

        # Create SQLAlchemy engine wrapping existing connection
        engine = create_engine("sqlite://", creator=lambda: conn)

        # SQLDatabase with sample_rows_in_table_info=0 to prevent token limits
        db = SQLDatabase(engine=engine, sample_rows_in_table_info=0)
        schema = db.get_table_info()

        # Format preview rows
        preview_data = df.head(5).to_dict(orient="records")

        # Convert NaN values to None for valid JSON serialization
        clean_preview = []
        for row in preview_data:
            clean_row = {k: (None if pd.isna(v) else v) for k, v in row.items()}
            clean_preview.append(clean_row)

        session = SessionData(
            session_id=session_id,
            file_name=file_name,
            table_name=table_name,
            conn=conn,
            db=db,
            schema=schema,
            df_preview=clean_preview,
            rows=len(df),
            cols=len(df.columns),
            columns=list(df.columns),
        )

        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[SessionData]:
        return self._sessions.get(session_id)

    def delete_session(self, session_id: str) -> bool:
        if session_id in self._sessions:
            session = self._sessions.pop(session_id)
            session.close()
            return True
        return False


# Global singleton instance
session_manager = SessionManager()

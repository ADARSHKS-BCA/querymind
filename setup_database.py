"""
setup_database.py — Download and verify the Chinook SQLite database.

Run this once before using the agent:
    python setup_database.py

It will:
  1. Download the Chinook SQLite file from GitHub into database/chinook.db
  2. Print all table names
  3. Run a sample query to prove the data is real
  4. Print the LangChain SQLDatabase schema (get_table_info) so you can
     visually confirm column names before the agent ever touches them.
"""

import os
import sys
import urllib.request
import sqlite3
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────
CHINOOK_URL = (
    "https://github.com/lerocha/chinook-database/raw/master/"
    "ChinookDatabase/DataSources/Chinook_Sqlite.sqlite"
)
DB_DIR = Path(__file__).parent / "database"
DB_PATH = DB_DIR / "chinook.db"


def download_chinook() -> Path:
    """Download Chinook SQLite DB if it doesn't already exist."""
    DB_DIR.mkdir(exist_ok=True)

    if DB_PATH.exists():
        print(f"✓ Database already exists at {DB_PATH}")
        return DB_PATH

    print(f"⬇ Downloading Chinook database from GitHub …")
    try:
        urllib.request.urlretrieve(CHINOOK_URL, DB_PATH)
        print(f"✓ Saved to {DB_PATH}  ({DB_PATH.stat().st_size:,} bytes)")
    except Exception as exc:
        print(f"✗ Download failed: {exc}")
        print(
            "  Fallback: download manually from\n"
            f"  {CHINOOK_URL}\n"
            f"  and save as {DB_PATH}"
        )
        sys.exit(1)

    return DB_PATH


def verify_with_sqlite(db_path: Path) -> None:
    """Run raw SQLite queries to prove the file has real data."""
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # List all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"\n📋 Tables found ({len(tables)}): {', '.join(tables)}")

    # Sample query
    cursor.execute("SELECT COUNT(*) FROM Customer;")
    count = cursor.fetchone()[0]
    print(f"👤 Customer count: {count}")

    cursor.execute("SELECT FirstName, LastName, Country FROM Customer LIMIT 3;")
    rows = cursor.fetchall()
    print("   Sample customers:")
    for row in rows:
        print(f"     {row[0]} {row[1]}  ({row[2]})")

    conn.close()
    print("✓ Raw SQLite verification passed\n")


def verify_with_langchain(db_path: Path) -> None:
    """Load via LangChain's SQLDatabase and print schema info."""
    try:
        from langchain_community.utilities import SQLDatabase
    except ImportError:
        print(
            "⚠ langchain-community not installed yet — skipping LangChain "
            "schema check.\n  Run: pip install -r requirements.txt"
        )
        return

    db = SQLDatabase.from_uri(f"sqlite:///{db_path}")
    usable_tables = db.get_usable_table_names()
    print(f"🔗 LangChain usable tables: {usable_tables}")

    schema = db.get_table_info()
    # Print first 2000 chars to avoid terminal flood
    preview = schema[:2000] + ("\n… (truncated)" if len(schema) > 2000 else "")
    print(f"\n📄 Schema preview (get_table_info):\n{preview}\n")

    # Quick query through LangChain
    result = db.run("SELECT COUNT(*) AS total_tracks FROM Track;")
    print(f"🎵 Total tracks (via db.run): {result}")
    print("✓ LangChain SQLDatabase verification passed\n")


# ── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    db_path = download_chinook()
    verify_with_sqlite(db_path)
    verify_with_langchain(db_path)
    print("🎉 Database is ready!  You can now run:  streamlit run app.py")

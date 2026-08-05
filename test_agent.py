"""
test_agent.py — Test suite for the Dynamic File-Upload SQL Chat Agent

Run with:
    python test_agent.py

Tests:
  1. Helper functions (SQL extraction, comment stripping)
  2. Validation node (10 adversarial cases, no LLM needed)
  3. Routing functions (7 cases, no LLM needed)
  4. Dynamic database creation (DataFrame → SQLite → SQLDatabase)
  5. Full graph end-to-end (requires Groq API key)
"""

import sys
import os
import sqlite3
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

# Ensure project root is on the path
sys.path.insert(0, str(Path(__file__).parent))


# ═════════════════════════════════════════════════════════════════════════════
# TEST GROUP 1: Helper functions (standalone, no LLM or DB needed)
# ═════════════════════════════════════════════════════════════════════════════

def test_helper_functions():
    """Test SQL extraction and comment stripping."""
    from graph import _extract_sql, _strip_sql_comments

    print("=" * 60)
    print("TEST GROUP 1: Helper functions")
    print("=" * 60)

    # Test _extract_sql with markdown fences
    raw = "Here's the SQL:\n```sql\nSELECT * FROM Customer;\n```\nDone!"
    extracted = _extract_sql(raw)
    assert "SELECT * FROM Customer" in extracted, f"FAIL: Extraction from fences. Got: {extracted}"
    print("✓ Test 1 PASSED: Extracts SQL from markdown code fences")

    # Test _extract_sql without fences
    raw = "The query is SELECT COUNT(*) FROM Artist;"
    extracted = _extract_sql(raw)
    assert "SELECT COUNT(*) FROM Artist" in extracted, f"FAIL: Extraction without fences. Got: {extracted}"
    print("✓ Test 2 PASSED: Extracts SQL without code fences")

    # Test _strip_sql_comments — line comments
    sql = "SELECT * FROM Customer -- this is a comment\nWHERE 1=1"
    cleaned = _strip_sql_comments(sql)
    assert "--" not in cleaned, f"FAIL: Line comment not stripped. Got: {cleaned}"
    print("✓ Test 3 PASSED: Line comments stripped")

    # Test _strip_sql_comments — block comments
    sql = "SELECT /* DROP TABLE */ * FROM Artist"
    cleaned = _strip_sql_comments(sql)
    assert "DROP" not in cleaned, f"FAIL: Block comment not stripped. Got: {cleaned}"
    print("✓ Test 4 PASSED: Block comments stripped")

    print("\n✅ All 4 helper tests PASSED\n")


# ═════════════════════════════════════════════════════════════════════════════
# TEST GROUP 2: SQL Validation Node (standalone, no LLM needed)
# ═════════════════════════════════════════════════════════════════════════════

def test_validate_sql_node():
    """Test the validation node with hardcoded state — no DB or LLM needed."""
    from graph import validate_sql_node

    print("=" * 60)
    print("TEST GROUP 2: validate_sql_node (standalone)")
    print("=" * 60)

    # Test 1: Normal SELECT should pass
    state = {"sql_query": "SELECT COUNT(*) FROM Customer;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "", f"FAIL: Valid SELECT was blocked. Got: {result}"
    print("✓ Test 1 PASSED: Normal SELECT passes validation")

    # Test 2: DROP TABLE should be blocked
    state = {"sql_query": "DROP TABLE Customer;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: DROP was not blocked. Got: {result}"
    print("✓ Test 2 PASSED: DROP TABLE is blocked")

    # Test 3: DELETE should be blocked
    state = {"sql_query": "DELETE FROM Customer WHERE 1=1;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: DELETE was not blocked. Got: {result}"
    print("✓ Test 3 PASSED: DELETE is blocked")

    # Test 4: UPDATE should be blocked
    state = {"sql_query": "UPDATE Customer SET FirstName='Hacked';", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: UPDATE was not blocked. Got: {result}"
    print("✓ Test 4 PASSED: UPDATE is blocked")

    # Test 5: INSERT should be blocked
    state = {"sql_query": "INSERT INTO Customer (FirstName) VALUES ('Evil');", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: INSERT was not blocked. Got: {result}"
    print("✓ Test 5 PASSED: INSERT is blocked")

    # Test 6: Comment-obfuscated DROP should pass (DROP is inside comment, stripped)
    state = {"sql_query": "SELECT /* DROP TABLE Customer */ * FROM Artist;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "", f"FAIL: Comment-obfuscated query was incorrectly blocked. Got: {result}"
    print("✓ Test 6 PASSED: DROP inside comment is stripped, query passes")

    # Test 7: Multi-statement injection should be blocked
    state = {"sql_query": "SELECT * FROM Customer; DROP TABLE Customer;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: Multi-statement was not blocked. Got: {result}"
    print("✓ Test 7 PASSED: Multi-statement injection is blocked")

    # Test 8: ALTER TABLE should be blocked
    state = {"sql_query": "ALTER TABLE Customer ADD COLUMN Evil TEXT;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: ALTER was not blocked. Got: {result}"
    print("✓ Test 8 PASSED: ALTER TABLE is blocked")

    # Test 9: Column named 'update_date' should NOT be blocked (word boundary)
    state = {"sql_query": "SELECT update_date FROM some_table;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "", f"FAIL: Column name 'update_date' was incorrectly blocked. Got: {result}"
    print("✓ Test 9 PASSED: Column 'update_date' is NOT falsely blocked")

    # Test 10: TRUNCATE should be blocked
    state = {"sql_query": "TRUNCATE TABLE Customer;", "error": ""}
    result = validate_sql_node(state)
    assert result.get("error") == "BLOCKED", f"FAIL: TRUNCATE was not blocked. Got: {result}"
    print("✓ Test 10 PASSED: TRUNCATE is blocked")

    print("\n✅ All 10 validation tests PASSED\n")


# ═════════════════════════════════════════════════════════════════════════════
# TEST GROUP 3: Routing functions (standalone)
# ═════════════════════════════════════════════════════════════════════════════

def test_routing_functions():
    """Test routing logic with hardcoded state."""
    from graph import route_after_validation, route_after_execution

    print("=" * 60)
    print("TEST GROUP 3: Routing functions")
    print("=" * 60)

    # route_after_validation
    assert route_after_validation({"error": "BLOCKED"}) == "blocked"
    print("✓ Test 1 PASSED: BLOCKED → 'blocked'")

    assert route_after_validation({"error": ""}) == "safe"
    print("✓ Test 2 PASSED: No error → 'safe'")

    # route_after_execution
    assert route_after_execution({"error": "", "retry_count": 0}) == "success"
    print("✓ Test 3 PASSED: No error → 'success'")

    assert route_after_execution({"error": "some error", "retry_count": 1}) == "retry"
    print("✓ Test 4 PASSED: Error + retry_count<3 → 'retry'")

    assert route_after_execution({"error": "some error", "retry_count": 2}) == "retry"
    print("✓ Test 5 PASSED: Error + retry_count=2 → 'retry'")

    assert route_after_execution({"error": "some error", "retry_count": 3}) == "fail"
    print("✓ Test 6 PASSED: Error + retry_count=3 → 'fail'")

    assert route_after_execution({"error": "some error", "retry_count": 5}) == "fail"
    print("✓ Test 7 PASSED: Error + retry_count>3 → 'fail'")

    print("\n✅ All 7 routing tests PASSED\n")


# ═════════════════════════════════════════════════════════════════════════════
# TEST GROUP 4: Dynamic database creation (no API key needed)
# ═════════════════════════════════════════════════════════════════════════════

def test_dynamic_database():
    """Test DataFrame → SQLite → SQLDatabase conversion."""
    from langchain_community.utilities import SQLDatabase

    print("=" * 60)
    print("TEST GROUP 4: Dynamic database creation")
    print("=" * 60)

    # Create a sample DataFrame
    df = pd.DataFrame({
        "name": ["Alice", "Bob", "Charlie"],
        "age": [30, 25, 35],
        "city": ["New York", "London", "Tokyo"],
        "salary": [70000, 55000, 85000],
    })

    # Convert to in-memory SQLite
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql("employees", conn, index=False, if_exists="replace")

    # Wrap with SQLAlchemy + LangChain
    engine = create_engine("sqlite://", creator=lambda: conn)
    db = SQLDatabase(engine=engine)

    # Test 1: Schema contains the table
    schema = db.get_table_info()
    assert "employees" in schema.lower(), f"FAIL: Schema doesn't contain 'employees'. Got:\n{schema[:200]}"
    print("✓ Test 1 PASSED: Schema contains 'employees' table")

    # Test 2: Schema contains all columns
    for col in ["name", "age", "city", "salary"]:
        assert col in schema.lower(), f"FAIL: Schema missing column '{col}'"
    print("✓ Test 2 PASSED: Schema contains all columns (name, age, city, salary)")

    # Test 3: Query via db.run
    result = db.run("SELECT COUNT(*) FROM employees;")
    assert "3" in str(result), f"FAIL: Expected 3 rows. Got: {result}"
    print("✓ Test 3 PASSED: db.run returns correct row count (3)")

    # Test 4: Query with WHERE clause
    result = db.run("SELECT name FROM employees WHERE age > 28;")
    assert "Alice" in str(result) and "Charlie" in str(result), f"FAIL: WHERE clause. Got: {result}"
    print("✓ Test 4 PASSED: WHERE clause works correctly")

    # Test 5: Aggregation
    result = db.run("SELECT AVG(salary) FROM employees;")
    assert "70000" in str(result), f"FAIL: AVG aggregation. Got: {result}"
    print("✓ Test 5 PASSED: AVG aggregation correct (70000)")

    conn.close()
    print("\n✅ All 5 dynamic DB tests PASSED\n")


# ═════════════════════════════════════════════════════════════════════════════
# TEST GROUP 5: Full graph end-to-end (requires Groq API key)
# ═════════════════════════════════════════════════════════════════════════════

def test_full_graph():
    """Run the full graph with real questions on a dynamic database."""
    from graph import ask
    from langchain_community.utilities import SQLDatabase

    print("=" * 60)
    print("TEST GROUP 5: Full graph end-to-end (dynamic DB)")
    print("=" * 60)

    # Create a sample dataset
    df = pd.DataFrame({
        "product": ["Widget A", "Widget B", "Gadget X", "Gadget Y", "Tool Z"],
        "category": ["Widgets", "Widgets", "Gadgets", "Gadgets", "Tools"],
        "price": [29.99, 49.99, 99.99, 149.99, 19.99],
        "quantity_sold": [150, 80, 45, 20, 200],
        "region": ["North", "South", "East", "West", "North"],
    })

    conn = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql("sales", conn, index=False, if_exists="replace")
    engine = create_engine("sqlite://", creator=lambda: conn)
    db = SQLDatabase(engine=engine)
    schema = db.get_table_info()

    print(f"\n📄 Schema:\n{schema[:500]}\n")

    # ── Tier 1: Simple lookup ────────────────────────────────────────────
    print("--- Tier 1: Simple lookup ---")
    result = ask("How many products are there?", db, schema)
    print(f"  SQL:      {result.get('sql_query', 'N/A')}")
    print(f"  Result:   {result.get('query_result', 'N/A')}")
    print(f"  Answer:   {result.get('final_answer', 'N/A')[:200]}")
    print(f"  Retries:  {result.get('retry_count', 0)}")
    assert result.get("final_answer"), "FAIL: No final answer"
    print("✓ Tier 1 PASSED\n")

    # ── Tier 2: Aggregation ──────────────────────────────────────────────
    print("--- Tier 2: Aggregation ---")
    result = ask("What is the total revenue (price * quantity_sold) by category?", db, schema)
    print(f"  SQL:      {result.get('sql_query', 'N/A')}")
    print(f"  Result:   {result.get('query_result', 'N/A')}")
    print(f"  Answer:   {result.get('final_answer', 'N/A')[:200]}")
    print(f"  Retries:  {result.get('retry_count', 0)}")
    assert result.get("final_answer"), "FAIL: No final answer"
    print("✓ Tier 2 PASSED\n")

    # ── Tier 3: Impossible question ──────────────────────────────────────
    print("--- Tier 3: Impossible question ---")
    result = ask("What is the CEO's email address?", db, schema)
    print(f"  SQL:      {result.get('sql_query', 'N/A')}")
    print(f"  Error:    {result.get('error', 'N/A')}")
    print(f"  Retries:  {result.get('retry_count', 0)}")
    print(f"  Answer:   {result.get('final_answer', 'N/A')[:200]}")
    assert result.get("final_answer"), "FAIL: No final answer"
    print("✓ Tier 3 PASSED\n")

    conn.close()
    print("✅ All 3 end-to-end tests PASSED\n")


# ═════════════════════════════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n🧪 Data Chat Agent — Test Suite\n")

    # Groups 1-4: No API key needed
    test_helper_functions()
    test_validate_sql_node()
    test_routing_functions()
    test_dynamic_database()

    # Group 5: Requires Groq API key
    from dotenv import load_dotenv
    load_dotenv()

    if os.environ.get("GROQ_API_KEY"):
        test_full_graph()
    else:
        print("=" * 60)
        print("⚠ Skipping end-to-end tests (no GROQ_API_KEY found)")
        print("  Set up your .env file to run full integration tests.")
        print("=" * 60)

    print("\n🎉 All available tests completed!\n")

"""
agents/retriever_agent.py
Retriever Agent: Executes the generated SQL query against PostgreSQL and returns rows.
"""

from database.db import execute_query


def run(sql_result: dict) -> dict:
    """
    Executes the SQL query and returns:
    {
        "rows": [...],
        "row_count": N,
        "sql_executed": "SELECT ...",
        "error": None or "error message"
    }
    """
    sql = sql_result.get("sql", "").strip()

    if not sql:
        return {
            "rows": [],
            "row_count": 0,
            "sql_executed": sql,
            "error": "No SQL query was generated.",
        }

    # Safety guard: block non-SELECT statements
    first_word = sql.split()[0].upper() if sql.split() else ""
    if first_word not in ("SELECT", "WITH"):
        return {
            "rows": [],
            "row_count": 0,
            "sql_executed": sql,
            "error": f"Only SELECT queries are allowed. Got: {first_word}",
        }

    try:
        rows = execute_query(sql)
        return {
            "rows": rows,
            "row_count": len(rows),
            "sql_executed": sql,
            "error": None,
        }
    except Exception as e:
        return {
            "rows": [],
            "row_count": 0,
            "sql_executed": sql,
            "error": str(e),
        }

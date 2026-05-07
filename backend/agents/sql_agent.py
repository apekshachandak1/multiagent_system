"""
agents/sql_agent.py
SQL Generator Agent: Generates a valid PostgreSQL query from the schema + user question.

FIXES:
- Prompt explicitly lists ONLY available table names to prevent hallucination
- Added "do not invent tables" instruction
- Better handling of temporal queries (monthly aggregation, year filters)
- Returns fallback safe SQL if parse fails
"""

import requests
from agents.utils import parse_json

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"


def _ask_ollama(prompt: str) -> str:
    response = requests.post(OLLAMA_URL, json={
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False
    })
    response.raise_for_status()
    return response.json()["response"].strip()


def run(user_question: str, schema_result: dict) -> dict:
    """
    Given the user question and schema agent output, returns:
    {
        "sql": "SELECT ...",
        "explanation": "This query joins ...",
        "query_type": "aggregation"
    }
    """
    schema_subset = schema_result.get("schema_subset", {})
    relevant_tables = schema_result.get("relevant_tables", [])

    # Format the relevant schema
    schema_text = ""
    for table, cols in schema_subset.items():
        col_lines = ", ".join(
            f"{c['column']} ({c['type']})" + (f" → {c.get('references','')}" if c.get('references') else "")
            for c in cols
        )
        schema_text += f"\nTable: {table}\n  Columns: {col_lines}\n"

    # Explicitly list allowed tables
    allowed_tables = ", ".join(f'"{t}"' for t in relevant_tables) if relevant_tables else "none identified"

    prompt = f"""You are an expert PostgreSQL query writer.

Relevant database schema (ONLY use tables listed here):
{schema_text}

Allowed tables for this query: {allowed_tables}

User question: "{user_question}"

Rules:
1. Write a valid PostgreSQL SELECT query ONLY (no INSERT/UPDATE/DELETE/DROP/CREATE/ALTER).
2. ONLY use tables from the allowed list above. Do NOT invent or assume other tables exist.
3. Use JOINs when multiple tables are needed.
4. For temporal queries like "in 2023", "last year", "per month", use:
   - EXTRACT(YEAR FROM date_col) = 2023
   - DATE_TRUNC('month', date_col) for monthly grouping
   - TO_CHAR(date_col, 'Mon YYYY') for readable month labels
5. Use LIMIT 100 max unless counting/aggregating all rows.
6. Use table aliases for clarity.
7. Ensure all column names actually exist in the schema above.

Respond ONLY with valid JSON (no markdown, no text outside the JSON):
{{
  "sql": "SELECT ...",
  "explanation": "short explanation of what the query does",
  "query_type": "lookup | filter | aggregation | join | temporal"
}}
"""

    raw = _ask_ollama(prompt)

    try:
        result = parse_json(raw)
    except ValueError:
        # Fallback: return a safe no-op result so pipeline doesn't crash
        result = {
            "sql": "",
            "explanation": "Failed to parse SQL from LLM response.",
            "query_type": "unknown",
            "parse_error": raw[:200]
        }

    return result

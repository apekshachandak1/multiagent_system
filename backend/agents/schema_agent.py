"""
agents/schema_agent.py
Schema Agent: Identifies which tables and columns are relevant to the user query.

FIXES:
- Prompt now EXPLICITLY lists only available tables so LLM cannot hallucinate
  non-existent tables like 'departments'
- Added strict instruction: only use tables from the provided list
- Added 'tables_used' field returned for better debugging
"""

import requests
from database.db import get_full_schema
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


def run(user_question: str) -> dict:
    """
    Given a natural language question, returns:
    {
        "relevant_tables": ["customers", "orders"],
        "relevant_columns": {"customers": ["name", "city"], ...},
        "reasoning": "explanation",
        "schema_subset": { table: [col_defs] }
    }
    """
    full_schema = get_full_schema()

    # Format schema for the prompt
    schema_text = ""
    available_tables = list(full_schema.keys())
    for table, cols in full_schema.items():
        col_lines = ", ".join(
            f"{c['column']} ({c['type']})" + (f" → {c.get('references','')}" if c.get('references') else "")
            for c in cols
        )
        schema_text += f"\nTable: {table}\n  Columns: {col_lines}\n"

    # Critical: tell the LLM EXACTLY which tables exist
    tables_list = ", ".join(f'"{t}"' for t in available_tables)

    prompt = f"""You are a database schema analyst.

IMPORTANT: The database contains ONLY these tables: {tables_list}
Do NOT reference any table that is not in this list.

Here is the full schema:
{schema_text}

User question: "{user_question}"

Your job: Identify which of the AVAILABLE tables (listed above) are needed to answer this question.
Only pick tables that are in the provided list.

Respond ONLY with valid JSON (no markdown, no explanation outside JSON):
{{
  "relevant_tables": ["table1", "table2"],
  "relevant_columns": {{"table1": ["col_a", "col_b"], "table2": ["col_c"]}},
  "reasoning": "short explanation of why these tables are needed"
}}
"""

    raw = _ask_ollama(prompt)
    result = parse_json(raw)

    # Filter out hallucinated tables that don't actually exist
    valid_tables = [t for t in result.get("relevant_tables", []) if t in full_schema]
    result["relevant_tables"] = valid_tables

    # Clean up relevant_columns too
    valid_columns = {
        t: cols for t, cols in result.get("relevant_columns", {}).items()
        if t in full_schema
    }
    result["relevant_columns"] = valid_columns

    # Attach actual column definitions for valid tables only
    result["schema_subset"] = {
        tbl: full_schema[tbl]
        for tbl in valid_tables
    }

    return result

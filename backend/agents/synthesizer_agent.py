"""
agents/synthesizer_agent.py
Synthesizer Agent: Converts raw DB rows into a human-readable answer.

FIXES:
- Better error messages when SQL failed (tells user what went wrong)
- Handles monthly/temporal data formatting properly
- Returns meaningful answer even for empty result sets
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


def run(user_question: str, retriever_result: dict, sql_result: dict) -> dict:
    """
    Given rows from DB + the original question, produces:
    {
        "answer": "natural language answer",
        "summary": "one-line summary"
    }
    """
    rows = retriever_result.get("rows", [])
    row_count = retriever_result.get("row_count", 0)
    error = retriever_result.get("error")
    sql_used = sql_result.get("sql", "N/A")
    parse_error = sql_result.get("parse_error")

    # Handle SQL generation failure
    if parse_error:
        return {
            "answer": (
                "I had trouble generating the right SQL query for your question. "
                "Could you rephrase it? For example, try being more specific about "
                "the time period, column names, or what you want to count/sum."
            ),
            "summary": "SQL generation failed — please rephrase.",
        }

    # Handle SQL execution error
    if error:
        # Friendly message for common errors
        friendly = error
        if "does not exist" in error:
            missing = error.split('"')[1] if '"' in error else "a table/column"
            friendly = (
                f"The query tried to use '{missing}' which doesn't exist in the database. "
                "This is a schema mismatch. Try rephrasing your question."
            )
        elif "syntax error" in error.lower():
            friendly = "The generated SQL had a syntax error. Please rephrase your question."

        return {
            "answer": f"I couldn't retrieve the data. Reason: {friendly}",
            "summary": "Query execution failed.",
        }

    # Handle empty result
    if row_count == 0:
        return {
            "answer": (
                "No records were found matching your query. "
                "The database may not contain data for those specific criteria."
            ),
            "summary": "No data found.",
        }

    # Limit rows sent to LLM to avoid token overflow
    sample_rows = rows[:20]
    rows_text = "\n".join(str(r) for r in sample_rows)
    if row_count > 20:
        rows_text += f"\n... and {row_count - 20} more rows."

    prompt = f"""You are a helpful data analyst assistant.

User asked: "{user_question}"

SQL used: {sql_used}

Query returned {row_count} row(s). Here are the results:
{rows_text}

Write a clear, concise, friendly natural language answer to the user's question based ONLY on this data.
- Use specific numbers and values from the data.
- If it's an aggregation (sum, count, average), highlight the key metric clearly.
- If it's a list, summarize meaningfully (top items, totals, patterns).
- If it's monthly data, describe the trend or range.
- Keep the answer under 150 words.

Respond ONLY with valid JSON (no markdown, no text outside the JSON):
{{
  "answer": "Your full natural language answer here.",
  "summary": "One-line summary (e.g., 'Total revenue in 2024 is $1.6M')."
}}
"""

    raw = _ask_ollama(prompt)

    try:
        result = parse_json(raw)
    except ValueError:
        # Fallback: use raw response as answer
        result = {
            "answer": raw[:500] if raw else "Could not generate a readable answer.",
            "summary": "Answer generated (raw).",
        }

    return result

# Technical Flow — Multi-Agent RAG System

> Complete step-by-step walkthrough of what happens when a user submits a question.

---

## When a user types a question, here is exactly what happens:

---

### Step 1 — User Types a Question in the Browser

**File:** `frontend/src/App.jsx`

The React app sends an HTTP POST request to the backend:

```
POST http://localhost:8000/ask
Body: { "question": "Which customer placed the most orders?" }
```

---

### Step 2 — FastAPI Receives the Request

**File:** `backend/main.py`

FastAPI is running on port `8000`. It receives the question, validates it, and starts the 4-agent pipeline one by one.

---

### Step 3 — Schema Agent Runs

**File:** `backend/agents/schema_agent.py`

**What it does:**
- Reads the real database structure (all table and column names) by querying PostgreSQL's `information_schema`
- Sends the schema + user question to the local LLM (llama3.2 via Ollama)
- LLM returns which tables are relevant to the question
- Filters out any table names the LLM invented (hallucination guard)

**Output:** List of relevant tables and columns

---

### Step 4 — SQL Agent Runs

**File:** `backend/agents/sql_agent.py`

**What it does:**
- Receives the relevant tables from Schema Agent
- Sends them + the question to the LLM
- LLM writes a valid PostgreSQL SELECT query
- Handles JOINs, date filters, aggregations, GROUP BY, etc.

**Output:** The SQL query string

---

### Step 5 — Retriever Agent Runs

**File:** `backend/agents/retriever_agent.py`

**What it does:**
- Takes the SQL query from SQL Agent
- Safety check: blocks any non-SELECT query (no INSERT / UPDATE / DELETE ever runs)
- Executes the SQL against PostgreSQL using psycopg2
- Returns the raw rows as a list of dictionaries

> **Note:** No LLM is used here. This is pure database execution.

**Output:** Rows from the database, row count, and any error

---

### Step 6 — Fallback Check

**File:** `backend/main.py` + `backend/vector_store/chroma_store.py`

If SQL returned an error **OR** returned 0 rows:
- ChromaDB is queried using semantic similarity search
- Top 5 relevant document chunks are retrieved
- LLM generates an answer from those documents
- Response is marked as `"used_fallback": true`

---

### Step 7 — Synthesizer Agent Runs

**File:** `backend/agents/synthesizer_agent.py`

**What it does:**
- Receives the raw database rows
- Sends rows + original question to the LLM
- LLM writes a clear, friendly, human-readable answer
- Handles edge cases: SQL errors, empty results, parse failures

**Output:** Natural language answer + one-line summary

---

### Step 8 — Response Sent Back to Frontend

**File:** `backend/main.py`

The final answer + all intermediate steps are packaged into JSON and sent back to the React frontend.
The full request is also written to `backend/logs/app.log`.

---

### Step 9 — React Displays the Answer

**File:** `frontend/src/App.jsx`

The UI shows:
- The natural language answer
- Which tables were used
- The SQL that was generated
- How many rows were returned
- Whether the fallback was used
- The question is added to session history

---

## Flow Summary

```
User Question
      |
      v
App.jsx  -->  POST /ask  -->  main.py (FastAPI)
                                   |
                                   |--> schema_agent.py  -->  Ollama LLM + PostgreSQL
                                   |
                                   |--> sql_agent.py  -->  Ollama LLM
                                   |
                                   |--> retriever_agent.py  -->  PostgreSQL
                                   |
                                   |--> [if SQL fails] chroma_store.py  -->  ChromaDB
                                   |
                                   |--> synthesizer_agent.py  -->  Ollama LLM
                                   |
                                   v
                              JSON Response  -->  App.jsx shows answer
                              logs/app.log   -->  request saved
```

---

## LLM Calls Per Request

| Agent | LLM Called | Purpose |
|---|---|---|
| Schema Agent | Yes | Identify relevant tables |
| SQL Agent | Yes | Generate SQL query |
| Retriever Agent | No | Pure database execution |
| Synthesizer Agent | Yes | Write natural language answer |

**3 LLM calls per request** (4 if ChromaDB fallback triggers)

---

## Key Design Decisions

| Decision | Reason |
|---|---|
| Sequential pipeline | Each agent depends on the previous agent's output |
| Schema introspection at runtime | Always reflects the real DB — no hardcoded schema |
| Hallucination guard in Schema Agent | LLM cannot invent tables that don't exist |
| Safety guard in Retriever Agent | Prevents any write operation from executing |
| Graceful fallbacks at every step | Pipeline never crashes — always returns a response |
| ChromaDB as fallback | Handles questions that SQL cannot answer |
| Logging every request | Full audit trail for debugging and evaluation |

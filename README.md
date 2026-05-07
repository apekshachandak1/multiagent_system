<div align="center">

# Multi-Agent System

### Natural Language → SQL → Human Answer

https://github.com/user-attachments/assets/1ce84f74-efce-4a1e-97f5-b5aa5849b4df


<br/>

Natural Language to SQL Querying using Multi-Agent AI Architecture, PostgreSQL, Ollama, and ChromaDB.

Ask database questions in plain English → Generate SQL automatically → Execute queries → Return human-readable answers.

<br/>

</div>

---


## How the System Works

The system intelligently:

-  **Understands** the user question using a local LLM (llama3.2)
-  **Identifies** relevant database tables automatically
-  **Generates** SQL queries without any manual input
-  **Executes** queries securely (SELECT only — no data modification ever)
-  **Returns** readable responses in plain English

---

## Objective

The main objective of this project is to create an AI-powered assistant capable of:

- Converting natural language into SQL queries
- Reducing manual database interaction
- Providing human-readable answers from relational databases
- Using multiple AI agents collaboratively for better accuracy
- Supporting Retrieval-Augmented Generation (RAG) fallback using vector search

---

## Testing Highlights

>  **235+ natural language questions** were tested separately across all query types — lookups, filters, aggregations, joins, and temporal queries.
>
>  **201 out of 235 questions answered correctly** (~85% success rate)
>
>  All test questions, responses, and pass/fail results are documented in `backend/logs/Tested Q&A.md`
>
>  The generated `app.log` file contains detailed execution records for every query — including which tables were selected, the SQL generated, row count, and the full answer.

---
## Architecture

The system is built around a sequential multi-agent pipeline. Each agent has a single responsibility and passes its output to the next.

```
User Question (React UI)
         │
         ▼
   ┌─────────────────────┐
   │   Schema Agent      │  Introspects PostgreSQL schema via SQL.
   │                     │  Sends schema + question to llama3.2.
   │                     │  Returns: relevant tables + columns.
   │                     │  Guard: LLM can only pick real tables.
   └──────────┬──────────┘
              │
         ▼
   ┌─────────────────────┐
   │    SQL Agent        │  Receives schema subset + question.
   │                     │  Uses llama3.2 to generate PostgreSQL.
   │                     │  Handles JOINs, GROUP BY, date filters.
   │                     │  Enforces SELECT-only queries.
   └──────────┬──────────┘
              │
         ▼
   ┌─────────────────────┐
   │  Retriever Agent    │  Executes SQL via psycopg2.
   │                     │  Returns rows as list of dicts.
   │                     │  On failure → triggers RAG fallback.
   └──────────┬──────────┘
              │
         ▼
   ┌─────────────────────┐
   │ Synthesizer Agent   │  Sends rows + question to llama3.2.
   │                     │  Returns a clean natural language answer.
   │                     │  Handles empty sets, errors, trends.
   └──────────┬──────────┘
              │
         ▼
   JSON Response → React UI + app.log
```

**RAG Fallback:** If SQL returns an error or 0 rows, the system automatically queries ChromaDB using semantic similarity search and answers from embedded documents instead.

---
Agent Explanations

### Agent 1 — Schema Agent (`agents/schema_agent.py`)

**Purpose:**
Determine which tables and columns in the database are relevant to the user's question. This prevents sending the entire schema to the LLM every time and reduces hallucination risk.

**Input:**
- User's natural language question (string)

**Output:**
```json
{
  "relevant_tables": ["customers", "orders"],
  "relevant_columns": {
    "customers": ["name", "city"],
    "orders": ["order_date", "status"]
  },
  "reasoning": "Need customers for names, orders for date filtering",
  "schema_subset": { "customers": [...], "orders": [...] }
}
```

**How it works:**
1. Calls `db.get_full_schema()` which introspects PostgreSQL's `information_schema` to get all real table and column names
2. Formats the schema as readable text
3. Sends the schema + question to `llama3.2` via Ollama with a strict prompt
4. The prompt explicitly lists only real table names — LLM cannot invent tables
5. After getting the response, filters out any hallucinated table names that don't exist in the real schema
6. Returns only the relevant subset of the schema

**Hallucination Guard:**
The prompt says: *"The database contains ONLY these tables: customers, employees, products, orders, sales. Do NOT reference any table not in this list."* Any table the LLM invents is filtered out in post-processing.

**Connected modules:** `database/db.py`, `agents/utils.py`

---

### Agent 2 — SQL Agent (`agents/sql_agent.py`)

**Purpose:**
Generate a valid, executable PostgreSQL SELECT query based on the schema subset and user question.

**Input:**
- User's natural language question (string)
- Output from Schema Agent (dict with `schema_subset` and `relevant_tables`)

**Output:**
```json
{
  "sql": "SELECT c.name, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.name ORDER BY order_count DESC LIMIT 1",
  "explanation": "Joins customers and orders, counts orders per customer, returns the top one",
  "query_type": "aggregation"
}
```

**How it works:**
1. Receives the schema subset from Schema Agent
2. Formats only the relevant tables and columns into a prompt
3. Sends to `llama3.2` with strict rules:
   - Only SELECT queries allowed
   - Only use tables from the allowed list
   - Use proper PostgreSQL date functions for temporal queries
   - Use JOINs when multiple tables are needed
4. Parses the JSON response using `utils.parse_json()`
5. If parsing fails, returns a safe fallback with `parse_error` flag so the pipeline doesn't crash

**Query types handled:** lookup, filter, aggregation, join, temporal (monthly, yearly, quarterly)

**Connected modules:** `agents/utils.py`

---

### Agent 3 — Retriever Agent (`agents/retriever_agent.py`)

**Purpose:**
Execute the generated SQL query against the real PostgreSQL database and return the raw rows.

**Input:**
- Output from SQL Agent (dict with `sql` key)

**Output:**
```json
{
  "rows": [{"name": "Alice Johnson", "order_count": 7}],
  "row_count": 1,
  "sql_executed": "SELECT ...",
  "error": null
}
```

**How it works:**
1. Extracts the SQL string from the SQL Agent output
2. **Safety check:** reads the first word of the SQL — if it's not `SELECT` or `WITH`, the query is blocked immediately and an error is returned. This prevents any INSERT/UPDATE/DELETE/DROP from ever running.
3. Calls `db.execute_query(sql)` which opens a psycopg2 connection, executes the query, and returns rows as a list of Python dicts
4. Returns rows, row count, and any error message
5. If an error occurs or row count is 0, `main.py` triggers the ChromaDB RAG fallback

**This agent has no LLM calls** — it is purely a database execution layer.

**Connected modules:** `database/db.py`

---

### Agent 4 — Synthesizer Agent (`agents/synthesizer_agent.py`)

**Purpose:**
Convert raw database rows into a clear, friendly, human-readable natural language answer.

**Input:**
- User's original question (string)
- Output from Retriever Agent (dict with `rows`, `row_count`, `error`)
- Output from SQL Agent (dict with `sql`)

**Output:**
```json
{
  "answer": "Alice Johnson placed the most orders in 2024 with a total of 7 orders.",
  "summary": "Top customer by order count in 2024"
}
```

**How it works:**
1. Checks for error conditions first:
   - If SQL generation failed (`parse_error`) → returns a friendly "please rephrase" message
   - If SQL execution failed → returns a friendly error with the reason
   - If 0 rows returned → returns "no records found" message
2. For successful results, takes up to 20 rows (to avoid token overflow) and formats them as text
3. Sends rows + question to `llama3.2` with instructions to write a concise, data-driven answer
4. If JSON parsing fails, uses the raw LLM response as the answer (graceful fallback)

**Connected modules:** `agents/utils.py`

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 18, Axios | Chat UI with dark/light mode |
| Backend | FastAPI, Uvicorn | REST API, agent orchestration |
| LLM | Ollama `llama3.2` | Schema analysis, SQL generation, synthesis |
| Database | PostgreSQL 14+, psycopg2 | Relational data store |
| Vector Store | ChromaDB | Semantic search RAG fallback |
| Embeddings | sentence-transformers | Document vectorization for ChromaDB |
| Logging | Python `logging` | Timestamped request + answer logs |

---

## Database Schema

5 interrelated tables seeded with realistic Indian business data:

| Table | Rows | Key Columns |
|---|---|---|
| `customers` | 50 | `customer_id`, `name`, `city`, `country`, `created_at` |
| `employees` | 20 | `employee_id`, `name`, `department`, `role`, `salary` |
| `products` | 30 | `product_id`, `name`, `category`, `price`, `stock` |
| `orders` | 100 | `order_id`, `customer_id`, `employee_id`, `order_date`, `status` |
| `sales` | 150 | `sale_id`, `order_id`, `product_id`, `quantity`, `total_price` |

---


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

           
## Key Features

### 🔒 Read-Only SQL Security Guard
**File:** `backend/agents/retriever_agent.py`

The Retriever Agent checks the first word of every generated SQL query before executing it. If the query starts with anything other than `SELECT` or `WITH`, it is blocked immediately and an error is returned. This means no `INSERT`, `UPDATE`, `DELETE`, or `DROP` can ever run against the database — even if the LLM generates one by mistake.

---

### 🔍 Hallucination Guard in Schema Agent
**File:** `backend/agents/schema_agent.py`

LLMs sometimes invent table names that do not exist. To prevent this, the Schema Agent explicitly tells the LLM: *"These are the ONLY tables that exist — do not use any other."* After the LLM responds, the agent runs a second filter that removes any table name from the output that does not actually exist in the real database. This prevents the SQL Agent from generating queries with fake tables.

---

### 📜 Structured Logging System
**File:** `backend/main.py`, output → `backend/logs/app.log`

Python's built-in `logging` module is configured to write every request to a log file with timestamps. Each log entry includes: the question asked, which tables were selected, the SQL that was generated, how many rows were returned, and the full natural language answer. Logs are written to both the terminal and the file simultaneously.

---

### 🧪 Automated Bulk Testing Script
**File:** `backend/test_questions.py`

A standalone Python script that reads all questions from `questions.txt`, sends each one to the live API, and records whether it passed or failed. It generates a `test_results.txt` report and automatically removes failed questions from `questions.txt` (with a backup created first). This made it possible to validate 235 questions systematically without manual testing.

---

### 📊 235+ Questions Tested and Documented
**File:** `backend/logs/Tested Q&A.md`

Over 235 natural language questions were tested across all 5 tables and all query types — lookups, filters, aggregations, joins, and temporal queries. Results are documented with pass/fail status. 201 out of 235 questions were answered correctly (~85% success rate). The 34 failures are documented with reasons.

---

### 🌗 Dark / Light Mode
**File:** `frontend/src/App.jsx`, `frontend/src/App.css`

The React UI includes a theme toggle button that switches between dark and light mode. The preference is applied instantly without a page reload. Query history is also maintained per session so users can scroll back through previous questions and answers.

---

## Project Structure

```
multiagent-rag/
├── backend/
│   ├── main.py                    # FastAPI app — /ask and /health
│   ├── requirements.txt
│   ├── .env.example
│   ├── test_questions.py          # Bulk question tester script
│   ├── logs/
│   │   └── app.log                # Timestamped request + answer log
│   ├── agents/
│   │   ├── schema_agent.py        # Agent 1 — table + column selection
│   │   ├── sql_agent.py           # Agent 2 — SQL generation
│   │   ├── retriever_agent.py     # Agent 3 — SQL execution
│   │   ├── synthesizer_agent.py   # Agent 4 — natural language answer
│   │   └── utils.py               # JSON parsing helpers
│   ├── database/
│   │   ├── db.py                  # psycopg2 connection + schema introspection
│   │   └── schema.sql             # DDL + seed data (run this first)
│   └── vector_store/
│       └── chroma_store.py        # ChromaDB add/query + RAG fallback
└── frontend/
    └── src/
        ├── App.jsx                # Chat interface, intermediate steps panel
        └── App.css                # Dark/light mode, responsive layout
```

---

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- [Ollama](https://ollama.com) installed locally

---

### Step 1 — Pull the model

```bash
ollama pull llama3.2
```

Ollama must be running at `http://localhost:11434` before you start the backend.

---

### Step 2 — Create the database

```bash
psql -U postgres -c "CREATE DATABASE ragdb;"
psql -U postgres -d ragdb -f backend/database/schema.sql
```

This creates all 5 tables, seeds the data, and creates the `v_sales_summary` view.

---

### Step 3 — Configure environment

```bash
cd backend
cp .env.example .env
```

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ragdb
DB_USER=postgres
DB_PASSWORD=yourpassword
```

---

### Step 4 — Start the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

API available at `http://localhost:8000`

---

### Step 5 — Start the frontend

```bash
cd frontend
npm install
npm start
```

UI available at `http://localhost:3000`

---

## API Reference

### `POST /ask`

```json
// Request
{ "question": "Which customer placed the most orders?" }

// Response
{
  "question": "Which customer placed the most orders?",
  "answer": "Alice Johnson placed the most orders with a total of 3 orders.",
  "summary": "Top customer by order count",
  "used_fallback": false,
  "intermediate_steps": {
    "schema_agent": {
      "relevant_tables": ["customers", "orders"],
      "reasoning": "Need customers for names, orders for count aggregation."
    },
    "sql_agent": {
      "sql": "SELECT c.name, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.name ORDER BY order_count DESC LIMIT 1;",
      "query_type": "aggregation"
    },
    "retriever_agent": {
      "row_count": 1,
      "error": null
    }
  }
}
```

### `GET /health`

```json
{ "status": "ok", "message": "Multi-Agent RAG API is running." }
```

---

## Sample Questions

**Customers**
```
Show all customers from Mumbai who placed orders
Which customer placed the most orders?
List customers with total spending greater than ₹50,000
Which city has the most customers?
```

**Orders**
```
Count orders by status (completed, cancelled, pending)
Show all orders placed in 2024
What is the average order value?
How many orders were cancelled in 2024?
Show orders with amount greater than ₹10,000
```

**Products & Sales**
```
Which product has the highest sales quantity?
Show total revenue by product category
What is the total revenue in 2024?
List top 5 products by revenue
```

**Employees**
```
List all employees in the Sales department
Which department has the highest average salary?
Who is the highest paid employee?
Which employee handled the most orders?
```

**Analytics**
```
Compare revenue between 2023 and 2024
Show monthly sales totals for 2024
Show quarterly revenue breakdown for 2024
What are the top 5 cities by number of orders?
```

---

## Logging

All requests are written to `backend/logs/app.log`:

```
2026-05-07 14:30:01 [INFO] [Schema Agent] Processing: Show all customers from Mumbai
2026-05-07 14:30:01 [INFO] [Schema Agent] Tables: ['customers']
2026-05-07 14:30:02 [INFO] [SQL Agent] Query: SELECT * FROM customers WHERE city = 'Mumbai'
2026-05-07 14:30:02 [INFO] [Retriever Agent] Rows: 3, Error: None
2026-05-07 14:30:04 [INFO] [Synthesizer Agent] Answer:
There are 3 customers from Mumbai: Alice Johnson, Frank Miller, and Priya Patel.

```

---

## Test Results

Validated against **235 real-world questions** spanning all 5 tables and query types:

| Result | Count | Rate |
|---|---|---|
| ✅ Answered correctly | 201 | ~85% |
| ❌ Failed | 34 | ~15% |

Failures are mostly caused by:
- Complex multi-hop joins across 4+ tables simultaneously
- Ambiguous temporal phrasing (e.g. "recent", "last few months")
- Edge cases where `llama3.2` generates a slightly wrong column alias

---

## Why Not Hosted?

This project runs `llama3.2` inference locally via Ollama. Hosting it would require a dedicated GPU server for LLM inference, which isn't configured here. The tradeoff is:

- ✅ Zero API cost
- ✅ No data leaves your machine
- ✅ Works fully offline
- ⚠️ Response time is 5–15 seconds depending on your hardware

---

## Known Limitations

- ChromaDB is empty by default — add documents via `add_documents()` in `chroma_store.py` to enable RAG fallback
- `llama3.2` can occasionally generate wrong column names; the Schema Agent filters most hallucinations but not all
- No authentication on the API — add middleware before any production use

---

<div align="center">

Built with 🧠 + ☕ &nbsp;|&nbsp; Runs fully local &nbsp;|&nbsp; No cloud required

</div>

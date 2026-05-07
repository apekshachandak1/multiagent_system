"""
main.py
FastAPI backend - Multi-Agent RAG System
POST /ask  → runs the 4-agent pipeline
GET  /health → health check
"""

import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import traceback

from agents import schema_agent, sql_agent, retriever_agent, synthesizer_agent
from vector_store.chroma_store import rag_fallback_answer

# ── Logging Setup ────────────────────────────────────────────────────────────
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "app.log"), encoding="utf-8"),
        logging.StreamHandler(),  # also print to terminal
    ],
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Multi-Agent RAG System",
    description="Natural language querying of a relational PostgreSQL database.",
    version="1.0.0",
)

# Allow React frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # In production, replace with your frontend URL
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ────────────────────────────────────────────────

class AskRequest(BaseModel):
    question: str


class IntermediateSteps(BaseModel):
    schema_agent: dict
    sql_agent: dict
    retriever_agent: dict


class AskResponse(BaseModel):
    question: str
    answer: str
    summary: str
    intermediate_steps: IntermediateSteps
    used_fallback: bool = False


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "message": "Multi-Agent RAG API is running."}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    used_fallback = False

    try:
        # ── Step 1: Schema Agent ──────────────────────────────────────────
        logger.info(f"[Schema Agent] Processing: {question}")
        schema_result = schema_agent.run(question)
        logger.info(f"[Schema Agent] Tables: {schema_result.get('relevant_tables')}")

        # ── Step 2: SQL Generator Agent ───────────────────────────────────
        logger.info("[SQL Agent] Generating SQL...")
        sql_result = sql_agent.run(question, schema_result)
        logger.info(f"[SQL Agent] Query: {sql_result.get('sql')}")

        # ── Step 3: Retriever Agent ───────────────────────────────────────
        logger.info("[Retriever Agent] Executing SQL...")
        retriever_result = retriever_agent.run(sql_result)
        logger.info(f"[Retriever Agent] Rows: {retriever_result.get('row_count')}, Error: {retriever_result.get('error')}")

        # ── Fallback: Vector Store RAG if SQL failed ──────────────────────
        if retriever_result.get("error") or retriever_result.get("row_count") == 0:
            logger.warning("[Fallback] SQL failed or empty. Trying vector store RAG...")
            fallback = rag_fallback_answer(question)
            if fallback.get("answer"):
                used_fallback = True
                logger.info(f"[Fallback] Answer:\n{fallback['answer']}\n")
                return AskResponse(
                    question=question,
                    answer=fallback["answer"],
                    summary="Answer retrieved from document knowledge base (SQL fallback).",
                    intermediate_steps=IntermediateSteps(
                        schema_agent=schema_result,
                        sql_agent=sql_result,
                        retriever_agent=retriever_result,
                    ),
                    used_fallback=True,
                )

        # ── Step 4: Synthesizer Agent ─────────────────────────────────────
        logger.info("[Synthesizer Agent] Generating answer...")
        synth_result = synthesizer_agent.run(question, retriever_result, sql_result)
        answer = synth_result.get("answer", "Unable to generate an answer.")
        logger.info(f"[Synthesizer Agent] Answer:\n{answer}\n")

        return AskResponse(
            question=question,
            answer=answer,
            summary=synth_result.get("summary", ""),
            intermediate_steps=IntermediateSteps(
                schema_agent=schema_result,
                sql_agent=sql_result,
                retriever_agent=retriever_result,
            ),
            used_fallback=used_fallback,
        )

    except Exception as e:
        logger.error(f"[ERROR] {traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing your question: {str(e)}",
        )

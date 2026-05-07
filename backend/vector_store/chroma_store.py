"""
vector_store/chroma_store.py
OPTIONAL BONUS: ChromaDB vector store for RAG fallback when SQL fails.
Stores document chunks (e.g., PDFs, notes) and retrieves relevant ones.
"""

import os
import chromadb
from chromadb.utils import embedding_functions

CHROMA_PATH = "./chroma_data"
COLLECTION_NAME = "company_docs"


def _get_collection():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    ef = embedding_functions.DefaultEmbeddingFunction()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
    )


def add_documents(docs: list[dict]):
    """
    Add documents to the vector store.
    docs: [{"id": "doc1", "text": "...", "metadata": {...}}]
    """
    collection = _get_collection()
    collection.upsert(
        ids=[d["id"] for d in docs],
        documents=[d["text"] for d in docs],
        metadatas=[d.get("metadata", {}) for d in docs],
    )


def query_documents(query: str, n_results: int = 5) -> list[dict]:
    """
    Query the vector store and return top-N relevant documents.
    """
    collection = _get_collection()
    results = collection.query(query_texts=[query], n_results=n_results)
    docs = []
    for i, doc in enumerate(results["documents"][0]):
        docs.append({
            "text": doc,
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })
    return docs


def rag_fallback_answer(user_question: str) -> dict:
    """
    When SQL fails, use vector search + Claude to answer from documents.
    """
    import anthropic
    docs = query_documents(user_question, n_results=5)

    if not docs:
        return {
            "answer": "No relevant documents found in the knowledge base either.",
            "source": "vector_store",
        }

    context = "\n\n".join(f"[Document {i+1}]: {d['text']}" for i, d in enumerate(docs))

    client = anthropic.Anthropic()
    prompt = f"""You are a helpful assistant with access to company documents.

User question: "{user_question}"

Relevant documents from knowledge base:
{context}

Answer the question based on the documents above. If you cannot find the answer, say so.
Keep your answer clear and concise (under 200 words).
"""
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
    )
    return {
        "answer": response.content[0].text.strip(),
        "source": "vector_store",
        "documents_used": len(docs),
    }

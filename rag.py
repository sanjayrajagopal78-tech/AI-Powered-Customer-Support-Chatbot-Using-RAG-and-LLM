"""Embeddings and vector search (Gemini + Postgres pgvector)."""
import os
import psycopg
import requests

EMBED_MODEL = "gemini-embedding-2"
DIM = 768

def embed(text):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{EMBED_MODEL}:embedContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=30,
        json={"content": {"parts": [{"text": text}]}, "output_dimensionality": DIM})
    r.raise_for_status()
    return str(r.json()["embedding"]["values"])

def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10)

def search(question, k=4):
    vector = embed(f"task: question answering | query: {question}")
    with connect() as db:
        rows = db.execute("SELECT content FROM faq ORDER BY embedding <=> %s::vector LIMIT %s",
                          (vector, k)).fetchall()
    if not rows:
        raise RuntimeError("faq table is empty: run ingest.py")
    return "\n".join(r[0] for r in rows)

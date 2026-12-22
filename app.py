import json, os, re, uuid
from pathlib import Path
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from rag import search

BASE = Path(__file__).parent
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
ORDERS = json.loads((BASE / "orders.json").read_text(encoding="utf-8"))
app = FastAPI()

class Turn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=1000)

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field(default=[], max_length=6)

class Ticket(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    contact: str = Field(min_length=6, max_length=100)

def handoff(reply="I can pass this to our support team."):
    return {"reply": reply + " Leave your email or phone number below.", "handoff": True}

@app.post("/chat")
def chat(m: Message):
    text = m.text.strip()
    if re.search(r"\b(human|agent|angry|worst|useless|complaint|fraud)\b", text, re.I):
        return handoff()
    order = re.search(r"\bORD\d+\b", text, re.I)
    if order:
        oid = order[0].upper()
        digits = re.search(r"\b\d{4}\b", text)
        if not digits:
            return {"reply": f"Send the order number with the last 4 digits of your phone, like: {oid} 1234"}
        o = ORDERS.get(oid)
        if not o or o["phone_last4"] != digits[0]:
            return {"reply": "Those details don't match an order. Please check them."}
        return {"reply": f"Order {oid} ({o['item']}): {o['status']}.",
                "order": {"id": oid, "item": o["item"], "status": o["status"]}}
    try:
        previous = next((t.content for t in reversed(m.history) if t.role == "user"), "")
        context = search(f"{previous}\n{text}".strip())  # retrieval
        system = ("You are a shop's support assistant. Answer briefly, in plain text, using only the FAQ. "
              "If the FAQ does not answer, reply exactly NO_ANSWER.\n\nFAQ:\n" + context)
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", timeout=30,
            headers={"Authorization": f"Bearer {os.environ['GEMINI_API_KEY']}"},
            json={"model": MODEL,
                  "messages": [{"role": "system", "content": system},
                               *[t.model_dump() for t in m.history],
                               {"role": "user", "content": text}]})
        r.raise_for_status()
        answer = (r.json()["choices"][0]["message"]["content"] or "").strip()
    except Exception as e:
        print("LLM error:", repr(e))
        return handoff("I can't answer right now.")
    return handoff() if not answer or "NO_ANSWER" in answer else {"reply": answer}

@app.post("/ticket")
def ticket(t: Ticket):
    number = "T-" + uuid.uuid4().hex[:8].upper()
    try:
        import psycopg
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as db:
            db.execute("CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, message TEXT, "
                       "contact TEXT, created TIMESTAMPTZ DEFAULT now())")
            db.execute("INSERT INTO tickets(id,message,contact) VALUES (%s,%s,%s)",
                       (number, t.text, t.contact))
    except Exception as e:
        print("DB error:", repr(e))
        raise HTTPException(503, "Could not save the ticket")
    return {"reply": f"Sent. Your ticket number is {number}."}

@app.get("/")
def home():
    return FileResponse(BASE / "index.html")

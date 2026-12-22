import json, os, re
from pathlib import Path
import requests
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

BASE = Path(__file__).parent
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
ORDERS = json.loads((BASE / "orders.json").read_text(encoding="utf-8"))
FAQ = (BASE / "faq.md").read_text(encoding="utf-8")
app = FastAPI()

class Turn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=1000)

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field(default=[], max_length=6)

def handoff(reply="Please contact our support team."):
    return {"reply": reply + " Our team is available Monday to Saturday, 9 am to 6 pm."}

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
        system = ("You are a shop's support assistant. Answer briefly, in plain text, using only the FAQ. "
              "If the FAQ does not answer, reply exactly NO_ANSWER.\n\nFAQ:\n" + FAQ)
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

@app.get("/")
def home():
    return FileResponse(BASE / "index.html")

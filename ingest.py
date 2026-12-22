"""Load faq.md into the vector database. Run again after editing faq.md."""
from pathlib import Path
from rag import DIM, connect, embed

text = (Path(__file__).parent / "faq.md").read_text(encoding="utf-8")
chunks = [c.strip() for c in text.split("\n\n") if c.strip()]
rows = [(c, embed(f"title: none | text: {c}")) for c in chunks]

with connect() as db:  # one transaction: old data stays if anything fails
    db.execute("CREATE EXTENSION IF NOT EXISTS vector")
    db.execute(f"CREATE TABLE IF NOT EXISTS faq(content TEXT, embedding vector({DIM}))")
    db.execute("DELETE FROM faq")
    for row in rows:
        db.execute("INSERT INTO faq VALUES (%s, %s::vector)", row)
print(f"Loaded {len(rows)} entries")

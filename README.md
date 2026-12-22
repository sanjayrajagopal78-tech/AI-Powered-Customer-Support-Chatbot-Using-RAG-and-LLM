# Support chatbot (Vercel)

1. Get an API key at https://aistudio.google.com
2. Push this folder to GitHub and import it in Vercel.
3. In the Vercel project, add a Postgres database from the Marketplace (Neon, for example).
4. Set env vars `GEMINI_API_KEY` and `DATABASE_URL` (optional: `GEMINI_MODEL`), then redeploy.
5. Load the FAQ into the vector database (needed once, and after every faq.md edit):
   set the same two env vars on your computer, then `pip install -r requirements.txt` and `python ingest.py`.

Local: set the same two env vars, `pip install -r requirements.txt`, `uvicorn app:app --reload`.

faq.md and orders.json hold SAMPLE data. Replace them before going live.
Tickets are in the `tickets` table.

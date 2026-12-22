# Support chatbot (Vercel)

1. Get an API key at https://aistudio.google.com
2. Push this folder to GitHub and import it in Vercel.
3. Set the env var `GEMINI_API_KEY` (optional: `GEMINI_MODEL`), then redeploy.

Local: set the same env var, `pip install -r requirements.txt`, `uvicorn app:app --reload`.

faq.md and orders.json hold SAMPLE data. Replace them before going live.

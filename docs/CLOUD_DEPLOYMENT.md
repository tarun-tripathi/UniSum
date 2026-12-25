# UniSum Cloud Deployment Guide

This guide is for the cloud Streamlit implementation in `app.py` and `rag_core.py`. It is separate from the original local FastAPI/ChromaDB setup.

## Prerequisites

- GitHub access to this repository.
- A separate Supabase project for UniSum.
- A Gemini API key and a model enabled for that key.
- A Streamlit Community Cloud account.
- A Python 3.11 environment for local checks.

Do not reuse any other project's database or secrets. In particular, keep MTSL Intel's Neon database and credentials separate from UniSum.

## 1. Create the Supabase database

1. Create a new Supabase project named `UniSum`.
2. Save the database password in a password manager; do not commit it.
3. Open **SQL Editor → New query**.
4. Paste the complete contents of `supabase/schema.sql`.
5. Run the script and confirm it completes without SQL errors.

The schema creates pgvector-backed chunk storage, a similarity-search RPC and shared daily quota tracking. The cloud code expects the vector extension in the `extensions` schema and 384-dimensional embeddings.

## 2. Configure Gemini

1. Create an API key in Google AI Studio.
2. Confirm the model you intend to use is available to that key.
3. Review the current rate limits, pricing, free-tier availability and data-use terms.
4. Set `GEMINI_MODEL` to the model ID you have verified.

The repository's current default is `gemini-3.1-flash-lite`; model availability and quotas may change. Do not assume a free quota is unlimited.

## 3. Configure Streamlit secrets

In Streamlit Community Cloud, open the app's settings and add:

```toml
SUPABASE_URL = "https://YOUR-UNISUM-PROJECT.supabase.co"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_UNISUM_SERVICE_ROLE_KEY"
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-3.1-flash-lite"
```

Use the service-role key only on the server side. Never add it to client-side code, a committed file or a public issue. Do not send secrets in chat.

For local testing, create a local `.env` from `.env_example`; the file is ignored by Git.

## 4. Deploy the Streamlit app

1. Connect `tarun-tripathi/UniSum` to Streamlit Community Cloud.
2. Choose the reviewed branch/commit that contains the cloud app.
3. Set the app's main file to `app.py`.
4. Add the secrets from the previous section.
5. Deploy and inspect the app logs if startup fails.

The root `requirements.txt` is the cloud dependency set. The legacy FastAPI/ChromaDB dependencies are in `requirements-local.txt` and should not be installed for the cloud Streamlit app.

## 5. Local smoke checks

Install the cloud dependencies:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

Set the four environment variables in `.env`, then run:

```bash
python -m compileall -q app.py rag_core.py youtube_utils.py
python -m unittest test_youtube_utils -v
streamlit run app.py
```

These commands check syntax, helper tests and local startup. They do not validate the deployed database or Gemini service.

## 6. End-to-end validation checklist

Run these checks against the deployed app using non-sensitive sample content:

- [ ] **PDF:** upload a text-based PDF within 10 MB and 100 pages.
- [ ] Confirm PDF indexing completes and reports a chunk count.
- [ ] Ask a question whose answer is plainly in the PDF.
- [ ] Ask a question not answered by the PDF and verify the grounded fallback.
- [ ] **Website:** fetch a public HTTPS HTML page and ask a question about its content.
- [ ] **YouTube:** use a video with available captions and ask a question about the transcript.
- [ ] In Supabase Table Editor, confirm rows appear in `document_chunks` with 384-dimensional embeddings and correct source/session identifiers.
- [ ] Confirm the query results come from the selected source, not another source.
- [ ] Confirm the shared quota rejects requests after 10 indexing jobs or 50 questions during a UTC day.
- [ ] Use **Clear session data** and verify rows for the current session ID are deleted.
- [ ] Leave the app idle, revisit it and observe the cold-start behaviour.
- [ ] Check Streamlit logs for runtime errors; never copy secret values into shared logs or screenshots.

Do not mark the cloud deployment fully validated until all three source types and the database retrieval path pass.

## 7. Current demo constraints

- PDF: 10 MB, 100 pages, selectable text only; OCR is not included.
- Webpage: public HTTPS HTML, 5 MB response maximum. Login-protected or JavaScript-rendered pages may fail.
- YouTube: a transcript/caption track must be available.
- Maximum 1,000 chunks per source.
- Shared application-level quota: 10 source indexing jobs and 50 questions per UTC day.
- Retrieval returns up to 10 chunks.
- Old rows are cleaned opportunistically during indexing/query activity when they are older than 24 hours. This is not a guaranteed scheduled deletion service.
- Session UUIDs are not authentication. The app is a public demo, not a production multi-tenant application.
- Free hosting may sleep; database and LLM quotas/availability are provider-controlled and may change.

## 8. Troubleshooting

| Symptom | What to check |
|---|---|
| Cloud services not configured | Confirm all required secrets are present and names match exactly. |
| Supabase authentication error | Confirm the project URL and service-role key belong to the UniSum project. |
| Missing table/function error | Re-run or inspect `supabase/schema.sql` in the UniSum project. |
| Vector dimension error | Keep the schema at 384 dimensions and use the configured all-MiniLM-L6-v2 embedding model for both documents and questions. |
| Gemini error or quota response | Verify model ID, API key, current model availability and account quota. |
| PDF extracts no text | The PDF may be scanned; OCR is not currently implemented. |
| Website cannot be fetched | Check HTTPS, public accessibility, response type/size, redirects and whether the page relies on JavaScript. |
| YouTube transcript error | Verify the video has captions available through the transcript service. |
| Slow first request | Streamlit may have been sleeping, and the embedding model may need to load/download on cold start. |

## Related files

- [README](../README.md)
- [Architecture](ARCHITECTURE.md)
- [Supabase schema](../supabase/schema.sql)
- [Cloud RAG implementation](../rag_core.py)
- [Streamlit app](../app.py)

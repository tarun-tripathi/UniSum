# UniSum — Multi-Source RAG Assistant

UniSum is a team-built B.Tech major project from LNCT Bhopal (Session 2025–26). It lets a user add a PDF, public webpage or YouTube transcript, then ask questions answered from the retrieved source content.

**Team:** Tarun Tripathi · Vatsalya Shukla · Vishnu Kumar  
**Project guide:** Prof. Harsh Nigam  
**Tarun's documented contribution:** RAG pipeline work covering text chunking, embeddings, vector retrieval and grounded prompting.

> **Project status:** Finalized as a B.Tech major project demo. The repository contains both the original local FastAPI/ChromaDB implementation and the live cloud Streamlit app using Supabase PostgreSQL with pgvector and Gemini. The public demo is intended for non-confidential sample material and is not a production service.

## Application

- **Public Streamlit demo:** https://unisum.streamlit.app/
- **Project showcase:** https://tarun-tripathi.github.io/UniSum/
- **GitHub repository:** https://github.com/tarun-tripathi/UniSum

Use non-confidential sample material in the public demo. Uploaded content and questions are processed by third-party hosting and AI services. The hosted Streamlit demo deploys from `deployment/cloud-demo` (UI files synced from `main`), and GitHub Pages serves `docs/` from `main`.

## Architecture at a glance

UniSum currently has two distinct execution paths. They share the RAG concept and embedding model, but they do not share a vector database.

### Cloud application

```text
PDF / public HTTPS webpage / YouTube captions
                     |
              Text extraction
                     |
        Chunking (450 chars, 50 overlap)
                     |
     all-MiniLM-L6-v2 embeddings (384 dimensions)
                     |
       Supabase PostgreSQL + pgvector
                     |
          Cosine-similarity retrieval
                     |
              Retrieved context
                     |
             Gemini API answer
```

- **UI and application runtime:** Streamlit Community Cloud
- **Vector database:** Supabase-hosted PostgreSQL with the pgvector extension
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2`, generated with FastEmbed/ONNX
- **Vector size:** 384 dimensions
- **Similarity:** cosine distance in pgvector
- **Answer generation:** Google Gemini API; model configured by `GEMINI_MODEL`
- **Extraction:** PyMuPDF (PDF), Requests + BeautifulSoup (web), YouTube Transcript API (captions)
- **Chunking:** LangChain RecursiveCharacterTextSplitter, 450-character chunks and 50-character overlap

The cloud path is implemented in `app.py` and `rag_core.py`. It runs the RAG workflow inside the Streamlit process; it does not make a request to a developer's `localhost:8000` server.

### Original local API

```text
PDF / website / YouTube transcript
               |
        FastAPI endpoints
               |
       LangChain text splitting
               |
 Hugging Face sentence-transformer embeddings
               |
       Local ChromaDB persistence
               |
      Similarity retrieval + context
               |
       DeepSeek-R1 via HF endpoint
```

- **API:** FastAPI, served locally with Uvicorn
- **Vector store:** open-source ChromaDB, persisted in `chroma_db/`
- **Embeddings:** Hugging Face `sentence-transformers/all-MiniLM-L6-v2`
- **Generation:** DeepSeek-R1 through Hugging Face Inference Endpoint integration
- **Entry point:** `main.py`

The original local implementation is retained as a separate learning/development path. It is not the database backend used by the cloud Streamlit app.

## Why PostgreSQL + pgvector for the cloud version?

The project originally used a local ChromaDB persistence directory. A local folder on a developer's laptop is not a suitable shared persistence layer for a public cloud app: the hosted app needs a database reachable independently of that laptop.

For the cloud version, we selected Supabase-managed PostgreSQL with pgvector because it provides a hosted relational database and vector similarity search in one service. This is a deployment and operations choice—not a claim that open-source ChromaDB has been discontinued.

**ChromaDB clarification:** Chroma's hosted product, Chroma Cloud, has a separate wind-down. Chroma's official notice says the hosted service's writes ended on 7 December 2026 and reads ended on 22 December 2026. The open-source ChromaDB project remains available under Apache 2.0 and is not the service being wound down. See [Chroma's wind-down notice](https://www.trychroma.com/cloud-wind-down/) and [ChromaDB project page](https://www.trychroma.com/products/chromadb).

## Repository layout

```text
app.py                       Cloud Streamlit interface
.streamlit/config.toml       Streamlit light-mode theme config
rag_core.py                  Cloud extraction, embeddings, pgvector retrieval and Gemini calls
supabase/schema.sql          Schema for the separate UniSum Supabase project
main.py                      Original local FastAPI + ChromaDB API
youtube_utils.py             YouTube URL parsing and transcript compatibility
requirements.txt             Cloud app dependencies
requirements-local.txt       Original local API dependencies
.env_example                 Environment-variable template (contains placeholders only)
secrets.example.toml         Streamlit secrets template (contains placeholders only)
docs/index.html              Project showcase site (GitHub Pages)
docs/styles.css              Showcase stylesheet (light workspace theme)
docs/script.js               Showcase interactive preview and navigation logic
docs/ARCHITECTURE.md         Architecture, data flow and security boundaries
docs/CLOUD_DEPLOYMENT.md     Supabase and Streamlit deployment instructions
MANUAL_TESTING.md            Original local API manual testing guide
test_youtube_utils.py        YouTube helper unit tests
```

## Cloud setup

### 1. Create a separate Supabase project

Create a new Supabase project for **UniSum**. Do not use the MTSL Intel database or credentials.

In the UniSum project's SQL Editor, run the full contents of `supabase/schema.sql`. The script:

- Enables the pgvector extension in the `extensions` schema.
- Creates `public.document_chunks` with 384-dimensional embeddings.
- Adds an HNSW cosine-similarity index and a session/source lookup index.
- Creates `match_document_chunks` for similarity retrieval.
- Creates `demo_daily_usage` and `consume_demo_quota` for shared daily demo limits.
- Enables row-level security (RLS) without creating public or anonymous access policies.
- Explicitly revokes `anon`/`authenticated` table access and grants `SELECT, INSERT, UPDATE, DELETE` on `public.document_chunks` and `public.demo_daily_usage` to `service_role`.

### 2. Configure secrets

Create a Gemini API key using Google AI Studio and verify the selected model and quota available to your account. Availability, rate limits and data-use terms can change.

For local cloud-path development, copy `.env_example` to `.env` and replace the placeholders. For Streamlit Community Cloud, add these values under **App → Settings → Secrets**:

```toml
SUPABASE_URL = "https://YOUR-UNISUM-PROJECT.supabase.co"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_UNISUM_SERVICE_ROLE_KEY"
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-3.1-flash-lite"
```

Use the service-role key from the UniSum Supabase project only. It is a server-side secret and must never be committed to Git, exposed in browser code, or pasted into public issues or chat. Do not use MTSL Intel credentials.

### 3. Run the cloud Streamlit app locally

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

The cloud RAG path requires the Supabase schema and the four settings above.

### 4. Deploy with Streamlit Community Cloud

1. Connect the GitHub repository to Streamlit Community Cloud.
2. Select the reviewed deployment branch/commit and set the entrypoint to `app.py`.
3. Add the secrets shown above in the app settings.
4. Redeploy after changing dependencies, secrets or application code.

The free hosting tier may sleep after inactivity and cold starts can take time. Free services do not guarantee continuous 24/7 availability. Supabase and Gemini limits also depend on their current plans and account quotas.

Full steps and operational caveats: [Cloud deployment guide](docs/CLOUD_DEPLOYMENT.md).

## Original local API setup

The legacy FastAPI/ChromaDB path is separate from the Streamlit cloud path.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-local.txt
```

Add `HUGGINGFACEHUB_API_TOKEN` to your local `.env` file, then start the API:

```bash
python main.py
```

- API root: http://localhost:8000/
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

See [MANUAL_TESTING.md](MANUAL_TESTING.md) for the legacy API test examples.

## Demo limits and known limitations

The cloud demo currently applies these application-level limits:

| Area | Current limit / behaviour |
|---|---|
| PDF | 10 MB maximum; 100 pages maximum |
| PDF text | Selectable text only; OCR for scanned PDFs is not implemented |
| Webpage | Public HTTPS HTML only; 5 MB response limit |
| Webpage compatibility | Login-protected and JavaScript-heavy pages may not work |
| YouTube | Captions/transcript must be available |
| Chunking | 450-character chunks, 50-character overlap |
| Source size | Up to 1,000 chunks per source |
| Shared daily quota | 10 source-indexing jobs and 50 questions per UTC day |
| Retrieval | Up to 10 chunks per query, filtered by session ID and source ID |
| Data cleanup | Expired chunks are cleaned opportunistically during indexing/query activity; there is no guaranteed scheduled deletion |
| Session clearing | The sidebar's **Clear session data** action deletes rows for the current session ID |

These are demo guardrails, not a production service-level agreement.

### Security and privacy boundaries

- The Streamlit server uses the Supabase service-role key. Service-role access bypasses RLS, so the application code—not RLS alone—must enforce the session/source filters.
- The session UUID is an application-level demo boundary, not user authentication or a hardened multi-tenant authorization system.
- Do not upload confidential, personal, regulated or sensitive material.
- Uploaded text and prompts are processed by the selected hosting and AI providers. Review their current privacy and data-use terms before using the app with real data.
- Website fetching accepts public HTTPS URLs and checks resolved addresses/redirects, but this should not be treated as a fully hardened general-purpose web crawler or a security guarantee.

## Validation status

The cloud Streamlit demo (`https://unisum.streamlit.app/`) is live and working after applying the explicit `service_role` table grants in `supabase/schema.sql` and fixing the `genai.Client` request lifetime in `rag_core.py`. Note that bot-protected sites (such as LinkedIn, which returns `HTTP 999`) block automated fetches by design.

Suggested smoke checks after any future redeployment or secret change:

- [x] Website: fetch a public HTTPS page, index chunks in Supabase `document_chunks`, and generate a grounded Gemini answer.
- [ ] PDF: upload, index, ask a question with a known answer, and test an out-of-context question.
- [ ] YouTube: retrieve captions from a video with available captions, index, and query them.
- [ ] Confirm retrieval is filtered to the selected source and session.
- [ ] Confirm the daily quota blocks requests after its configured cap.
- [ ] Confirm **Clear session data** deletes the current session's rows.
- [ ] Test app wake-up/cold-start behaviour after inactivity.
- [ ] Confirm secrets are configured only in Streamlit settings and are not present in Git history.

## Tests

Run the YouTube helper unit tests:

```bash
python -m unittest test_youtube_utils -v
```

Run Python syntax compilation:

```bash
python -m compileall -q app.py rag_core.py main.py youtube_utils.py
```

These checks do not replace the cloud end-to-end checklist above.

## Team

Tarun Tripathi · Vatsalya Shukla · Vishnu Kumar  
Project guide: Prof. Harsh Nigam  
Department of AI & ML, Lakshmi Narain College of Technology, Bhopal

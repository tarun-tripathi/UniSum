# UniSum: Multi-Source RAG Application

Ask questions about a **PDF, a website or a YouTube video** and get answers grounded in the supplied content. UniSum is a B.Tech major project built by a team of three at LNCT Bhopal, Session 2025–26.

**Team:** Tarun Tripathi, Vatsalya Shukla, Vishnu Kumar  
**Project guide:** Prof. Harsh Nigam  
**Tarun's documented contribution:** RAG pipeline work covering text chunking, embeddings, vector retrieval and grounded prompting.

## Current architecture

The repository now contains two execution paths:

### Cloud demo (Streamlit + Supabase)

The public Streamlit app runs the RAG workflow inside the Streamlit process. It does not call a separate `localhost:8000` API.

```
PDF / HTTPS webpage / YouTube captions
                 |
          Text extraction
                 |
       Chunking (450 chars, 50 overlap)
                 |
    all-MiniLM-L6-v2 embeddings (384-d)
                 |
       Supabase PostgreSQL + pgvector
                 |
      Top-k relevant chunks retrieved
                 |
     Gemini API generates grounded answer
```

- **Interface and runtime:** Streamlit
- **Vector storage:** Supabase PostgreSQL with pgvector
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2`, executed through FastEmbed/ONNX
- **Generation:** Gemini API (model configurable through `GEMINI_MODEL`)
- **Extraction:** PyMuPDF, BeautifulSoup, youtube-transcript-api
- **Chunking:** LangChain RecursiveCharacterTextSplitter

The cloud path retains the same embedding model and 384-dimensional vectors as the original project pipeline. Retrieval uses cosine similarity in pgvector.

### Original local API (FastAPI + ChromaDB)

`main.py` remains the original local FastAPI implementation and uses ChromaDB in the `chroma_db/` folder. It is retained for local development and comparison while the cloud deployment is being validated. The cloud Streamlit app in `app.py` does not use this local ChromaDB store.

## Cloud setup

### 1. Create a separate Supabase project

Create a new project named **UniSum** in your Supabase account. Do not use the MTSL Intel project or its database.

Open the SQL Editor in the new UniSum project and run the complete script:

`supabase/schema.sql`

It enables pgvector, creates the `document_chunks` table, adds the vector index and defines the similarity-search function. The table has row-level security enabled and no public/anonymous access policies.

### 2. Configure secrets

Create a Gemini API key in Google AI Studio and check the model and quota available to your account. Free-tier eligibility and quotas are account/project-specific and can change.

For local development, copy `.env_example` to `.env` and fill in the values. For Streamlit Community Cloud, add the same values under **App → Settings → Secrets**:

```toml
SUPABASE_URL = "https://YOUR-UNISUM-PROJECT.supabase.co"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_UNISUM_SERVICE_ROLE_KEY"
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-3.1-flash-lite"
```

Use the **service-role key from the new UniSum project only**. It is a server-side secret: never put it in browser code, commit it to Git, or share it in chat. Do not add MTSL Intel credentials here.

### 3. Run the Streamlit app

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

### 4. Deploy to Streamlit Community Cloud

- Create a new Streamlit Community Cloud app from this repository.
- Select branch `main` after the deployment PR is reviewed and merged.
- Set the app entrypoint to `app.py`.
- Add the four secrets shown above in the app settings.
- The free hosting tier can sleep after inactivity and cold starts may take time. Free-tier hosting is not guaranteed 24/7 uptime.

## Demo limits and safety

- PDF: maximum 10 MB and 100 pages; selectable text is required (OCR is not included).
- Web: public HTTPS HTML pages only; 5 MB response limit. Login-protected and JavaScript-heavy pages may not work.
- YouTube: captions must be available in English or Hindi.
- Each source is limited to 1,000 chunks. The public demo has a shared cap of 10 source-indexing jobs and 50 questions per UTC day to protect the free-tier quota.
- Retrieval is scoped by a random Streamlit session ID and source ID.
- Old chunks are cleaned opportunistically when the app is used; this is **not** a guaranteed 24-hour deletion schedule. Use **Clear my demo data** in the sidebar to delete the current session's rows.
- This is a public demonstration, not a production multi-tenant service. Do not upload confidential, personal, regulated or sensitive documents.
- Gemini API free-tier availability and quotas are not guaranteed. The app does not automatically switch to paid usage.

## Local FastAPI API

The original local API can still be run separately. Install its legacy dependencies first:

```bash
pip install -r requirements-local.txt
python main.py                    # API at http://localhost:8000
```

Open `http://localhost:8000/docs` for the local Swagger UI. The legacy API uses the Hugging Face token in `.env_example` and persists vectors in local ChromaDB. Its API test instructions are in [MANUAL_TESTING.md](MANUAL_TESTING.md).

## Project structure

```
app.py                  Cloud-ready Streamlit interface
rag_core.py             Cloud RAG logic, embeddings, pgvector retrieval
supabase/schema.sql     Database schema for the separate UniSum project
main.py                 Original local FastAPI + ChromaDB API
youtube_utils.py        YouTube ID parsing and transcript compatibility
requirements.txt          Cloud app dependencies
requirements-local.txt    Legacy FastAPI/ChromaDB dependencies
.env_example
MANUAL_TESTING.md       Legacy local API testing guide
test_youtube_utils.py   YouTube helper unit tests
```

## Tests

The YouTube helpers have unit tests that run without API tokens:

```bash
python -m unittest test_youtube_utils -v
```

## Team

Tarun Tripathi, Vatsalya Shukla, Vishnu Kumar  
Guide: Prof. Harsh Nigam, Department of AI & ML, Lakshmi Narain College of Technology, Bhopal

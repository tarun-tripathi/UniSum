# UniSum Architecture

This document describes the two implementations currently kept in the repository. The cloud app and original local API are separate runtime paths.

## 1. Cloud Streamlit path

```mermaid
flowchart TD
    A[PDF upload] --> E[Text extraction]
    B[Public HTTPS webpage] --> E
    C[YouTube URL] --> E
    E --> F[Text normalization and chunking]
    F --> G[FastEmbed: all-MiniLM-L6-v2]
    G --> H[384-dimensional vectors]
    H --> I[(Supabase PostgreSQL + pgvector)]
    Q[User question] --> R[Query embedding]
    R --> S[match_document_chunks RPC]
    I --> S
    S --> T[Relevant source chunks]
    T --> U[Grounded prompt]
    U --> V[Gemini API]
    V --> W[Answer in Streamlit]
```

### Runtime responsibilities

| Component | Responsibility |
|---|---|
| `app.py` | Streamlit UI, source selection, session state, user actions |
| `rag_core.py` | Extraction, chunking, embeddings, database writes, retrieval and Gemini generation |
| Supabase PostgreSQL | Stores source chunks, metadata and vectors |
| pgvector | Vector type, cosine-distance operator and HNSW index |
| Gemini API | Generates an answer from retrieved excerpts |

### Processing details

1. A PDF is read with PyMuPDF; a webpage is fetched as public HTTPS HTML and parsed with BeautifulSoup; YouTube captions are fetched using `youtube-transcript-api`.
2. Text is split with LangChain RecursiveCharacterTextSplitter using a 450-character chunk size and 50-character overlap.
3. FastEmbed runs `sentence-transformers/all-MiniLM-L6-v2` and produces 384-dimensional vectors.
4. Chunks, source metadata, session ID, source ID and vectors are inserted into `public.document_chunks`.
5. A question is embedded with the same model. The `match_document_chunks` RPC applies both the session and source filters and orders by pgvector cosine distance.
6. The retrieved excerpts are passed to the configured Gemini model. The prompt instructs it to answer only from the excerpts and return `no` when the excerpts do not contain the answer.

### Database objects

Defined by `supabase/schema.sql`:

- `public.document_chunks`: text chunks, source/session identifiers, metadata and `extensions.vector(384)`.
- `document_chunks_embedding_hnsw_idx`: HNSW index using cosine distance.
- `document_chunks_session_source_idx`: B-tree index for session/source filtering.
- `public.match_document_chunks`: similarity-search RPC, capped at 10 matches.
- `public.demo_daily_usage`: shared UTC-day indexing and question counters.
- `public.consume_demo_quota`: atomic quota-consumption RPC.

RLS is enabled on both tables, and the schema intentionally creates no public/anonymous policies. The Streamlit backend connects using the Supabase service-role key. That key bypasses RLS; therefore the RPC filters and server-side session/source checks are important, but this design is still a public-demo isolation model—not production user authentication or a fully hardened multi-tenant design.

## 2. Original local FastAPI path

```mermaid
flowchart TD
    A[PDF / website / YouTube] --> B[FastAPI in main.py]
    B --> C[LangChain text splitting]
    C --> D[Hugging Face sentence-transformer embeddings]
    D --> E[(Local ChromaDB directory)]
    Q[Question] --> R[Chroma similarity retrieval]
    E --> R
    R --> S[Retrieved context]
    S --> T[DeepSeek-R1 via Hugging Face]
    T --> U[API response]
```

The local API is retained in `main.py` and uses the `chroma_db/` persistence directory. It is installed separately with `requirements-local.txt`. It is not called by the cloud Streamlit app.

## 3. Why the cloud vector store differs

ChromaDB and pgvector are both valid vector-storage options, but the deployment requirements differ:

- The original local app writes ChromaDB data to a folder on the machine running FastAPI.
- A public hosted app needs a remote persistent store that remains available independently of the developer's laptop.
- UniSum's cloud path uses Supabase PostgreSQL with pgvector so the app can store ordinary relational metadata and embeddings in the same managed database.

This is not because open-source ChromaDB was discontinued. Chroma's official notice distinguishes its hosted Chroma Cloud service—which stopped writes on 7 December 2026 and reads on 22 December 2026—from the open-source ChromaDB project, which remains available under Apache 2.0:
- [Official Chroma Cloud wind-down notice](https://www.trychroma.com/cloud-wind-down/)
- [Official ChromaDB project page](https://www.trychroma.com/products/chromadb)

UniSum's original local code uses open-source ChromaDB, not Chroma Cloud.

## 4. Session lifecycle and limitations

- A random UUID is generated in Streamlit session state and attached to indexed rows.
- Retrieval requires both that session ID and the selected source ID.
- The **Clear session data** action deletes rows associated with the current session ID and then starts a new session ID.
- Rows older than 24 hours are deleted opportunistically when indexing or querying runs. This is not a scheduled cleanup job and does not guarantee deletion exactly 24 hours after upload.
- A browser refresh or new Streamlit session may not retain the previous in-memory source list/session state.
- The shared demo quota is global to the Supabase project, not per authenticated user.
- Streamlit, Supabase and Gemini free-tier behaviour, quotas and availability can change. The demo may sleep or cold-start and does not promise continuous uptime.

## 5. Security considerations

- Keep `SUPABASE_SERVICE_ROLE_KEY` and `GEMINI_API_KEY` in server-side Streamlit secrets or local environment variables only.
- Never expose the service-role key in browser JavaScript, screenshots, source control or public logs.
- Do not use this public demo for confidential or sensitive documents.
- URL validation is intended to reduce access to private network addresses, but the fetcher is not a hardened crawler and should not be represented as a complete SSRF security boundary.
- Before production use, add authenticated users, per-user authorization, stronger tenant isolation, rate limiting, monitored scheduled retention, robust SSRF controls and operational backups.

## 6. Source of truth

- Cloud implementation: `app.py`, `rag_core.py`, `supabase/schema.sql`
- Local implementation: `main.py`, `youtube_utils.py`
- Cloud dependency set: `requirements.txt`
- Local dependency set: `requirements-local.txt`

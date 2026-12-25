# Original Local FastAPI API — Manual Testing Guide

> **Scope:** This guide tests the legacy local FastAPI + ChromaDB implementation in `main.py` only. It does not test the cloud Streamlit application in `app.py`, which uses Supabase PostgreSQL + pgvector. For cloud deployment and end-to-end checks, see [docs/CLOUD_DEPLOYMENT.md](docs/CLOUD_DEPLOYMENT.md).

## Setup

Install the local API dependencies and configure `HUGGINGFACEHUB_API_TOKEN` in your local `.env` file:

```bash
pip install -r requirements-local.txt
python main.py
```

Server: **http://localhost:8000**

## Browser checks

### Welcome endpoint

Open http://localhost:8000/  
Expected response:

```json
{"message":"WELCOME TO MULTI-SOURCE RAG APPLICATION"}
```

### Swagger UI

Open http://localhost:8000/docs to inspect and manually call the local API endpoints.

### ReDoc

Open http://localhost:8000/redoc for the alternative API reference.

## Terminal checks

### Load a website

```bash
curl -X POST http://localhost:8000/web-rag \
  -H "Content-Type: application/json" \
  -d '{"web_url":"https://example.com"}'
```

Save the returned collection name.

### Query the website

```bash
curl -X POST http://localhost:8000/web-query \
  -H "Content-Type: application/json" \
  -d '{"collection_name":"YOUR_COLLECTION_NAME","question":"What is this website about?"}'
```

### Upload a PDF

```bash
curl -X POST -F "file=@/path/to/file.pdf" http://localhost:8000/upload-pdf
```

Save the returned collection name.

### Query the PDF

```bash
curl -X POST http://localhost:8000/pdf-rag \
  -H "Content-Type: application/json" \
  -d '{"collection_name":"YOUR_COLLECTION_NAME","question":"What is the main topic?"}'
```

### Index YouTube captions

```bash
curl -X POST http://localhost:8000/youtube-rag \
  -H "Content-Type: application/json" \
  -d '{"youtube_url":"https://www.youtube.com/watch?v=VIDEO_ID"}'
```

The endpoint returns a ChromaDB collection name. The original API's YouTube indexing endpoint does not currently provide a dedicated YouTube query route; its existing query endpoint is `/web-query`.

## Postman or Insomnia

1. Create a new HTTP request.
2. Choose GET or POST as required by the endpoint.
3. Use `http://localhost:8000/<endpoint>`.
4. For JSON requests, select Body → JSON and provide the request fields shown above.
5. For PDF upload, use multipart form-data with the field name `file`.

## Local test workflow

```text
Start main.py
   |
   +--> GET /                 Check API availability
   |
   +--> POST /web-rag         Index webpage in local ChromaDB
   |       |
   |       +--> POST /web-query
   |
   +--> POST /upload-pdf      Index PDF in local ChromaDB
   |       |
   |       +--> POST /pdf-rag
   |
   +--> POST /youtube-rag     Index available YouTube captions
```

## Troubleshooting

| Issue | Check |
|---|---|
| Connection refused | Confirm the API is running with `python main.py`. |
| Hugging Face authentication error | Confirm `HUGGINGFACEHUB_API_TOKEN` is set in local `.env`. |
| Missing dependency | Install `requirements-local.txt`. |
| No PDF text | The original local implementation extracts selectable PDF text; scanned PDFs may need OCR. |
| YouTube transcript unavailable | The video may not have captions available through the transcript service. |
| Slow first request | The embedding or language model may need to load. |

The local ChromaDB persistence directory is `chroma_db/` and is excluded from Git by `.gitignore`.

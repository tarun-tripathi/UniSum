# UniSum: Multi-Source RAG Application

Ask questions about a **PDF, a website or a YouTube video** and get answers grounded only in that content. UniSum is a FastAPI backend with a Streamlit interface, built on Retrieval-Augmented Generation (RAG).

Major project for B.Tech (AI & ML), LNCT Bhopal, Session 2025-26.

**Group project (team of 3):** Tarun Tripathi, Vatsalya Shukla, Vishnu Kumar.

**Tarun's part:** the RAG pipeline: text chunking, embeddings, ChromaDB retrieval and grounded prompting with DeepSeek-R1.

## How it works

```
PDF / Website URL / YouTube link
        |
Content extraction      PyMuPDF  |  WebBaseLoader  |  youtube-transcript-api
        |
Chunking                RecursiveCharacterTextSplitter (450 characters, 50 overlap)
        |
Embeddings              sentence-transformers/all-MiniLM-L6-v2
        |
Vector store            ChromaDB (one collection per source)
        |
Question  ->  top-k chunks retrieved (5 for PDF, 10 for web and video)
        |
DeepSeek-R1 (Hugging Face endpoint) answers using only those chunks
```

The prompt tells the model to answer only from the retrieved context and to reply `no` when the answer is not there, which keeps answers grounded.

## Tech stack

| Layer | Technology |
|:--|:--|
| Backend | FastAPI, Uvicorn |
| Interface | Streamlit |
| LLM | DeepSeek-R1 via Hugging Face Inference |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers) |
| Vector database | ChromaDB |
| Orchestration | LangChain |
| Sources | PyMuPDF, BeautifulSoup (WebBaseLoader), youtube-transcript-api |

## Setup

```bash
git clone https://github.com/tarun-tripathi/UniSum.git
cd UniSum

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env_example .env              # then add your token
```

Put your free [Hugging Face token](https://huggingface.co/settings/tokens) in `.env`:

```
HUGGINGFACEHUB_API_TOKEN=your_token_here
```

## Run

Start the API (terminal 1) and the interface (terminal 2):

```bash
python main.py                    # API at http://localhost:8000  (docs at /docs)
streamlit run app.py              # interface at http://localhost:8501
```

## API

| Method | Endpoint | Body | Returns |
|:--|:--|:--|:--|
| `GET` | `/` | | Health message |
| `POST` | `/upload-pdf` | form file `file` | `collection_name` |
| `POST` | `/pdf-rag` | `collection_name`, `question` | answer |
| `POST` | `/web-rag` | `web_url` | `collection_name` |
| `POST` | `/youtube-rag` | `youtube_url` | `collection_name` |
| `POST` | `/web-query` | `collection_name`, `question` | answer (used for websites and videos) |

Example:

```bash
curl -X POST http://localhost:8000/youtube-rag \
  -H "Content-Type: application/json" \
  -d '{"youtube_url": "https://www.youtube.com/watch?v=VIDEO_ID"}'

curl -X POST http://localhost:8000/web-query \
  -H "Content-Type: application/json" \
  -d '{"collection_name": "<id from above>", "question": "What is this video about?"}'
```

YouTube videos need captions (subtitles) available. English and Hindi captions are tried.

## Tests

The YouTube helpers have unit tests that run without a token or network:

```bash
python -m unittest test_youtube_utils -v
```

For the API, see [MANUAL_TESTING.md](MANUAL_TESTING.md) and the `test_api.sh` / `test_pdf.sh` scripts.

## Project structure

```
main.py                 FastAPI app and all endpoints
youtube_utils.py        video-id parsing and transcript fetching
app.py                  Streamlit interface
requirements.txt
.env_example            template for environment variables
MANUAL_TESTING.md       manual API testing guide
test_api.sh, test_pdf.sh        curl-based test scripts
test_youtube_utils.py   unit tests
chroma_db/, uploads/    created at runtime (git-ignored)
```

## Notes and limitations

- CORS is open (`*`) for development; restrict it before any real deployment.
- Collections are stored locally in `chroma_db/`; keep that folder while the server runs.
- Never commit your `.env` file.

## Team

Tarun Tripathi, Vishnu Kumar, Vatsalya Shukla
Guide: Prof. Harsh Nigam, Department of AI & ML, Lakshmi Narain College of Technology, Bhopal

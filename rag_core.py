"""Cloud-ready RAG services for UniSum.

The Streamlit deployment uses Supabase pgvector and the same 384-dimension
all-MiniLM-L6-v2 embedding model used by the original ChromaDB pipeline.
"""
from __future__ import annotations

import ipaddress
import os
import socket
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse

import fitz
import requests
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from fastembed import TextEmbedding
from google import genai
from langchain_text_splitters import RecursiveCharacterTextSplitter
from supabase import Client, create_client

from youtube_utils import extract_video_id, fetch_transcript_text

load_dotenv()

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384
CHUNK_SIZE = 450
CHUNK_OVERLAP = 50
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 100
MAX_SOURCE_CHARS = 500_000
MAX_WEB_BYTES = 5 * 1024 * 1024
MAX_CHUNKS = 1_000
MAX_CONTEXT_CHARS = 12_000
MAX_INDEXES_PER_DAY = 10
MAX_QUESTIONS_PER_DAY = 50
DEFAULT_LLM_MODEL = "gemini-3.1-flash-lite"


def _secret(name: str) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        value = st.secrets.get(name)
        return str(value) if value else None
    except Exception:
        return None


def get_supabase() -> Client:
    url = _secret("SUPABASE_URL")
    key = _secret("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise RuntimeError(
            "Supabase is not configured. Add SUPABASE_URL and "
            "SUPABASE_SERVICE_ROLE_KEY to Streamlit secrets."
        )
    return create_client(url, key)


def get_llm_client():
    key = _secret("GEMINI_API_KEY")
    if not key:
        raise RuntimeError(
            "Gemini is not configured. Add GEMINI_API_KEY to Streamlit secrets."
        )
    return genai.Client(api_key=key)


_embedding_model: TextEmbedding | None = None


def embed_texts(texts: list[str]) -> list[list[float]]:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = TextEmbedding(model_name=EMBEDDING_MODEL)
    return [vector.tolist() for vector in _embedding_model.embed(texts)]


def split_text(text: str) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = [chunk.strip() for chunk in splitter.split_text(text) if chunk.strip()]
    if not chunks:
        raise ValueError("No readable text was found in this source.")
    if len(chunks) > MAX_CHUNKS:
        raise ValueError(
            f"This source creates {len(chunks)} chunks. The demo limit is {MAX_CHUNKS}; "
            "please use a smaller document or a shorter page."
        )
    return chunks


def _validate_public_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Enter a valid public HTTPS URL.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing usernames or passwords are not accepted.")
    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ValueError("Local and private network URLs are not allowed.")
    try:
        addresses = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            addresses = [
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            ]
        except socket.gaierror as exc:
            raise ValueError("The website host could not be resolved.") from exc
    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("Only publicly routable website addresses are allowed.")
    return url


def extract_website_text(url: str) -> str:
    current = url.strip()
    body = b""
    headers = {"User-Agent": "UniSumResearchDemo/1.0"}
    for _ in range(4):
        current = _validate_public_url(current)
        response = requests.get(
            current, headers=headers, timeout=(5, 15), stream=True,
            allow_redirects=False,
        )
        if response.is_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location:
                raise ValueError("The website returned an invalid redirect.")
            current = urljoin(current, location)
            continue
        if response.status_code != 200:
            response.close()
            raise ValueError(f"Website returned HTTP {response.status_code}.")
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type:
            response.close()
            raise ValueError("The URL must return an HTML page.")
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > MAX_WEB_BYTES:
            response.close()
            raise ValueError("The webpage is larger than the 5 MB demo limit.")
        try:
            for part in response.iter_content(64 * 1024):
                if part:
                    body += part
                    if len(body) > MAX_WEB_BYTES:
                        raise ValueError("The webpage is larger than the 5 MB demo limit.")
        finally:
            response.close()
        break
    else:
        raise ValueError("The website redirected too many times.")
    soup = BeautifulSoup(body, "html.parser")
    for element in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        element.decompose()
    text = soup.get_text(separator=" ", strip=True)
    if not text:
        raise ValueError("No readable page text was found.")
    return text[:MAX_SOURCE_CHARS]


def extract_pdf_text(file_bytes: bytes) -> str:
    if not file_bytes or len(file_bytes) > MAX_PDF_BYTES:
        raise ValueError("PDF must be non-empty and no larger than 10 MB.")
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            if pdf.page_count > MAX_PDF_PAGES:
                raise ValueError(f"PDF is limited to {MAX_PDF_PAGES} pages in this demo.")
            text = "\n".join(page.get_text() for page in pdf)
    except fitz.FileDataError as exc:
        raise ValueError("The uploaded file is not a readable PDF.") from exc
    if not text.strip():
        raise ValueError("No selectable text was found. Scanned PDFs need OCR, which this demo does not currently provide.")
    return text[:MAX_SOURCE_CHARS]


def extract_youtube_text(url: str) -> tuple[str, str]:
    video_id = extract_video_id(url)
    transcript = fetch_transcript_text(video_id)
    if len(transcript) > MAX_SOURCE_CHARS:
        transcript = transcript[:MAX_SOURCE_CHARS]
    return transcript, f"https://www.youtube.com/watch?v={video_id}"


def _vector_literal(vector: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in vector) + "]"


def cleanup_expired_rows(client: Client) -> None:
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    client.table("document_chunks").delete().lt("created_at", cutoff).execute()


def consume_daily_quota(client: Client, quota_kind: str, daily_limit: int) -> None:
    result = client.rpc("consume_demo_quota", {
        "quota_kind": quota_kind,
        "daily_limit": daily_limit,
    }).execute()
    if result.data is not True:
        raise RuntimeError(
            "The shared free-demo daily limit has been reached. Please try again tomorrow."
        )


def index_source(
    text: str,
    source_type: str,
    source_label: str,
    session_id: str,
) -> tuple[str, int]:
    chunks = split_text(text)
    client = get_supabase()
    consume_daily_quota(client, "index", MAX_INDEXES_PER_DAY)
    vectors = embed_texts(chunks)
    source_id = str(uuid.uuid4())
    rows = []
    for chunk, vector in zip(chunks, vectors):
        rows.append({
            "session_id": session_id,
            "source_id": source_id,
            "source_type": source_type,
            "source_label": source_label[:300],
            "content": chunk,
            "metadata": {"source": source_label[:300]},
            "embedding": _vector_literal(vector),
        })
    for start in range(0, len(rows), 100):
        client.table("document_chunks").insert(rows[start:start + 100]).execute()
    # Opportunistic cleanup runs whenever the app indexes or queries content.
    cleanup_expired_rows(client)
    return source_id, len(chunks)


def answer_question(question: str, source_id: str, session_id: str, top_k: int = 5) -> str:
    question = question.strip()
    if not question:
        raise ValueError("Enter a question first.")
    client = get_supabase()
    consume_daily_quota(client, "question", MAX_QUESTIONS_PER_DAY)
    query_vector = embed_texts([question])[0]
    cleanup_expired_rows(client)
    result = client.rpc("match_document_chunks", {
        "query_embedding": _vector_literal(query_vector),
        "match_count": max(1, min(int(top_k), 10)),
        "filter_session_id": session_id,
        "filter_source_id": source_id,
    }).execute()
    matches = result.data or []
    if not matches:
        return "no"
    context = "\n\n".join(item["content"] for item in matches)[:MAX_CONTEXT_CHARS]
    prompt = f"""You answer questions using only the supplied source excerpts.
Rules:
- Give a concise, accurate answer in at most 80 words.
- If the excerpts do not contain the answer, reply exactly: no
- Do not guess or use outside knowledge.

SOURCE EXCERPTS:
{context}

QUESTION:
{question}

ANSWER:"""
    llm_client = get_llm_client()
    try:
        response = llm_client.models.generate_content(
            model=_secret("GEMINI_MODEL") or DEFAULT_LLM_MODEL,
            contents=prompt,
        )
    finally:
        close = getattr(llm_client, "close", None)
        if callable(close):
            close()
    answer = (response.text or "").strip()
    return answer or "no"

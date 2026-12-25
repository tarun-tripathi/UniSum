import uuid

import streamlit as st

from rag_core import (
    answer_question,
    extract_pdf_text,
    extract_website_text,
    extract_youtube_text,
    get_supabase,
    get_llm_client,
    index_source,
)

st.set_page_config(
    page_title="UniSum AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stApp { background:#101218; color:#e7e9ef; }
[data-testid="stSidebar"] { background:#0b0d12; border-right:1px solid #252936; }
.main-title { text-align:center; padding:1.8rem 0 1rem; }
.main-title h1 { color:#fff; font-size:2.8rem; margin:0; letter-spacing:-1px; }
.main-title span { background:linear-gradient(120deg,#8b7cff,#36d4cc); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.main-title p { color:#9298a8; margin-top:.55rem; }
.panel { background:#191d27; border:1px solid #2a3040; border-radius:12px; padding:1rem 1.2rem; }
.small-muted { color:#9298a8; font-size:.85rem; }
.stButton > button { border:0; border-radius:8px; font-weight:600; }
div[data-testid="stAlert"] { border-radius:8px; }
#MainMenu, footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

if "unisum_session_id" not in st.session_state:
    st.session_state["unisum_session_id"] = str(uuid.uuid4())
if "unisum_sources" not in st.session_state:
    st.session_state["unisum_sources"] = {}

session_id = st.session_state["unisum_session_id"]
sources = st.session_state["unisum_sources"]


def process_source(source_type, source_label, text):
    with st.spinner("Preparing chunks, generating embeddings and saving them..."):
        source_id, count = index_source(text, source_type, source_label, session_id)
    sources[source_type] = {"id": source_id, "label": source_label, "chunks": count}
    st.session_state["unisum_sources"] = sources
    st.success(f"Indexed successfully — {count} chunks saved.")


def question_panel(source_type, top_k):
    source = sources.get(source_type)
    if not source:
        st.info("Process a source first, then ask a question here.")
        return
    st.caption(f"Current source: {source['label']} · {source['chunks']} chunks")
    question = st.text_input(
        "Your question",
        key=f"{source_type}_question",
        placeholder="Ask something that can be answered from this source...",
    )
    if st.button("Get grounded answer", key=f"{source_type}_ask", type="primary"):
        if not question.strip():
            st.warning("Enter a question first.")
            return
        try:
            with st.spinner("Retrieving relevant passages and generating an answer..."):
                answer = answer_question(question, source["id"], session_id, top_k=top_k)
            if answer.strip().lower() == "no":
                st.warning("The source does not contain enough information to answer that question.")
            else:
                st.markdown("**Answer**")
                st.markdown(answer)
        except Exception as exc:
            st.error(f"Could not generate an answer: {exc}")


with st.sidebar:
    st.markdown("### UniSum AI")
    st.caption("Multi-source retrieval-augmented question answering")
    try:
        get_supabase()
        get_llm_client()
        st.success("Cloud secrets are configured")
    except Exception:
        st.warning("Supabase or Gemini secrets need setup")
    st.markdown("---")
    st.markdown("**How it works**")
    st.markdown("1. Add a PDF, public webpage or YouTube video.\n2. UniSum extracts and chunks its content.\n3. Embeddings are stored in PostgreSQL.\n4. Ask questions and receive context-grounded answers.")
    st.markdown("---")
    st.markdown("[GitHub repository](https://github.com/tarun-tripathi/UniSum)")
    st.caption("Shared daily cap: 10 source indexes · 50 questions (UTC)")
    st.caption("Team project · LNCT Bhopal · 2025–26")
    st.markdown("---")
    if st.button("Clear my demo data", use_container_width=True):
        try:
            get_supabase().table("document_chunks").delete().eq("session_id", session_id).execute()
            st.session_state["unisum_sources"] = {}
            st.session_state["unisum_session_id"] = str(uuid.uuid4())
            st.success("Your current session's indexed data was cleared.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not clear session data: {exc}")

st.markdown("""
<div class="main-title">
  <h1><span>UniSum</span> AI</h1>
  <p>One place to ask questions across PDFs, websites and YouTube transcripts.</p>
</div>
""", unsafe_allow_html=True)

st.info(
    "Public demo notice: use non-confidential material only. Uploaded text and questions "
    "are processed by third-party hosting and AI services. Old chunks are cleaned opportunistically when the app is used; this is not a guaranteed deletion schedule. "
    "Use the sidebar control to clear your current session."
)

pdf_tab, web_tab, youtube_tab = st.tabs(["📄 PDF", "🌐 Website", "▶ YouTube"])

with pdf_tab:
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown("#### 1 · Add a PDF")
        uploaded = st.file_uploader("Choose a PDF (maximum 10 MB, 100 pages)", type=["pdf"], key="pdf_upload")
        if uploaded and st.button("Process PDF", key="pdf_process", type="primary"):
            try:
                pdf_text = extract_pdf_text(uploaded.getvalue())
                process_source("pdf", uploaded.name, pdf_text)
            except Exception as exc:
                st.error(f"PDF processing failed: {exc}")
    with right:
        st.markdown("#### 2 · Ask about the PDF")
        question_panel("pdf", 5)

with web_tab:
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown("#### 1 · Add a public webpage")
        web_url = st.text_input("HTTPS webpage URL", placeholder="https://example.com", key="website_url")
        if st.button("Load website", key="website_process", type="primary"):
            if not web_url.strip():
                st.warning("Enter a URL first.")
            else:
                try:
                    with st.spinner("Fetching and extracting webpage text..."):
                        website_text = extract_website_text(web_url.strip())
                    process_source("website", web_url.strip(), website_text)
                except Exception as exc:
                    st.error(f"Website processing failed: {exc}")
        st.caption("Only public HTTPS pages are accepted. Pages requiring sign-in and JavaScript-heavy pages may not work.")
    with right:
        st.markdown("#### 2 · Ask about the website")
        question_panel("website", 10)

with youtube_tab:
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown("#### 1 · Add a YouTube video")
        youtube_url = st.text_input("YouTube video URL", placeholder="https://www.youtube.com/watch?v=...", key="youtube_url")
        if st.button("Load transcript", key="youtube_process", type="primary"):
            if not youtube_url.strip():
                st.warning("Enter a YouTube URL first.")
            else:
                try:
                    with st.spinner("Retrieving available captions..."):
                        transcript, canonical_url = extract_youtube_text(youtube_url.strip())
                    process_source("youtube", canonical_url, transcript)
                except Exception as exc:
                    st.error(f"YouTube processing failed: {exc}")
        st.caption("The video must have captions available in English or Hindi.")
    with right:
        st.markdown("#### 2 · Ask about the video")
        question_panel("youtube", 10)

st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#747b8d;font-size:.8rem'>"
    "UniSum AI · Multi-Source RAG · LNCT Bhopal · "
    "Tarun Tripathi, Vatsalya Shukla and Vishnu Kumar · Guide: Prof. Harsh Nigam"
    "</div>",
    unsafe_allow_html=True,
)

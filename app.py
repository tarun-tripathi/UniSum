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
:root {
  --page: #0d1017;
  --surface: #141a24;
  --surface-2: #192231;
  --line: rgba(157, 174, 202, .15);
  --muted: #929db0;
  --text: #edf2fa;
  --accent: #8b9cff;
  --accent-2: #5bd4ca;
}
.stApp { background:var(--page); color:var(--text); }
[data-testid="stHeader"] { background:rgba(13,16,23,.86); }
[data-testid="stSidebar"] {
  background:#0a0d13;
  border-right:1px solid var(--line);
}
[data-testid="stSidebar"] > div { padding-top:1.5rem; }
.block-container { max-width:1120px; padding-top:2.2rem; padding-bottom:3rem; }
.brand-mark {
  display:flex; align-items:center; gap:.65rem; margin-bottom:.4rem;
  color:#f4f6fb; font-weight:750; font-size:1.12rem; letter-spacing:-.03em;
}
.brand-icon {
  display:grid; place-items:center; width:34px; height:34px; border-radius:11px;
  color:#101722; font-size:1.1rem; background:linear-gradient(135deg,#a6b2ff,#6ce0d2);
}
.sidebar-copy { color:var(--muted); font-size:.84rem; line-height:1.55; margin-bottom:1.25rem; }
.hero { padding:.25rem 0 1.25rem; }
.eyebrow {
  color:#9eacff; font-size:.72rem; font-weight:750; letter-spacing:.15em;
  text-transform:uppercase; margin-bottom:.65rem;
}
.hero h1 {
  font-size:clamp(2.15rem,5vw,3.35rem); line-height:1.05;
  letter-spacing:-.065em; font-weight:780; margin:0;
  color:#f4f6fc;
}
.hero h1 span {
  background:linear-gradient(100deg,#a9b5ff 5%,#67ddd2 95%);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.hero p { color:#a0aabd; font-size:1.02rem; margin:.8rem 0 0; max-width:650px; }
.section-heading { font-size:1.04rem; font-weight:700; letter-spacing:-.02em; margin:.1rem 0 .25rem; }
.section-subtitle { color:var(--muted); font-size:.86rem; margin-bottom:1rem; }
div[data-testid="stVerticalBlockBorderWrapper"] {
  background:linear-gradient(145deg,rgba(25,34,49,.88),rgba(18,24,35,.92));
  border:1px solid var(--line); border-radius:16px;
}
.stTabs [data-baseweb="tab-list"] {
  gap:.45rem; border-bottom:1px solid var(--line); padding-bottom:.5rem;
}
.stTabs [data-baseweb="tab"] {
  height:42px; padding:0 1rem; border:1px solid transparent;
  border-radius:10px; color:#aeb8c9; background:transparent;
}
.stTabs [aria-selected="true"] {
  color:#f3f5ff !important; background:#202a3c !important;
  border:1px solid rgba(151,166,255,.25) !important;
}
.stButton > button {
  border-radius:10px; min-height:2.65rem; font-weight:650;
  border:1px solid rgba(155,171,205,.2); transition:all .15s ease;
}
.stButton > button[kind="primary"] {
  background:linear-gradient(110deg,#8998ff,#57cfc5);
  color:#101722; border:0;
}
.stButton > button:hover { border-color:rgba(151,166,255,.65); }
.stTextInput input, .stTextArea textarea {
  background:#0f1520; border:1px solid var(--line); border-radius:10px;
}
[data-testid="stFileUploader"] {
  background:rgba(9,13,20,.35); border:1px dashed rgba(155,171,205,.28);
  border-radius:12px; padding:.5rem;
}
div[data-testid="stAlert"] { border-radius:12px; }
.answer-label {
  color:#9eacff; text-transform:uppercase; letter-spacing:.12em;
  font-size:.7rem; font-weight:750; margin-bottom:.6rem;
}
.footer {
  color:#758196; font-size:.78rem; text-align:center;
  border-top:1px solid var(--line); padding-top:1.25rem; margin-top:2rem;
}
#MainMenu, footer { visibility:hidden; }
@media (max-width: 700px) {
  .block-container { padding:1.25rem 1rem 2rem; }
  .hero { padding-top:.2rem; }
}
</style>
""", unsafe_allow_html=True)

if "unisum_session_id" not in st.session_state:
    st.session_state["unisum_session_id"] = str(uuid.uuid4())
if "unisum_sources" not in st.session_state:
    st.session_state["unisum_sources"] = {}

session_id = st.session_state["unisum_session_id"]
sources = st.session_state["unisum_sources"]


def process_source(source_type, source_label, text):
    with st.spinner("Preparing your source and building its searchable index..."):
        source_id, count = index_source(text, source_type, source_label, session_id)
    sources[source_type] = {"id": source_id, "label": source_label, "chunks": count}
    st.session_state["unisum_sources"] = sources
    st.success(f"Source ready · {count} searchable chunks")


def question_panel(source_type, top_k):
    source = sources.get(source_type)
    if not source:
        st.caption("Your indexed source and its questions will appear here.")
        return

    st.caption(f"Using: **{source['label']}** · {source['chunks']} chunks")
    question = st.text_input(
        "Ask a question",
        key=f"{source_type}_question",
        placeholder="Ask a question about the content you added...",
        label_visibility="collapsed",
    )
    if st.button("Generate answer  →", key=f"{source_type}_ask", type="primary"):
        if not question.strip():
            st.warning("Enter a question first.")
            return
        try:
            with st.spinner("Searching your source and writing an answer..."):
                answer = answer_question(question, source["id"], session_id, top_k=top_k)
            if answer.strip().lower() == "no":
                st.warning("This source doesn't contain enough information to answer that question.")
            else:
                st.markdown('<div class="answer-label">Grounded answer</div>', unsafe_allow_html=True)
                st.markdown(answer)
        except Exception as exc:
            st.error(f"Could not generate an answer: {exc}")


with st.sidebar:
    st.markdown(
        '<div class="brand-mark"><span class="brand-icon">U</span> UniSum AI</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="sidebar-copy">One workspace for asking questions across documents, websites and videos.</div>', unsafe_allow_html=True)
    try:
        get_supabase()
        get_llm_client()
        st.success("Cloud services configured")
    except Exception:
        st.warning("Cloud setup needs attention")
    st.markdown("---")
    st.markdown("**Your workspace**")
    active_count = len(sources)
    st.caption(f"{active_count} source{'s' if active_count != 1 else ''} indexed in this session")
    if st.button("Clear session data", use_container_width=True):
        try:
            get_supabase().table("document_chunks").delete().eq("session_id", session_id).execute()
            st.session_state["unisum_sources"] = {}
            st.session_state["unisum_session_id"] = str(uuid.uuid4())
            st.success("Your session data was cleared.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not clear session data: {exc}")
    st.markdown("---")
    with st.expander("How UniSum works"):
        st.markdown(
            "1. Add a PDF, public webpage or YouTube video.\n"
            "2. UniSum extracts and splits its content.\n"
            "3. Embeddings are stored in PostgreSQL.\n"
            "4. Ask questions and receive answers grounded in retrieved passages."
        )
    st.markdown("[GitHub repository ↗](https://github.com/tarun-tripathi/UniSum)")
    st.caption("Demo limits: 10 source indexes · 50 questions per UTC day")
    st.caption("A team project · LNCT Bhopal")

st.markdown("""
<div class="hero">
  <div class="eyebrow">MULTI-SOURCE RESEARCH ASSISTANT</div>
  <h1>Understand more.<br><span>Search less.</span></h1>
  <p>Bring your PDFs, webpages and YouTube videos together. Ask questions and get answers grounded in your source material.</p>
</div>
""", unsafe_allow_html=True)

with st.expander("Privacy & public demo notice"):
    st.caption(
        "Use non-confidential material only. Uploaded text and questions are processed by third-party "
        "hosting and AI services. Old chunks are cleaned opportunistically when the app is used; "
        "this is not a guaranteed deletion schedule. Use “Clear session data” in the sidebar to "
        "remove the indexed data associated with your current session."
    )

pdf_tab, web_tab, youtube_tab = st.tabs(["📄  PDF", "🌐  Website", "▶  YouTube"])

with pdf_tab:
    st.markdown('<div class="section-heading">Add a document</div><div class="section-subtitle">Upload a PDF and ask questions about its contents.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        uploaded = st.file_uploader("Choose a PDF · up to 10 MB and 100 pages", type=["pdf"], key="pdf_upload")
        if uploaded and st.button("Process PDF  →", key="pdf_process", type="primary"):
            try:
                pdf_text = extract_pdf_text(uploaded.getvalue())
                process_source("pdf", uploaded.name, pdf_text)
            except Exception as exc:
                st.error(f"PDF processing failed: {exc}")
    st.markdown("#### Ask your document")
    with st.container(border=True):
        question_panel("pdf", 5)

with web_tab:
    st.markdown('<div class="section-heading">Add a webpage</div><div class="section-subtitle">Use a public HTTPS page as your source.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        web_url = st.text_input("Webpage URL", placeholder="https://example.com/article", key="website_url")
        if st.button("Fetch webpage  →", key="website_process", type="primary"):
            if not web_url.strip():
                st.warning("Enter a URL first.")
            else:
                try:
                    with st.spinner("Fetching and extracting webpage text..."):
                        website_text = extract_website_text(web_url.strip())
                    process_source("website", web_url.strip(), website_text)
                except Exception as exc:
                    st.error(f"Website processing failed: {exc}")
        st.caption("Public HTTPS pages only. Sign-in protected and JavaScript-heavy pages may not work.")
    st.markdown("#### Ask this webpage")
    with st.container(border=True):
        question_panel("website", 10)

with youtube_tab:
    st.markdown('<div class="section-heading">Add a YouTube video</div><div class="section-subtitle">Use the video's available captions as your searchable source.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        youtube_url = st.text_input("YouTube video URL", placeholder="https://www.youtube.com/watch?v=...", key="youtube_url")
        if st.button("Fetch transcript  →", key="youtube_process", type="primary"):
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
    st.markdown("#### Ask this video")
    with st.container(border=True):
        question_panel("youtube", 10)

st.markdown(
    '<div class="footer">UniSum AI · Multi-Source RAG · LNCT Bhopal · '
    'Tarun Tripathi, Vatsalya Shukla and Vishnu Kumar · Guide: Prof. Harsh Nigam</div>',
    unsafe_allow_html=True,
)

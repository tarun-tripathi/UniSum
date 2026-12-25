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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;650;700&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&display=swap');
:root {
  --bg:#f8f7f3; --surface:#ffffff; --surface-soft:#f1efe9;
  --ink:#161d21; --ink-2:#435058; --muted:#66737b;
  --border:rgba(22,29,33,.11); --border-strong:rgba(22,29,33,.2);
  --accent:#0f5c63; --accent-hover:#0a464c; --accent-soft:rgba(15,92,99,.08);
  --warm:#b94435; --shadow:0 4px 14px rgba(16,24,28,.05);
  --serif:"Newsreader",Georgia,serif;
  --sans:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --mono:"JetBrains Mono",ui-monospace,monospace;
}
.stApp { background:var(--bg); color:var(--ink); font-family:var(--sans); }
[data-testid="stHeader"] { background:rgba(248,247,243,.92); }
[data-testid="stSidebar"] { background:#f1efe9; border-right:1px solid var(--border); }
[data-testid="stSidebar"] > div { padding-top:1.5rem; }
.block-container { max-width:1120px; padding:2.5rem clamp(1.2rem,4vw,2.5rem) 3rem; }
.brand-mark { display:flex; align-items:center; gap:.65rem; margin-bottom:.45rem; color:var(--ink); font-weight:650; font-size:1.05rem; letter-spacing:-.03em; }
.brand-icon { display:grid; place-items:center; width:34px; height:34px; border-radius:8px; color:#fff; font-family:var(--serif); font-size:1.1rem; background:var(--accent); }
.sidebar-copy { color:var(--muted); font-size:.84rem; line-height:1.6; margin-bottom:1.2rem; }
.hero { padding:.5rem 0 2rem; border-bottom:1px solid var(--border); margin-bottom:1.8rem; }
.eyebrow { color:var(--accent); font-family:var(--mono); font-size:.7rem; font-weight:600; letter-spacing:.09em; text-transform:uppercase; margin-bottom:.7rem; }
.hero h1 { font-family:var(--serif); font-size:clamp(2.5rem,5vw,4.1rem); font-weight:450; line-height:1.05; letter-spacing:-.035em; margin:0; color:var(--ink); }
.hero h1 span { color:var(--accent); font-style:italic; }
.hero p { color:var(--ink-2); font-size:1rem; line-height:1.7; margin:.9rem 0 0; max-width:670px; }
.section-heading { font-family:var(--serif); font-size:1.65rem; font-weight:500; letter-spacing:-.02em; margin:.1rem 0 .2rem; color:var(--ink); }
.section-subtitle { color:var(--muted); font-size:.9rem; margin-bottom:1.1rem; }
div[data-testid="stVerticalBlockBorderWrapper"] { background:var(--surface); border:1px solid var(--border); border-radius:10px; box-shadow:var(--shadow); }
.stTabs [data-baseweb="tab-list"] { gap:1.1rem; border-bottom:1px solid var(--border); }
.stTabs [data-baseweb="tab"] { height:44px; padding:0 .25rem; color:var(--muted); border-bottom:2px solid transparent; }
.stTabs [aria-selected="true"] { color:var(--accent) !important; border-bottom:2px solid var(--accent) !important; background:transparent !important; }
.stButton > button { border-radius:7px; min-height:2.55rem; font-weight:600; border:1px solid var(--border-strong); color:var(--ink); background:#fff; transition:all .15s ease; }
.stButton > button[kind="primary"] { background:var(--accent); color:#fff; border:1px solid var(--accent); }
.stButton > button:hover { border-color:var(--accent); color:var(--accent); }
.stButton > button[kind="primary"]:hover { background:var(--accent-hover); color:#fff; }
.stTextInput input, .stTextArea textarea { background:#fff; color:var(--ink); border:1px solid var(--border-strong); border-radius:7px; }
.stTextInput input:focus, .stTextArea textarea:focus { border-color:var(--accent); box-shadow:0 0 0 1px var(--accent); }
[data-testid="stFileUploader"] { background:var(--surface-soft); border:1px dashed var(--border-strong); border-radius:8px; padding:.55rem; }
div[data-testid="stAlert"] { border-radius:8px; }
.answer-label { color:var(--accent); font-family:var(--mono); text-transform:uppercase; letter-spacing:.08em; font-size:.68rem; font-weight:600; margin-bottom:.55rem; }
.footer { color:var(--muted); font-size:.78rem; text-align:center; border-top:1px solid var(--border); padding-top:1.25rem; margin-top:2.2rem; }
[data-testid="stCaptionContainer"] { color:var(--muted); }
#MainMenu, footer { visibility:hidden; }
@media (max-width:700px) { .block-container { padding:1.5rem 1rem 2rem; } .hero { padding-top:.2rem; } }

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
    st.markdown("<div class='section-heading'>Add a YouTube video</div><div class='section-subtitle'>Use the video's available captions as your searchable source.</div>", unsafe_allow_html=True)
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

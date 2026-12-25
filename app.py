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
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Space+Mono:wght@400;700&display=swap');
:root{--bg:#f7f6f1;--paper:#fffefa;--ink:#172326;--muted:#687579;--line:rgba(23,35,38,.12);--teal:#12666a;--teal-dark:#0d4d51;--mint:#d9eeea;--sand:#ece8de;--serif:'Newsreader',Georgia,serif;--sans:'DM Sans',sans-serif;--mono:'Space Mono',monospace}
.stApp{background:var(--bg);color:var(--ink);font-family:var(--sans)}
[data-testid="stHeader"]{background:rgba(247,246,241,.94)}
[data-testid="stSidebar"]{background:#eeece4;border-right:1px solid var(--line)}
[data-testid="stSidebar"]>div{padding-top:1.6rem}
.block-container{max-width:1180px;padding:2rem clamp(1.1rem,4vw,3rem) 3.2rem}
.brand-mark{display:flex;align-items:center;gap:.65rem;margin-bottom:.45rem;color:var(--ink);font-weight:700;font-size:1.04rem;letter-spacing:-.03em}
.brand-icon{display:grid;place-items:center;width:36px;height:36px;border-radius:11px;color:white;font-family:var(--serif);font-size:1.2rem;background:var(--teal);box-shadow:0 5px 12px #12666a30}
.sidebar-copy{color:var(--muted);font-size:.84rem;line-height:1.6;margin-bottom:1.2rem}
.hero-shell{position:relative;overflow:hidden;background:#123f42;border-radius:20px;padding:2.5rem 2.7rem;margin:.35rem 0 1.5rem;color:#f7f6f1;box-shadow:0 16px 36px rgba(20,55,56,.13)}
.hero-shell:after{content:"";position:absolute;width:360px;height:360px;right:-90px;top:-150px;border:1px solid #ffffff24;border-radius:50%;box-shadow:0 0 0 34px #ffffff09,0 0 0 70px #ffffff07}
.hero-layout{position:relative;z-index:1;display:flex;align-items:center;justify-content:space-between;gap:2rem}
.hero-copy{max-width:690px}
.hero-kicker{font-family:var(--mono);font-size:.67rem;letter-spacing:.14em;color:#a8d9d1;text-transform:uppercase;margin-bottom:1rem}
.hero-title{font-family:var(--serif);font-size:clamp(2.7rem,5vw,4.5rem);line-height:.98;font-weight:450;letter-spacing:-.04em;margin:0;color:#fff}
.hero-title em{color:#a9ded5;font-weight:400}
.hero-desc{max-width:610px;color:#d4e2df;font-size:1rem;line-height:1.7;margin:1.1rem 0 0}
.hero-art{width:190px;min-width:160px;height:170px;position:relative;display:grid;place-items:center}
.art-card{position:absolute;width:112px;height:132px;border:1px solid #ffffff50;border-radius:13px;background:#ffffff12;backdrop-filter:blur(5px);transform:rotate(-10deg);display:flex;flex-direction:column;justify-content:space-between;padding:13px}
.art-card.back{transform:rotate(9deg) translate(28px,4px);background:#a8d9d122}
.art-lines{display:grid;gap:7px}.art-lines i{height:4px;border-radius:4px;background:#d5e9e4a8}.art-lines i:nth-child(2){width:70%}.art-lines i:nth-child(3){width:48%}
.art-tag{font-family:var(--mono);font-size:.55rem;letter-spacing:.1em;color:#c3e8df}
.workflow-strip{display:flex;align-items:center;gap:.8rem;flex-wrap:wrap;margin:0 0 1.8rem;padding:.85rem 1rem;border:1px solid var(--line);border-radius:12px;background:#fffefa}
.workflow-step{display:flex;align-items:center;gap:.55rem;color:#4b5b5e;font-size:.82rem;font-weight:600}
.workflow-num{display:grid;place-items:center;width:25px;height:25px;border-radius:50%;background:var(--mint);color:var(--teal);font-family:var(--mono);font-size:.68rem}
.workflow-arrow{color:#a5aeaa;font-size:.85rem}
.source-heading{display:flex;align-items:end;justify-content:space-between;gap:1rem;margin:.2rem 0 .85rem}
.source-heading h2{font-family:var(--serif);font-size:1.9rem;font-weight:500;letter-spacing:-.025em;margin:0;color:var(--ink)}
.source-heading p{color:var(--muted);font-size:.85rem;margin:0 0 .25rem}
.stTabs [data-baseweb="tab-list"]{gap:.55rem;border:0;padding:.35rem;background:#eae9e1;border-radius:12px;width:max-content;max-width:100%;margin-bottom:1.1rem}
.stTabs [data-baseweb="tab"]{height:42px;padding:0 1.15rem;border:1px solid transparent;border-radius:9px;color:#5f6b6b;font-weight:600;background:transparent}
.stTabs [aria-selected="true"]{color:var(--teal-dark)!important;background:#fffefa!important;border:1px solid #d9e4df!important;box-shadow:0 2px 6px #1723260c}
div[data-testid="stVerticalBlockBorderWrapper"]{background:var(--paper);border:1px solid var(--line);border-radius:14px;box-shadow:0 5px 18px rgba(22,38,36,.045)}
.section-heading{font-family:var(--serif);font-size:1.7rem;font-weight:500;letter-spacing:-.02em;margin:.1rem 0 .2rem;color:var(--ink)}
.section-subtitle{color:var(--muted);font-size:.9rem;margin-bottom:1rem}
.stButton>button{border-radius:8px;min-height:2.65rem;font-weight:650;border:1px solid #cbd3ce;color:var(--ink);background:#fffefa;transition:all .15s}
.stButton>button[kind="primary"]{background:var(--teal);color:white;border:1px solid var(--teal)}
.stButton>button:hover{border-color:var(--teal);color:var(--teal)}
.stButton>button[kind="primary"]:hover{background:var(--teal-dark);color:white}
.stTextInput input,.stTextArea textarea{background:#fffefa;color:var(--ink);border:1px solid #cbd3ce;border-radius:8px}
.stTextInput input:focus,.stTextArea textarea:focus{border-color:var(--teal);box-shadow:0 0 0 1px var(--teal)}
[data-testid="stFileUploader"]{background:#f3f1e9;border:1px dashed #bfc9c2;border-radius:11px;padding:.6rem}
div[data-testid="stAlert"]{border-radius:10px}
.answer-label{color:var(--teal);font-family:var(--mono);text-transform:uppercase;letter-spacing:.1em;font-size:.67rem;font-weight:700;margin-bottom:.55rem}
.footer{color:var(--muted);font-size:.77rem;text-align:center;border-top:1px solid var(--line);padding-top:1.25rem;margin-top:2.3rem}
[data-testid="stCaptionContainer"]{color:var(--muted)}
#MainMenu,footer{visibility:hidden}
@media(max-width:760px){.block-container{padding:1.2rem .9rem 2rem}.hero-shell{padding:1.7rem 1.4rem;border-radius:15px}.hero-art{display:none}.hero-title{font-size:2.7rem}.workflow-strip{gap:.55rem}.workflow-arrow{display:none}.source-heading{display:block}.source-heading p{margin-top:.3rem}.stTabs [data-baseweb="tab-list"]{width:100%;gap:.15rem}.stTabs [data-baseweb="tab"]{padding:0 .7rem;font-size:.82rem}}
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
<div class="hero-shell">
  <div class="hero-layout">
    <div class="hero-copy">
      <div class="hero-kicker">MULTI-SOURCE RESEARCH ASSISTANT&nbsp; / &nbsp;01</div>
      <h1 class="hero-title">Your sources.<br><em>One clear answer.</em></h1>
      <p class="hero-desc">Bring documents, webpages and video transcripts into one research space. Ask naturally and get answers grounded in the material you provide.</p>
    </div>
    <div class="hero-art" aria-hidden="true">
      <div class="art-card back"><span class="art-tag">SOURCE 03</span><div class="art-lines"><i></i><i></i><i></i></div></div>
      <div class="art-card"><span class="art-tag">UNISUM / AI</span><div class="art-lines"><i></i><i></i><i></i></div><span class="art-tag">INSIGHT ↗</span></div>
    </div>
  </div>
</div>
<div class="workflow-strip">
  <div class="workflow-step"><span class="workflow-num">01</span> Add a source</div>
  <span class="workflow-arrow">/</span>
  <div class="workflow-step"><span class="workflow-num">02</span> Build its index</div>
  <span class="workflow-arrow">/</span>
  <div class="workflow-step"><span class="workflow-num">03</span> Ask and explore</div>
</div>
<div class="source-heading"><h2>Start with a source</h2><p>Choose how you want to bring information in.</p></div>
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

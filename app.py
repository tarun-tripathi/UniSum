import html
import uuid

import streamlit as st

from rag_core import (
    answer_question,
    extract_pdf_text,
    extract_website_text,
    extract_youtube_text,
    get_llm_client,
    get_supabase,
    index_source,
)

st.set_page_config(
    page_title="UniSum — Multi-Source Research Assistant",
    page_icon="U",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg: #FAFAFA;
  --surface: #FFFFFF;
  --surface-subtle: #F4F4F5;
  --border: #E4E4E7;
  --border-strong: #D4D4D8;
  --ink: #09090B;
  --ink-secondary: #52525B;
  --ink-muted: #71717A;
  --accent: #0F766E;
  --accent-hover: #115E59;
  --accent-soft: #F0FDFA;
  --accent-border: #99F6E4;
  --sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
}

/* Global canvas */
html, body, [class*="css"], .stApp {
  font-family: var(--sans);
  color: var(--ink);
  background-color: var(--bg);
}

.stApp {
  background: var(--bg);
}

[data-testid="stHeader"] {
  background: rgba(250, 250, 250, 0.88);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid transparent;
}

.block-container {
  max-width: 920px;
  padding: 2rem clamp(1.25rem, 4vw, 2.5rem) 4rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: var(--surface-subtle);
  border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child {
  padding: 1.5rem 1.25rem 1.25rem;
}

[data-testid="stSidebar"] hr {
  border-color: var(--border);
  margin: 1rem 0;
}

.sb-brand {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  margin-bottom: 0.45rem;
}

.sb-logo {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  background: var(--ink);
  color: #FFFFFF;
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 0.85rem;
  letter-spacing: -0.02em;
  flex-shrink: 0;
}

.sb-title {
  font-size: 1rem;
  font-weight: 650;
  letter-spacing: -0.025em;
  color: var(--ink);
  line-height: 1.1;
}

.sb-subtitle {
  font-size: 0.8rem;
  color: var(--ink-muted);
  line-height: 1.45;
  margin: 0.25rem 0 0.9rem;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.75rem;
  font-weight: 500;
  padding: 0.32rem 0.65rem;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--ink-secondary);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.status-dot.ok { background: #16A34A; }
.status-dot.warn { background: #D97706; }

.sb-section-label {
  font-family: var(--mono);
  font-size: 0.65rem;
  font-weight: 500;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-muted);
  margin: 0.25rem 0 0.55rem;
}

.sb-source-list {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  margin-bottom: 0.75rem;
}

.sb-source-item {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.5rem 0.65rem;
}

.sb-source-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.15rem;
}

.sb-source-type {
  font-family: var(--mono);
  font-size: 0.62rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--accent);
}

.sb-source-chunks {
  font-family: var(--mono);
  font-size: 0.62rem;
  color: var(--ink-muted);
}

.sb-source-name {
  font-size: 0.78rem;
  color: var(--ink);
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sb-empty {
  font-size: 0.78rem;
  color: var(--ink-muted);
  background: rgba(255, 255, 255, 0.55);
  border: 1px dashed var(--border-strong);
  border-radius: 8px;
  padding: 0.65rem 0.75rem;
  margin-bottom: 0.75rem;
}

.sb-footer-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--ink-secondary);
  text-decoration: none;
  padding: 0.3rem 0;
  transition: color 0.15s ease;
}

.sb-footer-link:hover {
  color: var(--ink);
}

.sb-meta {
  font-size: 0.72rem;
  color: var(--ink-muted);
  line-height: 1.5;
  margin-top: 0.6rem;
}

/* Main workspace header */
.ws-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.5rem;
  padding-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1.25rem;
}

.ws-title {
  font-size: clamp(1.65rem, 3vw, 2.05rem);
  font-weight: 700;
  letter-spacing: -0.035em;
  line-height: 1.15;
  color: var(--ink);
  margin: 0 0 0.35rem;
}

.ws-desc {
  font-size: 0.94rem;
  color: var(--ink-secondary);
  margin: 0;
  max-width: 540px;
  line-height: 1.5;
}

.ws-steps {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-shrink: 0;
  font-family: var(--mono);
  font-size: 0.68rem;
  color: var(--ink-muted);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 0.38rem 0.78rem;
  white-space: nowrap;
}

.ws-steps b {
  color: var(--ink);
  font-weight: 500;
}

.ws-steps .sep {
  color: var(--border-strong);
}

/* Tabs (segmented control) */
.stTabs [data-baseweb="tab-list"] {
  gap: 0.25rem;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.25rem;
  width: fit-content;
  margin-bottom: 1.15rem;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
  display: none !important;
}

.stTabs [data-baseweb="tab"] {
  height: 36px;
  padding: 0 1rem;
  border-radius: 7px;
  font-size: 0.86rem;
  font-weight: 500;
  color: var(--ink-secondary);
  background: transparent;
  border: 1px solid transparent;
  transition: all 0.15s ease;
}

.stTabs [data-baseweb="tab"]:hover {
  color: var(--ink);
}

.stTabs [aria-selected="true"] {
  background: var(--surface) !important;
  color: var(--ink) !important;
  border-color: var(--border) !important;
  box-shadow: 0 1px 2px rgba(9, 9, 11, 0.06);
}

/* Bordered cards */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--surface);
  border: 1px solid var(--border) !important;
  border-radius: 12px !important;
  box-shadow: 0 1px 2px rgba(9, 9, 11, 0.03);
  padding: 0.2rem 0.25rem;
}

/* Section headers inside cards */
.card-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.35rem;
}

.card-title {
  font-size: 0.95rem;
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--ink);
  margin: 0;
}

.card-hint {
  font-size: 0.78rem;
  color: var(--ink-muted);
  margin: 0;
}

/* Active source chip */
.source-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  max-width: 100%;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  color: var(--accent);
  border-radius: 999px;
  padding: 0.28rem 0.7rem;
  font-size: 0.76rem;
  font-weight: 500;
  margin-bottom: 0.75rem;
}

.source-chip-name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 440px;
}

.source-chip-meta {
  font-family: var(--mono);
  font-size: 0.68rem;
  opacity: 0.85;
  flex-shrink: 0;
}

/* Inputs & Uploader */
.stTextInput input,
.stTextArea textarea {
  background: var(--surface) !important;
  color: var(--ink) !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: 8px !important;
  font-size: 0.9rem !important;
  padding: 0.55rem 0.75rem !important;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.12) !important;
}

[data-testid="stFileUploader"] {
  background: var(--bg);
  border: 1px dashed var(--border-strong);
  border-radius: 10px;
  padding: 0.45rem;
}

[data-testid="stFileUploader"] section {
  padding: 0.65rem 0.75rem;
}

/* Buttons */
.stButton > button,
[data-testid="stFormSubmitButton"] > button {
  border-radius: 8px !important;
  min-height: 2.5rem;
  font-size: 0.86rem !important;
  font-weight: 500 !important;
  letter-spacing: -0.01em;
  border: 1px solid var(--border-strong) !important;
  background: var(--surface) !important;
  color: var(--ink) !important;
  box-shadow: 0 1px 2px rgba(9, 9, 11, 0.04);
  transition: all 0.15s ease;
}

.stButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
  border-color: var(--ink-muted) !important;
  background: var(--surface-subtle) !important;
}

.stButton > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"] {
  background: var(--accent) !important;
  border-color: var(--accent) !important;
  color: #FFFFFF !important;
}

.stButton > button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {
  background: var(--accent-hover) !important;
  border-color: var(--accent-hover) !important;
  color: #FFFFFF !important;
}

/* Form container cleanup */
[data-testid="stForm"] {
  border: none !important;
  padding: 0 !important;
}

/* Q&A thread styling */
.qa-empty {
  border: 1px dashed var(--border);
  border-radius: 10px;
  background: var(--bg);
  padding: 1.4rem 1.25rem;
  text-align: center;
  margin-top: 0.25rem;
}

.qa-empty-title {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--ink);
  margin: 0 0 0.25rem;
}

.qa-empty-desc {
  font-size: 0.8rem;
  color: var(--ink-muted);
  margin: 0;
}

.qa-item {
  border-top: 1px solid var(--border);
  padding-top: 1rem;
  margin-top: 1rem;
}

.qa-question {
  font-size: 0.96rem;
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--ink);
  margin: 0 0 0.45rem;
}

.qa-badge {
  display: inline-block;
  font-family: var(--mono);
  font-size: 0.62rem;
  font-weight: 500;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  border-radius: 4px;
  padding: 0.14rem 0.42rem;
  margin-bottom: 0.4rem;
}

/* Expanders & alerts */
[data-testid="stExpander"] {
  background: var(--surface);
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
}

[data-testid="stExpander"] summary {
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--ink-secondary);
}

div[data-testid="stAlert"] {
  border-radius: 9px;
  font-size: 0.86rem;
}

[data-testid="stCaptionContainer"] {
  color: var(--ink-muted);
  font-size: 0.78rem;
}

/* Footer */
.ws-footer {
  margin-top: 2.5rem;
  padding-top: 1.15rem;
  border-top: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem 1.5rem;
  font-size: 0.76rem;
  color: var(--ink-muted);
}

#MainMenu, footer {
  visibility: hidden;
}

@media (max-width: 760px) {
  .block-container {
    padding: 1.25rem 1rem 3rem;
  }
  .ws-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.75rem;
  }
  .stTabs [data-baseweb="tab-list"] {
    width: 100%;
  }
  .stTabs [data-baseweb="tab"] {
    flex: 1;
    padding: 0 0.5rem;
    font-size: 0.82rem;
  }
  .card-header {
    flex-direction: column;
    gap: 0.15rem;
  }
}
</style>
""",
    unsafe_allow_html=True,
)

SOURCE_LABELS = {
    "pdf": "PDF",
    "website": "Web",
    "youtube": "YouTube",
}

if "unisum_session_id" not in st.session_state:
    st.session_state["unisum_session_id"] = str(uuid.uuid4())
if "unisum_sources" not in st.session_state:
    st.session_state["unisum_sources"] = {}
if "unisum_history" not in st.session_state:
    st.session_state["unisum_history"] = {}

session_id = st.session_state["unisum_session_id"]
sources = st.session_state["unisum_sources"]
history = st.session_state["unisum_history"]


def process_source(source_type: str, source_label: str, text: str) -> None:
    with st.spinner("Chunking content and building searchable vector index..."):
        source_id, count = index_source(text, source_type, source_label, session_id)
    sources[source_type] = {"id": source_id, "label": source_label, "chunks": count}
    st.session_state["unisum_sources"] = sources
    history[source_type] = []
    st.session_state["unisum_history"] = history
    st.success(f"Indexed {count} searchable chunks from {source_label}")


def render_question_panel(source_type: str, top_k: int, placeholder: str) -> None:
    source = sources.get(source_type)
    if not source:
        st.markdown(
            """
            <div class="qa-empty">
              <p class="qa-empty-title">No source indexed yet</p>
              <p class="qa-empty-desc">Add and index a source above to start asking grounded questions.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    safe_label = html.escape(source["label"])
    st.markdown(
        f"""
        <div class="source-chip">
          <span class="source-chip-name" title="{safe_label}">{safe_label}</span>
          <span class="source-chip-meta">{source['chunks']} chunks</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form(key=f"{source_type}_ask_form", clear_on_submit=True):
        col_input, col_btn = st.columns([5, 1.3], vertical_alignment="center")
        with col_input:
            question = st.text_input(
                "Ask a question",
                key=f"{source_type}_question_input",
                placeholder=placeholder,
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button("Ask →", type="primary", use_container_width=True)

    if submitted:
        cleaned = question.strip()
        if not cleaned:
            st.warning("Enter a question first.")
        else:
            try:
                with st.spinner("Retrieving relevant passages and generating answer..."):
                    answer = answer_question(cleaned, source["id"], session_id, top_k=top_k)
                entries = history.get(source_type, [])
                not_found = answer.strip().lower() == "no"
                entries.insert(
                    0,
                    {
                        "question": cleaned,
                        "answer": (
                            "This source doesn't contain enough information to answer that question."
                            if not_found
                            else answer
                        ),
                        "not_found": not_found,
                    },
                )
                history[source_type] = entries
                st.session_state["unisum_history"] = history
            except Exception as exc:
                st.error(f"Could not generate an answer: {exc}")

    entries = history.get(source_type, [])
    if not entries:
        st.caption("Try asking for a summary, key arguments, specific definitions, or takeaways.")
        return

    for entry in entries:
        safe_q = html.escape(entry["question"])
        st.markdown(
            f'<div class="qa-item"><p class="qa-question">{safe_q}</p>',
            unsafe_allow_html=True,
        )
        if entry["not_found"]:
            st.warning(entry["answer"])
        else:
            st.markdown('<span class="qa-badge">Grounded answer</span>', unsafe_allow_html=True)
            st.markdown(entry["answer"])
        st.markdown("</div>", unsafe_allow_html=True)


# Sidebar
with st.sidebar:
    st.markdown(
        """
        <div class="sb-brand">
          <div class="sb-logo">U</div>
          <div class="sb-title">UniSum</div>
        </div>
        <p class="sb-subtitle">Ask grounded questions across PDFs, webpages, and YouTube videos.</p>
        """,
        unsafe_allow_html=True,
    )

    try:
        get_supabase()
        get_llm_client()
        st.markdown(
            '<div class="status-pill"><span class="status-dot ok"></span>Cloud services ready</div>',
            unsafe_allow_html=True,
        )
    except Exception:
        st.markdown(
            '<div class="status-pill"><span class="status-dot warn"></span>Setup required</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown('<div class="sb-section-label">Session sources</div>', unsafe_allow_html=True)

    if sources:
        cards_html = []
        for s_type, s_info in sources.items():
            label = html.escape(SOURCE_LABELS.get(s_type, s_type))
            name = html.escape(s_info["label"])
            chunks = int(s_info["chunks"])
            cards_html.append(
                f"""
                <div class="sb-source-item">
                  <div class="sb-source-top">
                    <span class="sb-source-type">{label}</span>
                    <span class="sb-source-chunks">{chunks} chunks</span>
                  </div>
                  <div class="sb-source-name" title="{name}">{name}</div>
                </div>
                """
            )
        st.markdown(
            f'<div class="sb-source-list">{"".join(cards_html)}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="sb-empty">No sources indexed yet. Pick a tab to add a PDF, URL, or video.</div>',
            unsafe_allow_html=True,
        )

    if st.button("Clear session data", use_container_width=True):
        try:
            get_supabase().table("document_chunks").delete().eq("session_id", session_id).execute()
            st.session_state["unisum_sources"] = {}
            st.session_state["unisum_history"] = {}
            st.session_state["unisum_session_id"] = str(uuid.uuid4())
            st.success("Session data cleared.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not clear session data: {exc}")

    st.markdown("---")

    with st.expander("How it works"):
        st.markdown(
            "1. Extract text from a PDF, public HTTPS webpage, or YouTube captions.\n"
            "2. Split into 450-character chunks (50-character overlap).\n"
            "3. Embed with `all-MiniLM-L6-v2` and store in Supabase pgvector.\n"
            "4. Retrieve top matches and answer strictly from that context with Gemini."
        )

    with st.expander("Privacy & demo limits"):
        st.caption(
            "Use non-confidential material only. Content and questions are processed by "
            "third-party hosting and AI services. Shared demo limits: 10 source indexes "
            "and 50 questions per UTC day. Expired chunks are cleaned opportunistically."
        )

    st.markdown("---")
    st.markdown(
        """
        <a class="sb-footer-link" href="https://github.com/tarun-tripathi/UniSum" target="_blank" rel="noreferrer">
          <span>GitHub repository</span><span>↗</span>
        </a>
        <div class="sb-meta">
          B.Tech Major Project · LNCT Bhopal<br>
          Session 2025–26
        </div>
        """,
        unsafe_allow_html=True,
    )

# Main workspace header
st.markdown(
    """
    <div class="ws-header">
      <div>
        <h1 class="ws-title">Research workspace</h1>
        <p class="ws-desc">Bring documents, webpages, and video transcripts into one focused place. Every answer is grounded in your source material.</p>
      </div>
      <div class="ws-steps">
        <b>1</b> Add <span class="sep">·</span> <b>2</b> Index <span class="sep">·</span> <b>3</b> Ask
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

pdf_tab, web_tab, youtube_tab = st.tabs(["PDF Document", "Website", "YouTube Video"])

with pdf_tab:
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">
              <p class="card-title">Upload PDF</p>
              <p class="card-hint">Max 10 MB · 100 pages · Selectable text</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader(
            "Upload a PDF file",
            type=["pdf"],
            key="pdf_upload",
            label_visibility="collapsed",
        )
        if uploaded:
            if st.button("Index PDF", key="pdf_process", type="primary"):
                try:
                    pdf_text = extract_pdf_text(uploaded.getvalue())
                    process_source("pdf", uploaded.name, pdf_text)
                except Exception as exc:
                    st.error(f"PDF processing failed: {exc}")

    st.write("")
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">
              <p class="card-title">Ask this document</p>
              <p class="card-hint">Top 5 relevant chunks</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_question_panel(
            "pdf",
            5,
            "e.g., What are the main conclusions in this document?",
        )

with web_tab:
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">
              <p class="card-title">Import webpage</p>
              <p class="card-hint">Public HTTPS HTML · Max 5 MB</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form(key="website_fetch_form"):
            col_url, col_fetch = st.columns([5, 1.4], vertical_alignment="center")
            with col_url:
                web_url = st.text_input(
                    "Webpage URL",
                    placeholder="https://example.com/article",
                    key="website_url",
                    label_visibility="collapsed",
                )
            with col_fetch:
                fetch_web = st.form_submit_button("Fetch page", type="primary", use_container_width=True)
        if fetch_web:
            if not web_url.strip():
                st.warning("Enter a URL first.")
            else:
                try:
                    with st.spinner("Fetching and extracting webpage text..."):
                        website_text = extract_website_text(web_url.strip())
                    process_source("website", web_url.strip(), website_text)
                except Exception as exc:
                    st.error(f"Website processing failed: {exc}")
        st.caption("Login-protected and JavaScript-heavy single-page apps may not extract cleanly.")

    st.write("")
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">
              <p class="card-title">Ask this webpage</p>
              <p class="card-hint">Top 10 relevant chunks</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_question_panel(
            "website",
            10,
            "e.g., Summarize the key points on this page.",
        )

with youtube_tab:
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">
              <p class="card-title">Import YouTube video</p>
              <p class="card-hint">Requires English or Hindi captions</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form(key="youtube_fetch_form"):
            col_yt, col_yt_btn = st.columns([5, 1.6], vertical_alignment="center")
            with col_yt:
                youtube_url = st.text_input(
                    "YouTube video URL",
                    placeholder="https://www.youtube.com/watch?v=...",
                    key="youtube_url",
                    label_visibility="collapsed",
                )
            with col_yt_btn:
                fetch_yt = st.form_submit_button("Fetch transcript", type="primary", use_container_width=True)
        if fetch_yt:
            if not youtube_url.strip():
                st.warning("Enter a YouTube URL first.")
            else:
                try:
                    with st.spinner("Retrieving available captions..."):
                        transcript, canonical_url = extract_youtube_text(youtube_url.strip())
                    process_source("youtube", canonical_url, transcript)
                except Exception as exc:
                    st.error(f"YouTube processing failed: {exc}")
        st.caption("Works with videos that have public captions enabled.")

    st.write("")
    with st.container(border=True):
        st.markdown(
            """
            <div class="card-header">
              <p class="card-title">Ask this video</p>
              <p class="card-hint">Top 10 relevant chunks</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_question_panel(
            "youtube",
            10,
            "e.g., What topics are covered in this video?",
        )

st.markdown(
    """
    <div class="ws-footer">
      <span>UniSum · Multi-Source RAG</span>
      <span>Tarun Tripathi, Vatsalya Shukla &amp; Vishnu Kumar · Guide: Prof. Harsh Nigam · LNCT Bhopal</span>
    </div>
    """,
    unsafe_allow_html=True,
)

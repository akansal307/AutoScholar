import html
import os
import re
import time
from datetime import datetime
from urllib.parse import urlsplit
from uuid import uuid4

import streamlit as st

from Core.exceptions import AutoScholarError


MAX_UPLOAD_BYTES = 25 * 1024 * 1024

RESEARCH = "Research a topic"
SIMPLIFY = "Simplify a PDF"
NAV_LABELS = {RESEARCH: "🔍  Research a topic", SIMPLIFY: "📄  Simplify a PDF"}

EXAMPLE_TOPICS = [
    "Graph neural networks for drug discovery",
    "Detecting AI-generated misinformation on social media",
    "Retrieval-augmented generation for question answering",
]

# Claim statuses from the Critic that count as verified.
VERIFIED_STATUSES = {"supported"}

# (display name, regex that recognises the stage in a progress label, idle text)
STAGES = [
    ("Planner", r"\bplanneragent\b", "Splits the topic into research questions"),
    ("Search Agent", r"\bsearchagent\b", "Finds relevant papers"),
    ("Reader Agent", r"\breaderagent\b", "Reads and indexes the papers"),
    ("Analyst Agent", r"\banalystagent\b", "Groups and ranks papers by theme"),
    ("Writer Agent", r"\bwriteragent\b", "Writes the literature review"),
    ("Critic Agent", r"\bcriticagent\b", "Checks claims against the sources"),
]


st.set_page_config(
    page_title="AutoScholar",
    page_icon="📚",
    layout="wide",
)

# ---------------------------------------------------------------- styling
st.markdown(
    """
    <style>
    /* ===== AutoScholar theme: all custom CSS lives in this block ===== */
    .block-container { max-width: 1120px; padding-top: 3rem !important; }
    [data-testid="stSidebar"] {
        background: #120e28;
        border-right: 1px solid #2a2450;
    }
    [data-testid="stSidebar"] .stRadio label p { font-size: 0.98rem; }

    .brand { display: flex; align-items: center; gap: 0.7rem; margin: 0.4rem 0 1.4rem; }
    .brand .logo {
        font-size: 1.7rem; width: 2.8rem; height: 2.8rem;
        display: flex; align-items: center; justify-content: center;
        border-radius: 14px; background: linear-gradient(135deg, #5b3fd9, #8b6cff);
    }
    .brand b { font-size: 1.15rem; display: block; line-height: 1.2; }
    .brand span { font-size: 0.78rem; color: #a59fcb; }

    .hero h1 {
        max-width: 100%; font-size: clamp(1.6rem, 4vw, 2.3rem);
        margin: 0; padding: 0.08em 0; line-height: 1.25;
        overflow-wrap: anywhere;
    }
    .hero h1 em { font-style: normal; color: #a78bfa; }
    .hero p { color: #b7b2d6; margin: 0.3rem 0 1.1rem; font-size: 1.05rem; }

    [data-testid="stForm"] {
        border: 1px solid #2a2450; border-radius: 16px;
        background: #171330; padding: 0.7rem 0.9rem;
    }
    [data-testid="stTextInput"] input {
        background: transparent; font-size: 1rem;
    }

    .stButton > button,
    [data-testid="stFormSubmitButton"] > button,
    [data-testid="stDownloadButton"] > button,
    [data-testid="stLinkButton"] a {
        width: 100%; border-radius: 12px; border: 1px solid #3a3270;
    }
    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"],
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-primaryFormSubmit"] {
        background: linear-gradient(135deg, #6a49f0, #8b6cff);
        border: none; color: #fff; font-weight: 600;
    }

    .metric-card {
        display: flex; align-items: center; gap: 0.9rem;
        background: #171330; border: 1px solid #2a2450;
        border-radius: 16px; padding: 0.95rem 1.1rem;
    }
    .metric-icon {
        font-size: 1.4rem; width: 2.9rem; height: 2.9rem; flex: none;
        display: flex; align-items: center; justify-content: center;
        border-radius: 12px; background: #2a2160;
    }
    .metric-label { color: #b7b2d6; font-size: 0.85rem; }
    .metric-value { font-size: 1.7rem; font-weight: 700; line-height: 1.2; }

    .wf-card {
        background: #171330; border: 1px solid #2a2450;
        border-radius: 16px; padding: 1rem 1.1rem;
    }
    .wf-head {
        display: flex; justify-content: space-between; align-items: center;
        font-weight: 600; font-size: 1.05rem; margin-bottom: 0.7rem;
    }
    .wf-badge { font-size: 0.8rem; font-weight: 500; color: #34d399; }
    .wf-row { display: flex; align-items: center; gap: 0.8rem; padding: 0.5rem 0; }
    .wf-dot {
        width: 1.7rem; height: 1.7rem; flex: none; border-radius: 50%;
        display: flex; align-items: center; justify-content: center;
        font-size: 0.8rem; border: 2px solid #3a3270; color: #6f6a99;
    }
    .wf-row.done .wf-dot { background: #34d399; border-color: #34d399; color: #0e0b1f; font-weight: 700; }
    .wf-row.running .wf-dot { border-color: #8b6cff; color: #8b6cff; background: #2a2160; }
    .wf-row.skipped .wf-dot { opacity: 0.5; }
    .wf-text { flex: 1; display: flex; flex-direction: column; min-width: 0; }
    .wf-text b { font-size: 0.95rem; }
    .wf-text span { color: #a59fcb; font-size: 0.82rem; }
    .wf-row.waiting .wf-text, .wf-row.skipped .wf-text { opacity: 0.6; }
    .wf-time { color: #a59fcb; font-size: 0.82rem; }

    .badge {
        display: inline-block; padding: 0.15rem 0.7rem; border-radius: 999px;
        font-size: 0.8rem; font-weight: 600; margin-bottom: 0.3rem;
    }
    .badge.ok { background: rgba(52, 211, 153, 0.18); color: #34d399; }
    .badge.mid { background: rgba(251, 191, 36, 0.18); color: #fbbf24; }
    .badge.bad { background: rgba(248, 113, 113, 0.18); color: #f87171; }

    [data-testid="stExpander"], [data-testid="stChatMessage"] {
        border-radius: 14px;
    }
    button[data-baseweb="tab"] { font-size: 0.95rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- helpers
def greeting():
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def hero(title_html, subtitle):
    st.markdown(
        f'<div class="hero"><h1>{title_html}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def metric_card(icon, label, value):
    return (
        '<div class="metric-card">'
        f'<div class="metric-icon">{icon}</div>'
        f'<div><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div></div>'
        "</div>"
    )


def safe_url(url):
    """Return the url only if it is a normal http(s) link."""
    try:
        parsed = urlsplit(url or "")
    except ValueError:
        return None
    if parsed.scheme.lower() in {"http", "https"} and parsed.netloc:
        return url
    return None


class StageTracker:
    """Turns the pipeline's progress labels into per-agent status and timings."""

    def __init__(self):
        self.started = {}
        self.ended = {}
        self.details = {}
        self.current = None

    @staticmethod
    def detect(label):
        text = label.lower()
        for index, (_, pattern, _) in enumerate(STAGES):
            if re.search(pattern, text):
                return index
        return None

    def update(self, label):
        index = self.detect(label)
        now = time.time()
        if index is None:
            # Unknown label: keep it as extra detail for the running stage.
            if self.current is not None:
                self.details[self.current] = label
            return
        if index != self.current:
            if self.current is not None:
                self.ended[self.current] = now
            self.current = index
            self.started.setdefault(index, now)
            self.ended.pop(index, None)
        self.details[index] = label

    def finish(self):
        if self.current is not None:
            self.ended[self.current] = time.time()
            self.current = None

    def snapshot(self, finished=False):
        now = time.time()
        rows = []
        for index in range(len(STAGES)):
            if index == self.current:
                state = "running"
            elif index in self.started:
                state = "done"
            else:
                state = "skipped" if finished else "waiting"
            seconds = None
            if index in self.started:
                seconds = self.ended.get(index, now) - self.started[index]
            rows.append({
                "state": state,
                "detail": self.details.get(index, ""),
                "seconds": seconds,
            })
        return rows


def workflow_html(rows, live):
    badge = (
        '<span class="wf-badge">● Live</span>'
        if live
        else '<span class="wf-badge">Complete</span>'
    )
    items = []
    for (name, _, idle_text), row in zip(STAGES, rows):
        icon = {"done": "✓", "running": "●"}.get(row["state"], "○")
        detail = html.escape(row["detail"] or idle_text)
        if row["state"] == "skipped":
            detail = "Not reported by this run"
        seconds = ""
        if row["seconds"] is not None:
            seconds = f"{row['seconds']:.0f}s"
        items.append(
            f'<div class="wf-row {row["state"]}">'
            f'<div class="wf-dot">{icon}</div>'
            f'<div class="wf-text"><b>{name}</b><span>{detail}</span></div>'
            f'<div class="wf-time">{seconds}</div></div>'
        )
    body = "".join(items)
    return (
        '<div class="wf-card">'
        f'<div class="wf-head"><span>✨ Research Workflow</span>{badge}</div>'
        f"{body}</div>"
    )


def render_papers_tab(ranking):
    if not ranking:
        st.info("No recommended papers for this run.")
        return
    for index, paper in enumerate(ranking):
        with st.container(border=True):
            st.markdown(f"**{paper['title']}**")
            url = safe_url(paper.get("url", ""))
            if url:
                st.link_button("Open paper", url, key=f"paper-{index}")


def render_sources_tab(sources):
    if not sources:
        st.info("No sources were cited.")
        return
    for source in sources:
        page = f" — page {source['page']}" if source["page"] is not None else ""
        with st.container(border=True):
            st.markdown(f"**[{source['ref']}] {source['paper_title']}**{page}")
            st.write(source["text"])


def render_verification_tab(critique):
    if not critique:
        st.info("No claim checks for this run.")
        return
    for item in critique:
        status = str(item["status"]).lower()
        if status in VERIFIED_STATUSES:
            css = "ok"
        elif "partial" in status or "unclear" in status:
            css = "mid"
        else:
            css = "bad"
        label = html.escape(status.replace("_", " ").title())
        with st.container(border=True):
            st.markdown(
                f'<span class="badge {css}">{label}</span>',
                unsafe_allow_html=True,
            )
            st.write(item["claim"])
            st.caption(item["reason"])
            for evidence in item["evidence"]:
                page = (
                    f", page {evidence['page']}"
                    if evidence["page"] is not None
                    else ""
                )
                st.caption(
                    f"{evidence['paper_title']}, chunk "
                    f"{evidence['chunk_index']}{page}"
                )


def render_research_result(message, review_count):
    details = message["details"]
    sources = details.get("writer_sources") or []
    critique = details.get("critique") or []
    ranking = details.get("ranking") or []

    verified = sum(
        1 for item in critique if str(item["status"]).lower() in VERIFIED_STATUSES
    )
    verified_text = f"{round(100 * verified / len(critique))}%" if critique else "—"

    cards = [
        ("📄", "Papers recommended", len(ranking)),
        ("📚", "Sources cited", len(sources)),
        ("🛡️", "Claims verified", verified_text),
        ("📝", "Reviews this session", review_count),
    ]
    for column, (icon, label, value) in zip(st.columns(4), cards):
        column.markdown(metric_card(icon, label, value), unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([2, 3])
    left.markdown(
        workflow_html(message["stages"], live=False), unsafe_allow_html=True
    )
    with right:
        overview, papers, sources_tab, verification = st.tabs(
            ["Overview", "Papers", "Sources", "Verification"]
        )
        with overview:
            st.markdown(f"#### {message['topic']}")
            st.markdown(message["content"])
            st.download_button(
                "Download literature review",
                data=message["content"],
                file_name="literature_review.md",
                mime="text/markdown",
                key=f"review-{message['id']}",
            )
        with papers:
            render_papers_tab(ranking)
        with sources_tab:
            render_sources_tab(sources)
        with verification:
            render_verification_tab(critique)


def render_chat_message(message):
    """Used by the PDF page, and for error messages."""
    with st.chat_message(message["role"]):
        if message.get("error"):
            st.error(message["content"])
            return
        st.markdown(message["content"])
        if message.get("kind") == "paper":
            st.download_button(
                "Download simplified summary",
                data=message["content"],
                file_name="paper_summary.md",
                mime="text/markdown",
                key=f"summary-{message['id']}",
            )


# ---------------------------------------------------------------- sidebar
st.sidebar.markdown(
    '<div class="brand"><div class="logo">🎓</div>'
    "<div><b>AutoScholar</b><span>AI Research Assistant</span></div></div>",
    unsafe_allow_html=True,
)
mode = st.sidebar.radio(
    "Navigation",
    (RESEARCH, SIMPLIFY),
    format_func=lambda option: NAV_LABELS[option],
    label_visibility="collapsed",
)
history_key = "research_chat" if mode == RESEARCH else "pdf_chat"
history = st.session_state.setdefault(history_key, [])

st.sidebar.caption(
    "Research uses the full paper-search pipeline. PDF simplification "
    "summarizes one uploaded paper."
)
if st.sidebar.button("Clear this conversation"):
    st.session_state[history_key] = []
    st.rerun()

with st.sidebar.expander("Setup", expanded=False):
    if mode == RESEARCH:
        st.caption("Research needs your LLM key and GOOGLE_API_KEY (Gemini embeddings).")
        if not os.environ.get("GOOGLE_API_KEY"):
            st.warning(
                "GOOGLE_API_KEY was not found in the environment. Ignore this if "
                "you load keys from a .env file."
            )
    else:
        st.caption("PDF simplification needs your LLM key (GROQ_API_KEY by default).")
        if not os.environ.get("GROQ_API_KEY"):
            st.warning(
                "GROQ_API_KEY was not found in the environment. Ignore this if "
                "you load keys from a .env file."
            )


# ---------------------------------------------------------------- research page
if mode == RESEARCH:
    hero(
        f"{greeting()}, <em>Researcher</em> 👋",
        "Let’s explore the latest research together.",
    )

    topic = None
    with st.form("topic_form", clear_on_submit=True):
        input_col, button_col = st.columns([5, 1])
        typed = input_col.text_input(
            "Research topic",
            placeholder="Enter a research topic (e.g. graph neural networks for drug discovery)",
            label_visibility="collapsed",
        )
        submitted = button_col.form_submit_button("✨ Start Research", type="primary")
    if submitted and typed.strip():
        topic = typed.strip()

    research_results = [m for m in history if m.get("kind") == "research"]
    if not history:
        st.caption("New here? Try one of these:")
        for column, example in zip(st.columns(3), EXAMPLE_TOPICS):
            if column.button(example, key=f"example-{example}"):
                topic = example

    if topic:
        history.append({"role": "user", "content": topic})
        try:
            from main import run_pipeline

            tracker = StageTracker()
            workflow_slot = st.empty()
            workflow_slot.markdown(
                workflow_html(tracker.snapshot(), live=True), unsafe_allow_html=True
            )

            def on_progress(label):
                tracker.update(label)
                workflow_slot.markdown(
                    workflow_html(tracker.snapshot(), live=True),
                    unsafe_allow_html=True,
                )

            with st.spinner("Researching your topic..."):
                memory = run_pipeline(topic, progress_callback=on_progress)
            tracker.finish()

            history.append({
                "role": "assistant",
                "kind": "research",
                "topic": topic,
                "content": memory.get("review"),
                "details": {
                    "writer_sources": memory.get("writer_sources"),
                    "critique": memory.get("critique"),
                    "ranking": memory.get("ranking"),
                },
                "stages": tracker.snapshot(finished=True),
                "id": uuid4().hex,
            })
        except AutoScholarError as error:
            history.append({
                "role": "assistant",
                "content": f"Research failed: {error}",
                "error": True,
            })
        st.rerun()

    if history and history[-1].get("error"):
        render_chat_message(history[-1])

    if research_results:
        render_research_result(research_results[-1], len(research_results))
        if len(research_results) > 1:
            with st.expander("Earlier research in this session"):
                for earlier in reversed(research_results[:-1]):
                    st.markdown(f"**{earlier['topic']}**")
                    st.markdown(earlier["content"])
                    st.divider()
    elif not history:
        st.info("Enter a topic above to search papers and get a cited review with claim checks.")


# ---------------------------------------------------------------- PDF page
else:
    hero(
        "Simplify a <em>research paper</em> 📄",
        "Upload a text-based PDF for a plain-language summary with page citations.",
    )
    st.caption(
        "Scanned PDFs that need OCR are not supported yet. PDF text is sent to the "
        "configured LLM provider to generate the summary."
    )

    if not history:
        with st.chat_message("assistant"):
            st.markdown(
                "Upload a research-paper PDF below and I’ll explain its main idea, "
                "methods, findings, and limitations in plain language."
            )

    for saved_message in history:
        render_chat_message(saved_message)

    uploaded_pdf = st.file_uploader(
        "Choose a research-paper PDF",
        type=["pdf"],
        help="Maximum file size: 25 MB.",
    )
    simplify_clicked = st.button(
        "Simplify paper",
        type="primary",
        disabled=uploaded_pdf is None,
    )

    if simplify_clicked and uploaded_pdf is not None:
        if uploaded_pdf.size > MAX_UPLOAD_BYTES:
            st.error("Please upload a PDF smaller than 25 MB.")
        else:
            user_message = f"Please simplify this paper: {uploaded_pdf.name}"
            history.append({"role": "user", "content": user_message})
            with st.chat_message("user"):
                st.markdown(user_message)

            try:
                from Core.paper_simplifier import PaperSimplifier

                with st.chat_message("assistant"):
                    with st.status("Reading the paper...", expanded=True) as status:
                        summary = PaperSimplifier().simplify_pdf(
                            uploaded_pdf.getvalue(),
                            filename=uploaded_pdf.name,
                            progress_callback=lambda label: status.update(label=label),
                        )
                        status.update(label="Summary ready", state="complete")
                    st.markdown(summary)
                    message_id = uuid4().hex
                    st.download_button(
                        "Download simplified summary",
                        data=summary,
                        file_name="paper_summary.md",
                        mime="text/markdown",
                        key=f"summary-{message_id}",
                    )
                history.append({
                    "role": "assistant",
                    "content": summary,
                    "kind": "paper",
                    "id": message_id,
                })
            except AutoScholarError as error:
                message = {
                    "role": "assistant",
                    "content": f"Paper simplification failed: {error}",
                    "error": True,
                }
                with st.chat_message("assistant"):
                    st.error(message["content"])
                history.append(message)

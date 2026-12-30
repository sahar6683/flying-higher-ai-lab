import os
import time
import html
import streamlit as st
from google import genai
from rag_pipeline import VoltEdgeRAGPipeline

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="VoltEdge Hybrid RAG & GraphRAG Demo",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- CUSTOM BRANDING CSS (Exact Palette) ---
st.markdown(
    """
    <style>
    /* Hide sidebar and top white Streamlit header bar completely */
    [data-testid="stSidebar"], [data-testid="collapsedControl"], header[data-testid="stHeader"] {
        display: none !important;
    }

    .stApp {
        background-color: #0a0813;
        color: #FFFFFF;
    }

    /* Reduce top/bottom page padding */
    .block-container {
        padding-top: 1.1rem !important;
        padding-bottom: 1.5rem !important;
    }

    /* Primary Button: Bigger & Bold (#cf3a85 -> hover #921051) */
    .stButton > button[kind="primary"] {
        background-color: #cf3a85;
        color: #FFFFFF;
        border: none;
        font-weight: 800;
        font-size: 1.15rem;
        padding: 0.7rem 1.8rem;
        border-radius: 8px;
        width: 100%;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #921051;
        color: #FFFFFF;
    }

    /* Secondary Button (Stop and Reset) */
    .stButton > button[kind="secondary"] {
        background-color: #1c162d;
        color: #FFFFFF;
        border: 1px solid #cf3a85;
        font-weight: 600;
        font-size: 1.0rem;
        padding: 0.7rem 1.4rem;
        border-radius: 8px;
        width: 100%;
    }
    .stButton > button[kind="secondary"]:hover {
        background-color: #2e2447;
        border-color: #FFFFFF;
    }

    /* Running status badge beside buttons */
    .running-status {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        color: #cf3a85;
        font-weight: 700;
        font-size: 1.05rem;
        padding-top: 0.75rem;
    }

    /* Tight custom divider */
    .tight-divider {
        border: none;
        border-top: 1px solid #921051;
        margin: 0.35rem 0 0.65rem 0;
    }

    /* Hero Title (Solid Main Focus Pink, no gradient) */
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #cf3a85;
        margin-bottom: 0.15rem;
        line-height: 1.15;
    }

    /* Hero Subtitle (White, bold, slightly bigger) */
    .hero-sub {
        color: #FFFFFF;
        font-weight: 700;
        font-size: 1.15rem;
        margin-bottom: 0.1rem;
    }

    /* Main Question Section Label (Bigger, white, bold) */
    .section-label {
        font-size: 1.3rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-top: 0.1rem;
        margin-bottom: 0.55rem;
    }

    /* Make selectbox labels white & readable */
    div[data-testid="stSelectbox"] label {
        color: #FFFFFF !important;
        font-weight: 600 !important;
        font-size: 0.98rem !important;
    }

    /* Selected Question & Ground Truth Display */
    .selected-q-block {
        margin-top: 0.5rem;
        margin-bottom: 0.9rem;
    }
    .selected-q-text {
        color: #cf3a85;
        font-weight: 700;
        font-size: 1.15rem;
        line-height: 1.45;
        margin-bottom: 0.4rem;
    }
    .ground-truth-text {
        color: #FFFFFF;
        font-weight: 700;
        font-size: 1rem;
        line-height: 1.45;
    }
    .ground-truth-label {
        color: #808080;
        font-weight: 600;
        margin-right: 6px;
    }

    /* Badges */
    .badge-std {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background-color: #141024;
        color: #FFFFFF;
        border: 1px solid #808080;
        margin-right: 6px;
        margin-bottom: 8px;
    }
    .badge-graph {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background-color: #921051;
        color: #FFFFFF;
        border: 1px solid #cf3a85;
        margin-right: 6px;
        margin-bottom: 8px;
    }
    .badge-heal {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background-color: rgba(245, 158, 11, 0.15);
        color: #F59E0B;
        border: 1px solid #F59E0B;
        margin-right: 6px;
        margin-bottom: 8px;
    }

    /* Verdict Badges */
    .verdict-pass {
        display: inline-block;
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 700;
        background-color: rgba(16, 185, 129, 0.16);
        color: #10B981;
        border: 1px solid #10B981;
        margin-left: 10px;
        vertical-align: middle;
    }
    .verdict-partial {
        display: inline-block;
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 700;
        background-color: rgba(245, 158, 11, 0.16);
        color: #F59E0B;
        border: 1px solid #F59E0B;
        margin-left: 10px;
        vertical-align: middle;
    }
    .verdict-fail {
        display: inline-block;
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 700;
        background-color: rgba(239, 68, 68, 0.16);
        color: #EF4444;
        border: 1px solid #EF4444;
        margin-left: 10px;
        vertical-align: middle;
    }

    /* Result Title */
    .card-title {
        font-size: 1.45rem;
        font-weight: 800;
        color: #cf3a85;
        margin-top: 0.75rem;
        margin-bottom: 0.5rem;
    }

    /* Fix Expander Header Visibility When Opened or Hovered */
    div[data-testid="stExpander"] {
        background-color: #141024 !important;
        border: 1px solid #921051 !important;
        border-radius: 8px !important;
        margin-bottom: 0.6rem !important;
    }
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] summary:hover,
    div[data-testid="stExpander"] details[open] > summary {
        background-color: #141024 !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stExpander"] summary p,
    div[data-testid="stExpander"] summary span,
    div[data-testid="stExpander"] summary svg {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
        font-weight: 600 !important;
    }

    /* Retrieved Sources Box (Dark text on light card) */
    .source-box {
        background-color: #FFFFFF;
        color: #0a0813;
        border-radius: 8px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.65rem;
        border-left: 4px solid #cf3a85;
        font-size: 0.9rem;
        line-height: 1.45;
    }
    .source-box strong {
        color: #921051;
    }

    /* Pipeline Diagram Styles */
    .pipe-container {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 0.75rem 0.25rem;
    }
    .pipe-node {
        background-color: #141024;
        color: #FFFFFF;
        border: 1px solid #808080;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 0.82rem;
        font-weight: 600;
        text-align: center;
    }
    .pipe-node-active {
        background-color: #921051;
        color: #FFFFFF;
        border: 1px solid #cf3a85;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 0.82rem;
        font-weight: 700;
        text-align: center;
    }
    .pipe-node-heal {
        background-color: rgba(245, 158, 11, 0.18);
        color: #F59E0B;
        border: 1px solid #F59E0B;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 0.82rem;
        font-weight: 700;
        text-align: center;
    }
    .pipe-arrow {
        color: #cf3a85;
        font-weight: 800;
        font-size: 1rem;
    }

    /* Footer */
    .footer {
        text-align: center;
        color: #808080;
        font-size: 0.9rem;
        margin-top: 2rem;
        padding-top: 0.85rem;
        border-top: 1px solid #921051;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- LOAD PIPELINE (CACHED) ---
@st.cache_resource(show_spinner="Initializing VoltEdge RAG & Neo4j Knowledge Graph...")
def load_pipeline():
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    return VoltEdgeRAGPipeline(
        data_dir=data_dir,
        gemini_api_key=st.secrets["GEMINI_API_KEY"],
        neo4j_uri=st.secrets["NEO4J_URI"],
        neo4j_username=st.secrets["NEO4J_USERNAME"],
        neo4j_password=st.secrets["NEO4J_PASSWORD"],
    )


pipeline = load_pipeline()


# --- CACHED QUERY EXECUTION ---
@st.cache_data(show_spinner=False)
def run_cached_query(mode_key: str, question: str):
    if mode_key == "Standard RAG":
        return pipeline.ask_standard_rag(question)
    elif mode_key == "GraphRAG":
        return pipeline.ask_graphrag(question)
    else:
        return pipeline.ask_hybrid(question)


# --- CACHED ANSWER GRADER (WITH RETRY) ---
@st.cache_data(show_spinner=False)
def grade_retrieved_answer(question: str, ground_truth: str, answer: str) -> str:
    if not answer or "error" in answer.lower()[:40]:
        return "FAIL"

    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    client = genai.Client(api_key=api_key)

    prompt = f"""You are a benchmark grader. Compare the Model Answer against the Ground Truth Answer for the given Question.
Ignore minor wording differences, spacing (e.g., SmartCamera vs Smart Camera), currency decimals ($2,050,000.00 vs $2,050,000), extra caveats, or formatting.

Respond with ONLY ONE WORD:
- PASS: All key facts, entities, exclusions, and numbers from the Ground Truth are accurately present.
- PARTIAL: The main answer, core entities, or primary total is correct, BUT some secondary detail, individual breakdown, or exclusion is missing or inaccurate.
- FAIL: The core answer is wrong, completely off-topic, or claims the information cannot be found.

Question: {question}
Ground Truth: {ground_truth}
Model Answer: {answer}

Verdict (PASS, PARTIAL, or FAIL):"""

    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
            verdict = (resp.text or "").strip().upper()
            if "PASS" in verdict:
                return "PASS"
            elif "PARTIAL" in verdict:
                return "PARTIAL"
            return "FAIL"
        except Exception as e:
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
            else:
                st.warning(f"Grader error: {e}")
                return "PARTIAL"


# --- HELPER TO BUILD VISUAL PIPELINE DIAGRAM ---
def build_pipeline_diagram(mode_key: str, res: dict) -> str:
    route = res.get("route")
    repairs = res.get("repairs", 0) or 0

    steps = ['<div class="pipe-node">User Question</div>']

    if mode_key == "Hybrid RAG":
        steps.append('<div class="pipe-node-active">Query Router (Gemini)</div>')
        active_branch = "STANDARD_RAG" if route == "STANDARD_RAG" else "GRAPHRAG"
    elif mode_key == "Standard RAG":
        active_branch = "STANDARD_RAG"
    else:
        active_branch = "GRAPHRAG"

    if active_branch == "STANDARD_RAG":
        steps.append('<div class="pipe-node-active">FAISS (Vector) + BM25 (Keyword)</div>')
        steps.append('<div class="pipe-node-active">RRF Fusion & Cross-Encoder Reranker</div>')
    else:
        steps.append('<div class="pipe-node-active">Text-to-Cypher (Gemini)</div>')
        if repairs > 0:
            steps.append(f'<div class="pipe-node-heal">Self-Healing Loop ({repairs}x Repaired)</div>')
        steps.append('<div class="pipe-node-active">Neo4j Knowledge Graph</div>')

    steps.append('<div class="pipe-node">Gemini Answer Synthesis</div>')
    steps.append('<div class="pipe-node-active">Final Answer</div>')

    arrow = '<span class="pipe-arrow">→</span>'
    return f'<div class="pipe-container">{arrow.join(steps)}</div>'


# --- HELPER TO RENDER RESULT CARDS ---
def render_result_card(title: str, mode_key: str, res: dict, question: str, ground_truth: str):
    answer_text = res.get("answer", "No answer returned.")
    verdict = grade_retrieved_answer(question, ground_truth, answer_text)

    if verdict == "PASS":
        verdict_badge = '<span class="verdict-pass">✓ Correct</span>'
    elif verdict == "PARTIAL":
        verdict_badge = '<span class="verdict-partial">◐ Partial</span>'
    else:
        verdict_badge = '<span class="verdict-fail">✕ Incorrect</span>'

    st.markdown(f'<div class="card-title">{title}{verdict_badge}</div>', unsafe_allow_html=True)

    # Routing & Self-Healing Badges
    badges_html = ""
    route = res.get("route")
    if route == "STANDARD_RAG":
        badges_html += '<span class="badge-std">Routed → Standard RAG</span>'
    elif route == "GRAPHRAG":
        badges_html += '<span class="badge-graph">Routed → GraphRAG</span>'

    repairs = res.get("repairs", 0) or 0
    if repairs > 0:
        badges_html += f'<span class="badge-heal">Self-Healed ({repairs}x)</span>'

    if badges_html:
        st.markdown(badges_html, unsafe_allow_html=True)

    # Answer
    st.markdown(answer_text)

    # Collapsible 1: View Pipeline Diagram
    with st.expander("View Pipeline"):
        st.markdown(build_pipeline_diagram(mode_key, res), unsafe_allow_html=True)

    # Collapsible 2: Generated Cypher Query (if GraphRAG / Hybrid-GraphRAG)
    if res.get("cypher"):
        with st.expander("View Generated Cypher Query"):
            st.code(res["cypher"], language="cypher")

    # Collapsible 3: Retrieved Sources
    if res.get("sources"):
        with st.expander("View Retrieved Sources"):
            for idx, src in enumerate(res["sources"], start=1):
                if isinstance(src, dict):
                    filename = html.escape(str(src.get("source", "Unknown")))
                    score = src.get("score", "")
                    snippet = html.escape(str(src.get("text", "")))
                    st.markdown(
                        f'<div class="source-box"><strong>{idx}. {filename}</strong> (Score: {score})<br>{snippet}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="source-box"><strong>{idx}.</strong> {html.escape(str(src))}</div>',
                        unsafe_allow_html=True,
                    )


# --- HERO HEADER WITH LOGO ---
logo_path = os.path.join(os.path.dirname(__file__), "voltedge_logo.png")

col_logo, col_title = st.columns([1, 6], vertical_alignment="center")
with col_logo:
    if os.path.exists(logo_path):
        st.image(logo_path, width=105)
with col_title:
    st.markdown(
        '<div class="hero-title">VoltEdge Supply-Chain Ripple-Effect Analyzer</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="hero-sub">Standard RAG vs. GraphRAG vs. Hybrid RAG (Query Router + Self-Healing Cypher)</div>',
        unsafe_allow_html=True,
    )

st.markdown('<hr class="tight-divider">', unsafe_allow_html=True)

# --- STATE MANAGEMENT ---
if "run_active" not in st.session_state:
    st.session_state.run_active = False


def reset_run():
    """Clear active results whenever a dropdown changes or Stop and Reset is clicked."""
    st.session_state.run_active = False


def trigger_run():
    """Only run the pipeline when Run Analysis is explicitly clicked."""
    st.session_state.run_active = True


# --- MAIN CONTROLS ---
st.markdown(
    '<div class="section-label">Ask a supply-chain question about VoltEdge Electronics:</div>',
    unsafe_allow_html=True,
)

# 1. Pipeline Mode Dropdown
mode = st.selectbox(
    "Select Pipeline Mode",
    [
        "Standard RAG (Vector + Keyword)",
        "GraphRAG (Neo4j + Self-Healing)",
        "Hybrid RAG (Router + Self-Healing)",
        "Compare All 3 Side-by-Side",
    ],
    index=0,
    on_change=reset_run,
)

# 2. All 13 Sample Benchmark Questions (Q01–Q10, then T01–T03)
sample_questions = {
    "Q01 — EuroChip Shipping Port (Single-Hop)": {
        "question": "Which port does EuroChip GmbH ship through?",
        "ground_truth": "Port of Rotterdam, Netherlands.",
    },
    "Q02 — Apex Plastics Route (Single-Hop)": {
        "question": "What route is used by Apex Plastics, and does it involve an ocean port?",
        "ground_truth": "US Ground Freight via Chicago, IL; no ocean port.",
    },
    "Q03 — X-90 Optical Sensor Sourcing Status (Single-Hop)": {
        "question": "What sourcing status applies to the X-90 Optical Sensor supplied by EuroChip GmbH?",
        "ground_truth": "Single-source; no approved backup supplier.",
    },
    "Q04 — ThermoSense Ultra Components (Single-Hop)": {
        "question": "Which components are used in the ThermoSense Ultra?",
        "ground_truth": "Thermal Core Chip, Wi-Fi 6 Module, and Weatherproof Casing.",
    },
    "Q05 — VaultLock X Power & Battery Status (Single-Hop)": {
        "question": "What are the power architecture and battery status of VaultLock X?",
        "ground_truth": "Hardwired AC/DC model; it does not use a Li-Ion Battery Pack and has no battery.",
    },
    "Q06 — HomeGuard Inc. PO Value & Deadline (Single-Hop)": {
        "question": "What are HomeGuard Inc.’s purchase order value and deadline?",
        "ground_truth": "$1,200,000; Q3 2026.",
    },
    "Q07 — EcoBuild Homes Order EB-210 (Single-Hop)": {
        "question": "Which products are included in EcoBuild Homes order EB-210?",
        "ground_truth": "ThermoSense Ultra and HubCore Mini.",
    },
    "Q08 — Li-Ion Battery Pack Backup Supplier (Single-Hop)": {
        "question": "Who is the approved backup supplier for the Li-Ion Battery Pack?",
        "ground_truth": "KoreaVolt Ltd.",
    },
    "Q09 — KoreaVolt Shipping Port (Single-Hop)": {
        "question": "Which port does KoreaVolt Ltd ship through?",
        "ground_truth": "Port of Busan, South Korea.",
    },
    "Q10 — RetailMart Tier, Value & Deadline (Single-Hop)": {
        "question": "Is RetailMart a VIP client, and what are its order value and deadline?",
        "ground_truth": "No. RetailMart is a Standard Client (Non-VIP); $400,000, Q4 2026.",
    },
    "T01 — Port of Rotterdam Strike (Multi-Hop Trap)": {
        "question": "If the Port of Rotterdam is struck and its routed supplier shipments are delayed, which products are delayed, which VIP Q3 clients are at risk (with values), who is excluded, and what is total VIP Q3 revenue at risk?",
        "ground_truth": "Delayed products: Smart Camera Pro and VaultLock X. At-risk VIP Q3 clients: HomeGuard Inc. ($1,200,000) and SafeLiving Corp ($850,000). RetailMart ($400,000, Standard Client, Q4 2026) is excluded. Total VIP Q3 revenue at risk: $2,050,000.",
    },
    "T02 — Shenzhen MicroTech Bankruptcy (Multi-Hop Trap)": {
        "question": "If Shenzhen MicroTech becomes unavailable, which products are completely halted for lack of backup, which product is safe/mitigated by an approved backup, and which product is unaffected because it has no Shenzhen MicroTech part?",
        "ground_truth": "Completely halted (no backup for Wi-Fi 6 Module): ThermoSense Ultra and HubCore Mini. Safe/mitigated via KoreaVolt Ltd backup for Li-Ion Battery Pack: Smart Camera Pro. Unaffected: VaultLock X (hardwired; no Shenzhen MicroTech parts).",
    },
    "T03 — Highest-Risk Component Revenue (Multi-Hop Trap)": {
        "question": "Excluding Weatherproof Casing, which single component creates the highest revenue at risk, in which products, and what is the total?",
        "ground_truth": "X-90 Optical Sensor — $2,450,000 across Smart Camera Pro ($1,200,000 + $400,000) and VaultLock X ($850,000).",
    },
}

selected_sample = st.selectbox(
    "Sample Benchmark Questions",
    list(sample_questions.keys()),
    index=0,
    on_change=reset_run,
)

q_text = sample_questions[selected_sample]["question"]
gt_text = sample_questions[selected_sample]["ground_truth"]

# Display Selected Question (Bold Pink) + Ground Truth (Bold White)
st.markdown(
    f"""
    <div class="selected-q-block">
        <div class="selected-q-text">{html.escape(q_text)}</div>
        <div class="ground-truth-text">
            <span class="ground-truth-label">Ground Truth:</span>{html.escape(gt_text)}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- ACTION BUTTONS + LIVE STATUS ---
btn_col1, btn_col2, status_col = st.columns([1.3, 1.1, 3.6])
with btn_col1:
    st.button("⚡ Run Analysis", type="primary", on_click=trigger_run)
with btn_col2:
    st.button("⏹ Stop and Reset", type="secondary", on_click=reset_run)
with status_col:
    status_placeholder = st.empty()

# --- EXECUTION ---
if st.session_state.run_active:
    status_placeholder.markdown(
        '<div class="running-status">⏳ Running Analysis...</div>',
        unsafe_allow_html=True,
    )
    if mode == "Compare All 3 Side-by-Side":
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.spinner("Running Standard RAG..."):
                res_std = run_cached_query("Standard RAG", q_text)
            render_result_card("Standard RAG", "Standard RAG", res_std, q_text, gt_text)
        with c2:
            with st.spinner("Running GraphRAG..."):
                res_graph = run_cached_query("GraphRAG", q_text)
            render_result_card("GraphRAG", "GraphRAG", res_graph, q_text, gt_text)
        with c3:
            with st.spinner("Running Hybrid RAG..."):
                res_hyb = run_cached_query("Hybrid RAG", q_text)
            render_result_card("Hybrid RAG", "Hybrid RAG", res_hyb, q_text, gt_text)
    else:
        key_map = {
            "Standard RAG (Vector + Keyword)": "Standard RAG",
            "GraphRAG (Neo4j + Self-Healing)": "GraphRAG",
            "Hybrid RAG (Router + Self-Healing)": "Hybrid RAG",
        }
        mode_key = key_map[mode]
        with st.spinner(f"Running {mode}..."):
            res = run_cached_query(mode_key, q_text)
        render_result_card(mode, mode_key, res, q_text, gt_text)

    status_placeholder.empty()

# --- FOOTER ---
st.markdown(
    '<div class="footer">Built by <b>Flying Higher AI</b></div>',
    unsafe_allow_html=True,
)

import os
import html
import streamlit as st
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
    /* Hide sidebar completely */
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }

    .stApp {
        background-color: #0a0813;
        color: #FFFFFF;
    }

    /* Primary Button (#cf3a85 -> hover #921051) */
    .stButton > button[kind="primary"] {
        background-color: #cf3a85;
        color: #FFFFFF;
        border: none;
        font-weight: 600;
        padding: 0.5rem 1.4rem;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #921051;
        color: #FFFFFF;
    }

    /* Hero Title (#5: Solid Main Focus Pink, no gradient) */
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #cf3a85;
        margin-bottom: 0.25rem;
        line-height: 1.2;
    }

    /* Hero Subtitle (#6: White, bold, slightly bigger) */
    .hero-sub {
        color: #FFFFFF;
        font-weight: 700;
        font-size: 1.15rem;
        margin-bottom: 0.8rem;
    }

    /* Main Question Section Label (#4: Bigger, white, bold) */
    .section-label {
        font-size: 1.3rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-top: 0.5rem;
        margin-bottom: 0.75rem;
    }

    /* Make selectbox labels white & readable */
    div[data-testid="stSelectbox"] label,
    div[data-testid="stTextArea"] label {
        color: #FFFFFF !important;
        font-weight: 600 !important;
        font-size: 0.98rem !important;
    }

    /* Fix Text Area (#3: Dark readable text inside white box) */
    div[data-testid="stTextArea"] textarea {
        background-color: #FFFFFF !important;
        color: #0a0813 !important;
        -webkit-text-fill-color: #0a0813 !important;
        font-size: 1rem !important;
        font-weight: 500 !important;
        border-radius: 8px !important;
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

    /* Result Card */
    .card-box {
        background-color: #141024;
        border: 1px solid #921051;
        border-radius: 12px;
        padding: 1.2rem;
        margin-top: 1rem;
        margin-bottom: 1rem;
    }
    .card-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #cf3a85;
        margin-bottom: 0.5rem;
    }

    /* Retrieved Sources Box (#8: Dark text when opened) */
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

    /* Footer (#7: Clean, Built by Flying Higher AI only) */
    .footer {
        text-align: center;
        color: #808080;
        font-size: 0.9rem;
        margin-top: 2.5rem;
        padding-top: 1rem;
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


# --- CACHED QUERY EXECUTION (Fixed Hybrid RAG method name) ---
@st.cache_data(show_spinner=False)
def run_cached_query(mode_key: str, question: str):
    if mode_key == "Standard RAG":
        return pipeline.ask_standard_rag(question)
    elif mode_key == "GraphRAG":
        return pipeline.ask_graphrag(question)
    else:
        return pipeline.ask_hybrid(question)


# --- HELPER TO BUILD VISUAL PIPELINE DIAGRAM ---
def build_pipeline_diagram(mode_key: str, res: dict) -> str:
    route = res.get("route")
    repairs = res.get("repairs", 0) or 0

    steps = [('<div class="pipe-node">User Question</div>', False)]

    if mode_key == "Hybrid RAG":
        steps.append(('<div class="pipe-node-active">Query Router (Gemini)</div>', False))
        active_branch = "STANDARD_RAG" if route == "STANDARD_RAG" else "GRAPHRAG"
    elif mode_key == "Standard RAG":
        active_branch = "STANDARD_RAG"
    else:
        active_branch = "GRAPHRAG"

    if active_branch == "STANDARD_RAG":
        steps.append(('<div class="pipe-node-active">FAISS (Vector) + BM25 (Keyword)</div>', False))
        steps.append(('<div class="pipe-node-active">RRF Fusion & Cross-Encoder Reranker</div>', False))
    else:
        steps.append(('<div class="pipe-node-active">Text-to-Cypher (Gemini)</div>', False))
        if repairs > 0:
            steps.append((f'<div class="pipe-node-heal">Self-Healing Loop ({repairs}x Repaired)</div>', False))
        steps.append(('<div class="pipe-node-active">Neo4j Knowledge Graph</div>', False))

    steps.append(('<div class="pipe-node">Gemini Answer Synthesis</div>', False))
    steps.append(('<div class="pipe-node-active">Final Answer</div>', False))

    arrow = '<span class="pipe-arrow">→</span>'
    diagram_html = f'<div class="pipe-container">{arrow.join(s[0] for s in steps)}</div>'
    return diagram_html


# --- HELPER TO RENDER RESULT CARDS ---
def render_result_card(title: str, mode_key: str, res: dict):
    st.markdown('<div class="card-box">', unsafe_allow_html=True)
    st.markdown(f'<div class="card-title">{title}</div>', unsafe_allow_html=True)

    # Badges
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
    st.markdown(res.get("answer", "No answer returned."))

    # Collapsible 1: View Pipeline Diagram
    with st.expander("View Pipeline"):
        st.markdown(build_pipeline_diagram(mode_key, res), unsafe_allow_html=True)

    # Collapsible 2: Generated Cypher Query (if GraphRAG / Hybrid-GraphRAG)
    if res.get("cypher"):
        with st.expander("View Generated Cypher Query"):
            st.code(res["cypher"], language="cypher")

    # Collapsible 3: Retrieved Sources (#8: Dark text on light card)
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

    st.markdown("</div>", unsafe_allow_html=True)


# --- HERO HEADER WITH LOGO ---
logo_path = os.path.join(os.path.dirname(__file__), "voltedge_logo.png")

col_logo, col_title = st.columns([1, 5], vertical_alignment="center")
with col_logo:
    if os.path.exists(logo_path):
        st.image(logo_path, width=120)
with col_title:
    st.markdown(
        '<div class="hero-title">VoltEdge Supply-Chain Ripple-Effect Analyzer</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="hero-sub">Standard RAG vs. GraphRAG vs. Hybrid RAG (Query Router + Self-Healing Cypher)</div>',
        unsafe_allow_html=True,
    )

st.divider()

# --- MAIN CONTROLS (No Sidebar) ---
st.markdown(
    '<div class="section-label">Ask a supply-chain question about VoltEdge Electronics:</div>',
    unsafe_allow_html=True,
)

# 1. Pipeline Mode Dropdown
mode = st.selectbox(
    "Select Pipeline Mode",
    [
        "Compare All 3 Side-by-Side",
        "Hybrid RAG (Router + Self-Healing)",
        "Standard RAG (Vector + Keyword)",
        "GraphRAG (Neo4j + Self-Healing)",
    ],
    index=0,
)

# 2. Sample Benchmark Questions Dropdown (above textbox, no Custom option)
sample_questions = {
    "Multi-Hop Trap 1 (Rotterdam Strike)": "If a labor strike shuts down the Port of Rotterdam, which VIP clients with Q3 deadlines are at risk and what is the total revenue at risk?",
    "Multi-Hop Trap 2 (Shenzhen Bankruptcy)": "If Shenzhen MicroTech goes bankrupt, which components are affected, do they have backup suppliers, and which products are impacted?",
    "Multi-Hop Trap 3 (Highest-Risk Component)": "Which single component creates the highest total revenue at risk across all active orders, and what is that dollar amount?",
    "Single-Hop Factual (Backup Supplier)": "Who is the backup supplier for the Li-Ion Battery Pack?",
    "Single-Hop Factual (VaultLock X)": "Does the VaultLock X require a battery?",
}

selected_sample = st.selectbox(
    "Sample Benchmark Questions",
    list(sample_questions.keys()),
    index=0,
)

# 3. Question Text Box (auto-populates with selected question, dark readable text)
q_text = st.text_area(
    "Selected Question",
    value=sample_questions[selected_sample],
    key=f"question_box_{selected_sample}",
    height=90,
    label_visibility="collapsed",
)

run_btn = st.button("⚡ Run Analysis", type="primary")

# --- EXECUTION ---
if run_btn and q_text.strip():
    if mode == "Compare All 3 Side-by-Side":
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.spinner("Running Standard RAG..."):
                res_std = run_cached_query("Standard RAG", q_text)
            render_result_card("1️⃣ Standard RAG", "Standard RAG", res_std)
        with c2:
            with st.spinner("Running GraphRAG..."):
                res_graph = run_cached_query("GraphRAG", q_text)
            render_result_card("2️⃣ GraphRAG", "GraphRAG", res_graph)
        with c3:
            with st.spinner("Running Hybrid RAG..."):
                res_hyb = run_cached_query("Hybrid RAG", q_text)
            render_result_card("3️⃣ Hybrid RAG", "Hybrid RAG", res_hyb)
    else:
        key_map = {
            "Standard RAG (Vector + Keyword)": "Standard RAG",
            "GraphRAG (Neo4j + Self-Healing)": "GraphRAG",
            "Hybrid RAG (Router + Self-Healing)": "Hybrid RAG",
        }
        mode_key = key_map[mode]
        with st.spinner(f"Running {mode}..."):
            res = run_cached_query(mode_key, q_text)
        render_result_card(mode, mode_key, res)
elif run_btn:
    st.warning("Please select or enter a question first.")

# --- FOOTER ---
st.markdown(
    '<div class="footer">Built by <b>Flying Higher AI</b></div>',
    unsafe_allow_html=True,
)

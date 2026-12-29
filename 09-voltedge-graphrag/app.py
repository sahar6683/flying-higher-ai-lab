import os
import streamlit as st
from rag_pipeline import VoltEdgeRAGPipeline

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="VoltEdge Hybrid RAG & GraphRAG Demo",
    page_icon="⚡",
    layout="wide",
)

# --- CUSTOM BRANDING CSS (Exact Palette) ---
st.markdown(
    """
    <style>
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
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #921051;
        color: #FFFFFF;
    }
    .hero-title {
        font-size: 2.1rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FFFFFF 0%, #cf3a85 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .hero-sub {
        color: #808080;
        font-size: 1rem;
        margin-bottom: 1rem;
    }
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
        margin-bottom: 6px;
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
        margin-bottom: 6px;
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
        margin-bottom: 6px;
    }
    .card-box {
        background-color: #141024;
        border: 1px solid #921051;
        border-radius: 12px;
        padding: 1.1rem;
        margin-bottom: 1rem;
    }
    .card-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-bottom: 0.5rem;
    }
    .footer {
        text-align: center;
        color: #808080;
        font-size: 0.85rem;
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


# --- CACHED QUERY EXECUTION ---
@st.cache_data(show_spinner=False)
def run_cached_query(mode_key: str, question: str):
    if mode_key == "Standard RAG":
        return pipeline.ask_standard_rag(question)
    elif mode_key == "GraphRAG":
        return pipeline.ask_graphrag(question)
    else:
        return pipeline.ask_hybrid_rag(question)


# --- HELPER TO RENDER RESULT CARDS ---
def render_result_card(title: str, res: dict):
    st.markdown('<div class="card-box">', unsafe_allow_html=True)
    st.markdown(f'<div class="card-title">{title}</div>', unsafe_allow_html=True)

    # Badges
    badges_html = ""
    route = res.get("route")
    if route == "STANDARD_RAG":
        badges_html += '<span class="badge-std">Routed → Standard RAG</span>'
    elif route == "GRAPHRAG":
        badges_html += '<span class="badge-graph">Routed → GraphRAG</span>'

    repairs = res.get("repairs", res.get("repair_count", 0))
    if repairs and repairs > 0:
        badges_html += f'<span class="badge-heal">Self-Healed ({repairs}x)</span>'

    if badges_html:
        st.markdown(badges_html, unsafe_allow_html=True)

    # Answer
    st.markdown(res.get("answer", "No answer returned."))

    # Expanders for transparency
    if res.get("cypher"):
        with st.expander("View Generated Cypher Query"):
            st.code(res["cypher"], language="cypher")

    if res.get("sources"):
        with st.expander("View Retrieved Sources"):
            for src in res["sources"]:
                st.markdown(f"- `{src}`")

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

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("⚙️ Demo Controls")
    mode = st.radio(
        "Select Pipeline Mode",
        [
            "Compare All 3 Side-by-Side",
            "Hybrid RAG (Router + Self-Healing)",
            "Standard RAG (Vector + Keyword)",
            "GraphRAG (Neo4j + Self-Healing)",
        ],
        index=0,
    )

    st.markdown("---")
    st.subheader("🧪 Sample Benchmark Questions")
    sample_questions = {
        "Multi-Hop Trap 1 (Rotterdam Strike)": "If a labor strike shuts down the Port of Rotterdam, which VIP clients with Q3 deadlines are at risk and what is the total revenue at risk?",
        "Multi-Hop Trap 2 (Shenzhen Bankruptcy)": "If Shenzhen MicroTech goes bankrupt, which components are affected, do they have backup suppliers, and which products are impacted?",
        "Multi-Hop Trap 3 (Highest-Risk Component)": "Which single component creates the highest total revenue at risk across all active orders, and what is that dollar amount?",
        "Single-Hop Factual (Backup Supplier)": "Who is the backup supplier for the Li-Ion Battery Pack?",
        "Single-Hop Factual (VaultLock X)": "Does the VaultLock X require a battery?",
    }

    selected_sample = st.selectbox(
        "Pick a test question:",
        ["Custom question..."] + list(sample_questions.keys()),
    )

# --- QUESTION INPUT ---
default_q = sample_questions.get(selected_sample, "")
q_text = st.text_area(
    "Ask a supply-chain question about VoltEdge Electronics:",
    value=default_q,
    height=90,
    placeholder="e.g., If the Port of Rotterdam shuts down, what is our total Q3 VIP revenue at risk?",
)

run_btn = st.button("⚡ Run Analysis", type="primary")

# --- EXECUTION ---
if run_btn and q_text.strip():
    if mode == "Compare All 3 Side-by-Side":
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.spinner("Running Standard RAG..."):
                res_std = run_cached_query("Standard RAG", q_text)
            render_result_card("1️⃣ Standard RAG", res_std)
        with c2:
            with st.spinner("Running GraphRAG..."):
                res_graph = run_cached_query("GraphRAG", q_text)
            render_result_card("2️⃣ GraphRAG", res_graph)
        with c3:
            with st.spinner("Running Hybrid RAG..."):
                res_hyb = run_cached_query("Hybrid RAG", q_text)
            render_result_card("3️⃣ Hybrid RAG", res_hyb)
    else:
        key_map = {
            "Standard RAG (Vector + Keyword)": "Standard RAG",
            "GraphRAG (Neo4j + Self-Healing)": "GraphRAG",
            "Hybrid RAG (Router + Self-Healing)": "Hybrid RAG",
        }
        with st.spinner(f"Running {mode}..."):
            res = run_cached_query(key_map[mode], q_text)
        render_result_card(mode, res)
elif run_btn:
    st.warning("Please enter a question first.")

# --- FOOTER ---
st.markdown(
    '<div class="footer">Built by <b>Flying Higher AI</b> • Powered by Google Gemini, Neo4j AuraDB, FAISS & BM25</div>',
    unsafe_allow_html=True,
)

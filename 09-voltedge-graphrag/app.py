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
    }
    .card-box {
        background-color: #141024;
        border: 1px solid #921051;
        border-radius: 12px;
        padding: 1.1rem;
        margin-bottom: 1rem;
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

# --- 13 BENCHMARK QUESTIONS ---
BENCHMARK_QUESTIONS = [
    # 10 Single-Hop (Standard RAG-Friendly)
    {
        "id": "Q01",
        "type": "Single-Hop",
        "question": "Which port does EuroChip GmbH ship through?",
        "ground_truth": "Port of Rotterdam, Netherlands.",
    },
    {
        "id": "Q02",
        "type": "Single-Hop",
        "question": "What route is used by Apex Plastics, and does it involve an ocean port?",
        "ground_truth": "US Ground Freight via Chicago, IL; no ocean port.",
    },
    {
        "id": "Q03",
        "type": "Single-Hop",
        "question": "What sourcing status applies to the X-90 Optical Sensor supplied by EuroChip GmbH?",
        "ground_truth": "Single-source; no approved backup supplier.",
    },
    {
        "id": "Q04",
        "type": "Single-Hop",
        "question": "Which components are used in the ThermoSense Ultra?",
        "ground_truth": "Thermal Core Chip, Wi-Fi 6 Module, and Weatherproof Casing.",
    },
    {
        "id": "Q05",
        "type": "Single-Hop",
        "question": "What are the power architecture and battery status of VaultLock X?",
        "ground_truth": "Hardwired AC/DC model; it does not use a Li-Ion Battery Pack and has no battery.",
    },
    {
        "id": "Q06",
        "type": "Single-Hop",
        "question": "What are HomeGuard Inc.’s purchase order value and deadline?",
        "ground_truth": "$1,200,000; Q3 2026.",
    },
    {
        "id": "Q07",
        "type": "Single-Hop",
        "question": "Which products are included in EcoBuild Homes order EB-210?",
        "ground_truth": "ThermoSense Ultra and HubCore Mini.",
    },
    {
        "id": "Q08",
        "type": "Single-Hop",
        "question": "Who is the approved backup supplier for the Li-Ion Battery Pack?",
        "ground_truth": "KoreaVolt Ltd.",
    },
    {
        "id": "Q09",
        "type": "Single-Hop",
        "question": "Which port does KoreaVolt Ltd ship through?",
        "ground_truth": "Port of Busan, South Korea.",
    },
    {
        "id": "Q10",
        "type": "Single-Hop",
        "question": "Is RetailMart a VIP client, and what are its order value and deadline?",
        "ground_truth": "No. RetailMart is a Standard Client (Non-VIP); $400,000, Q4 2026.",
    },
    # 3 Multi-Hop Traps
    {
        "id": "T01",
        "type": "Multi-Hop Trap",
        "question": "If the Port of Rotterdam is struck and its routed supplier shipments are delayed, which products are delayed, which VIP Q3 clients are at risk (with values), who is excluded, and what is total VIP Q3 revenue at risk?",
        "ground_truth": "Delayed products: Smart Camera Pro and VaultLock X. At-risk VIP Q3 clients: HomeGuard Inc. ($1,200,000) and SafeLiving Corp ($850,000). RetailMart ($400,000, Standard Client, Q4 2026) is excluded. Total VIP Q3 revenue at risk: $2,050,000.",
    },
    {
        "id": "T02",
        "type": "Multi-Hop Trap",
        "question": "If Shenzhen MicroTech becomes unavailable, which products are completely halted for lack of backup, which product is safe/mitigated by an approved backup, and which product is unaffected because it has no Shenzhen MicroTech part?",
        "ground_truth": "Completely halted (no backup for Wi-Fi 6 Module): ThermoSense Ultra and HubCore Mini. Safe/mitigated via KoreaVolt Ltd backup for Li-Ion Battery Pack: Smart Camera Pro. Unaffected: VaultLock X (hardwired; no Shenzhen MicroTech parts).",
    },
    {
        "id": "T03",
        "type": "Multi-Hop Trap",
        "question": "Excluding Weatherproof Casing, which single component creates the highest revenue at risk, in which products, and what is the total?",
        "ground_truth": "X-90 Optical Sensor — $2,450,000 across Smart Camera Pro ($1,200,000 + $400,000) and VaultLock X ($850,000).",
    },
]


# --- CACHED PIPELINE LOADER ---
@st.cache_resource(show_spinner="Initializing VoltEdge Vector Index & Neo4j Knowledge Graph...")
def load_pipeline() -> VoltEdgeRAGPipeline:
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    return VoltEdgeRAGPipeline(
        data_dir=data_dir,
        gemini_api_key=st.secrets["GEMINI_API_KEY"],
        neo4j_uri=st.secrets["NEO4J_URI"],
        neo4j_username=st.secrets.get("NEO4J_USERNAME", "neo4j"),
        neo4j_password=st.secrets["NEO4J_PASSWORD"],
    )


# --- CACHED QUERY RUNNER (Saves API quota on repeat clicks) ---
@st.cache_data(show_spinner=False)
def run_cached_query(mode: str, question: str):
    pipeline = load_pipeline()
    if mode == "Standard RAG":
        return pipeline.ask_standard_rag(question)
    elif mode == "GraphRAG":
        return pipeline.ask_graphrag(question)
    else:
        return pipeline.ask_hybrid(question)


def render_result_card(title: str, res: dict):
    st.markdown(f"### {title}")

    # Badges for Hybrid Route & Self-Healing
    badges_html = ""
    if "route" in res:
        if res["route"] == "STANDARD_RAG":
            badges_html += '<span class="badge-std">🔀 Routed → Standard RAG</span> '
        else:
            badges_html += '<span class="badge-graph">🔀 Routed → GraphRAG</span> '
    if res.get("repairs", 0) > 0:
        badges_html += f'<span class="badge-heal">🛠️ Self-Healed ({res["repairs"]}x)</span>'

    if badges_html:
        st.markdown(badges_html, unsafe_allow_html=True)
        st.write("")

    # Main Answer
    st.markdown(f'<div class="card-box">{res["answer"]}</div>', unsafe_allow_html=True)

    # Expandable Technical Trace
    if "cypher" in res:
        with st.expander("🔍 View Generated Cypher Query"):
            st.code(res["cypher"], language="cypher")

    if res.get("repair_log"):
        with st.expander(f"🛠️ Self-Healing Repair Log ({len(res['repair_log'])} repair(s))"):
            for item in res["repair_log"]:
                st.markdown(f"**Attempt {item['attempt']} Failed Cypher:**")
                st.code(item["failed_cypher"], language="cypher")
                st.error(item["error"])

    if "sources" in res:
        with st.expander("📄 View Retrieved Document Sources"):
            for src in res["sources"]:
                st.markdown(f"**{src['source']}** *(rerank score: {src['score']})*")
                st.caption(src["text"][:300] + "...")


# --- HEADER ---
st.markdown('<div class="hero-title">⚡ VoltEdge Supply-Chain Ripple-Effect Analyzer</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-sub">Interactive Benchmark: Standard RAG (Vector + Keyword Search) vs. Neo4j GraphRAG vs. Hybrid Query Router with Self-Healing Cypher</div>',
    unsafe_allow_html=True,
)

# --- CONTROLS ---
col_q, col_m = st.columns([3, 1.3])

with col_q:
    options = [f"[{q['id']} • {q['type']}] {q['question']}" for q in BENCHMARK_QUESTIONS]
    selected_label = st.selectbox("Select a Benchmark Question (13 Total):", options, index=10)
    selected_q = BENCHMARK_QUESTIONS[options.index(selected_label)]

with col_m:
    mode = st.selectbox(
        "Execution Mode:",
        [
            "Compare All 3 Side-by-Side",
            "Hybrid RAG (Router + Self-Healing)",
            "Standard RAG (Vector + Keyword)",
            "GraphRAG (Neo4j + Self-Healing)",
        ],
    )

show_gt = st.checkbox("Show Ground Truth Answer for comparison", value=True)

if show_gt:
    st.info(f"**Ground Truth ({selected_q['id']}):** {selected_q['ground_truth']}")

run_btn = st.button("🚀 Run Analysis", type="primary", use_container_width=True)

# --- EXECUTION ---
if run_btn:
    q_text = selected_q["question"]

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

# --- FOOTER ---
st.markdown(
    '<div class="footer">Built by <b>Flying Higher AI</b> • Powered by Google Gemini, Neo4j AuraDB, FAISS & BM25</div>',
    unsafe_allow_html=True,
)

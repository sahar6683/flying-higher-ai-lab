import os
import re
import json
import time
from typing import Dict, Any, List

import numpy as np
import faiss
from pypdf import PdfReader
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from neo4j import GraphDatabase
from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"

GRAPH_SCHEMA = """
Node labels and properties:
- (:Port {name})
- (:Shipment {id})
- (:Supplier {name})
- (:Component {name})
- (:Product {name})
- (:Client {name, tier})                      // tier is 'VIP' or 'Standard'
- (:Order {order_id, total_value, deadline})  // total_value is numeric dollars, deadline e.g. 'Q3' or 'Q4'

Relationships (EXACT spelling & directions — do NOT invent any others):
- (:Shipment)-[:ROUTES_THROUGH]->(:Port)
- (:Shipment)-[:FROM_SUPPLIER]->(:Supplier)
- (:Supplier)-[:SUPPLIES {role}]->(:Component) // role is 'primary' or 'backup'
- (:Product)-[:REQUIRES]->(:Component)
- (:Client)-[:PLACED]->(:Order)
- (:Order)-[:INCLUDES]->(:Product)
"""

ROUTER_PROMPT = """
You are a Query Router for VoltEdge Electronics' supply-chain assistant.
Decide which retrieval pipeline should answer the user's question:

- Choose "STANDARD_RAG" for:
  * Single-hop factual lookups (e.g., which port a supplier uses, what components are in one product, one client's order value/deadline, who is a backup supplier for one component).
  * Unstructured prose details, contract wording (e.g., "sole-source"), shipping mode details (e.g., "ground freight / no ocean port"), or negative facts (e.g., "no battery / hardwired").

- Choose "GRAPHRAG" for:
  * Multi-hop ripple-effect or impact analysis (e.g., "If Port X shuts down...", "If Supplier Y goes bankrupt...").
  * Cross-document aggregations or rankings (e.g., "total revenue at risk across VIP Q3 clients", "which single component creates the highest revenue at risk").

Question: __QUESTION__

Respond with ONLY one word: STANDARD_RAG or GRAPHRAG
"""

CYPHER_PROMPT = """
You are an expert Neo4j Cypher developer for VoltEdge Electronics.
Convert the user's question into a single, valid, read-only Cypher query using ONLY the schema below.

Schema:
__SCHEMA__

Rules:
- Return ONLY the raw Cypher query (no markdown fences, no explanation).
- NEVER invent relationship types or property keys not listed in the schema.
- All (:Order) nodes in the database are active orders. Do NOT filter by status.
- ONLY include (:Port), (:Shipment), or (:Supplier) in your MATCH if the question specifically mentions a port, shipment, or supplier.
- When the question mentions a Port, trace via:
  (:Port)<-[:ROUTES_THROUGH]-(:Shipment)-[:FROM_SUPPLIER]->(:Supplier)-[:SUPPLIES]->(:Component)
- Use case-insensitive CONTAINS for port names or deadlines (e.g., toLower(p.name) CONTAINS 'rotterdam', toUpper(o.deadline) CONTAINS 'Q3').
- When summing order values (o.total_value), always deduplicate orders first (e.g., WITH ..., collect(DISTINCT o) AS orders) so an order with multiple products is never double-counted.

CRITICAL QUERY PATTERNS (follow these when applicable):
1. Excluded / filtered clients (e.g., "which VIP Q3 clients are at risk (with values), who is excluded"):
   - Do NOT filter out non-VIP or non-Q3 clients in the WHERE clause.
   - Instead, return ALL clients who ordered the affected products along with their client name, tier, order_id, deadline, total_value, and affected product names so both included and excluded clients are visible in the results.
2. Unaffected products / backup suppliers (e.g., "if Supplier X becomes unavailable... which product is unaffected"):
   - Start with `MATCH (p:Product)` and use `OPTIONAL MATCH` to find components from that supplier and any backup supplier (`role = 'backup'`).
   - That way, products with NO components from that supplier still appear in the results as unaffected.
3. Highest-risk single component across all products:
   - Use the exact path: MATCH (o:Order)-[:INCLUDES]->(p:Product)-[:REQUIRES]->(c:Component)
   - Group ONLY by component (`c.name`), NOT by `(c.name, p.name)`.
   - Collect the distinct product names (`collect(DISTINCT p.name) AS products`) and deduplicate orders (`collect(DISTINCT o) AS orders`) before summing `o.total_value`.

Question: __QUESTION__
"""

REPAIR_PROMPT = """
The following Neo4j Cypher query failed with an error.
Fix the Cypher query using ONLY the valid schema below. Return ONLY the corrected raw Cypher query (no markdown, no explanation).

Schema:
__SCHEMA__

Question: __QUESTION__

Failed Cypher:
__BAD_CYPHER__

Neo4j Error:
__ERROR_MSG__
"""

STANDARD_RAG_PROMPT = """
You are a supply-chain analyst for VoltEdge Electronics.
Answer the user's question accurately and concisely using ONLY the retrieved document excerpts below.
Cite the source filenames when helpful. If the excerpts do not contain enough information to answer completely, state what is missing.

Question: __QUESTION__

Retrieved Context:
__CONTEXT__
"""

GRAPHRAG_ANSWER_PROMPT = """
You are a supply-chain analyst for VoltEdge Electronics.
Answer the user's question clearly and concisely using ONLY the Neo4j query results below.
Include exact names, individual order values, dollar totals (formatted like $2,050,000), and clearly distinguish included vs. excluded clients or halted vs. mitigated vs. unaffected products when asked.

Question: __QUESTION__
Cypher Query Used:
__CYPHER__

Neo4j Results (JSON):
__RESULTS__
"""


def _tokenize(text: str) -> List[str]:
    return re.findall(r"\w+", text.lower())


def _clean_cypher(raw: str) -> str:
    cleaned = re.sub(r"^```(?:cypher)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, chunk_size - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size]).strip()
        if chunk:
            chunks.append(chunk)
    return chunks


class VoltEdgeRAGPipeline:
    def __init__(
        self,
        data_dir: str,
        gemini_api_key: str,
        neo4j_uri: str,
        neo4j_username: str,
        neo4j_password: str,
    ):
        self.client = genai.Client(api_key=gemini_api_key)
        self.driver = GraphDatabase.driver(
            neo4j_uri, auth=(neo4j_username, neo4j_password)
        )

        # Load models & build Standard RAG index (FAISS + BM25 + Cross-Encoder)
        self.embed_model = SentenceTransformer("BAAI/bge-small-en-v1.5")
        self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        self.chunks: List[Dict[str, Any]] = []
        self._build_vector_index(data_dir)

    def _build_vector_index(self, data_dir: str):
        pdf_files = sorted(
            [f for f in os.listdir(data_dir) if f.lower().endswith(".pdf")]
        )
        for filename in pdf_files:
            path = os.path.join(data_dir, filename)
            reader = PdfReader(path)
            full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            for idx, chunk in enumerate(_chunk_text(full_text)):
                self.chunks.append(
                    {
                        "text": chunk,
                        "source": filename,
                        "chunk_id": idx,
                    }
                )

        texts = [c["text"] for c in self.chunks]
        embeddings = self.embed_model.encode(texts, normalize_embeddings=True)
        embeddings = np.array(embeddings, dtype=np.float32)

        self.faiss_index = faiss.IndexFlatIP(embeddings.shape[1])
        self.faiss_index.add(embeddings)

        tokenized_corpus = [_tokenize(t) for t in texts]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def _call_gemini(self, prompt: str, max_retries: int = 4) -> str:
        for attempt in range(max_retries):
            try:
                resp = self.client.models.generate_content(
                    model=MODEL_NAME,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.0),
                )
                return resp.text.strip()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                time.sleep(2 ** (attempt + 1))

    # --- 1. STANDARD RAG (Vector + Keyword Search + RRF + Reranker) ---
    def ask_standard_rag(self, question: str, top_k: int = 5, candidate_k: int = 12) -> Dict[str, Any]:
        q_emb = self.embed_model.encode([question], normalize_embeddings=True)
        _, dense_ids = self.faiss_index.search(
            np.array(q_emb, dtype=np.float32), min(candidate_k, len(self.chunks))
        )
        dense_ranked = list(dense_ids[0])

        bm25_scores = self.bm25.get_scores(_tokenize(question))
        sparse_ranked = list(np.argsort(bm25_scores)[::-1][:candidate_k])

        rrf_k = 60
        rrf_scores: Dict[int, float] = {}
        for rank, idx in enumerate(dense_ranked, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (rrf_k + rank)
        for rank, idx in enumerate(sparse_ranked, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (rrf_k + rank)

        fused = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)[:candidate_k]
        pairs = [(question, self.chunks[idx]["text"]) for idx in fused]
        scores = self.reranker.predict(pairs)

        top_items = sorted(zip(fused, scores), key=lambda x: x[1], reverse=True)[:top_k]
        retrieved = [
            {
                "source": self.chunks[idx]["source"],
                "score": round(float(score), 3),
                "text": self.chunks[idx]["text"],
            }
            for idx, score in top_items
        ]

        context = "\n\n---\n\n".join(
            f"[Source: {r['source']}]\n{r['text']}" for r in retrieved
        )
        prompt = (
            STANDARD_RAG_PROMPT.replace("__QUESTION__", question).replace(
                "__CONTEXT__", context
            )
        )
        answer = self._call_gemini(prompt)

        return {
            "pipeline": "Standard RAG (Vector + Keyword Search)",
            "answer": answer,
            "sources": retrieved,
        }

    # --- 2. GRAPHRAG WITH SELF-HEALING CYPHER LOOP ---
    def ask_graphrag(self, question: str, max_repairs: int = 2) -> Dict[str, Any]:
        prompt = (
            CYPHER_PROMPT.replace("__SCHEMA__", GRAPH_SCHEMA).replace(
                "__QUESTION__", question
            )
        )
        cypher = _clean_cypher(self._call_gemini(prompt))
        repair_log: List[Dict[str, str]] = []

                for attempt in range(max_repairs + 1):
            try:
                with self.driver.session() as session:
                    records = [dict(r) for r in session.run(cypher)]

                if not records and attempt < max_repairs:
                    raise ValueError(
                        "Query returned 0 rows. Double-check relationship directions "
                        "and property filters against the schema."
                    )

                ans_prompt = (
                    GRAPHRAG_ANSWER_PROMPT.replace("__QUESTION__", question)
                    .replace("__CYPHER__", cypher)
                    .replace("__RESULTS__", json.dumps(records, indent=2, default=str))
                )
                answer = self._call_gemini(ans_prompt)
                return {
                    "pipeline": "GraphRAG (Neo4j + Self-Healing Cypher)",
                    "answer": answer,
                    "cypher": cypher,
                    "records": records,
                    "repairs": len(repair_log),
                    "repair_log": repair_log,
                }
            except Exception as e:
                error_msg = str(e)
                if attempt < max_repairs:
                    repair_log.append(
                        {
                            "attempt": str(attempt + 1),
                            "failed_cypher": cypher,
                            "error": error_msg,
                        }
                    )
                    fix_prompt = (
                        REPAIR_PROMPT.replace("__SCHEMA__", GRAPH_SCHEMA)
                        .replace("__QUESTION__", question)
                        .replace("__BAD_CYPHER__", cypher)
                        .replace("__ERROR_MSG__", error_msg)
                    )
                    cypher = _clean_cypher(self._call_gemini(fix_prompt))
                else:
                    return {
                        "pipeline": "GraphRAG (Neo4j + Self-Healing Cypher)",
                        "answer": f"GraphRAG failed after {max_repairs} self-healing attempts. Last error: {error_msg}",
                        "cypher": cypher,
                        "records": [],
                        "repairs": len(repair_log),
                        "repair_log": repair_log,
                    }
    # --- 3. HYBRID QUERY ROUTER ---
    def route_query(self, question: str) -> str:
        raw = self._call_gemini(ROUTER_PROMPT.replace("__QUESTION__", question)).upper()
        return "GRAPHRAG" if "GRAPHRAG" in raw else "STANDARD_RAG"

    def ask_hybrid(self, question: str) -> Dict[str, Any]:
        route = self.route_query(question)
        if route == "STANDARD_RAG":
            res = self.ask_standard_rag(question)
        else:
            res = self.ask_graphrag(question)

        return {
            "pipeline": "Hybrid RAG (Query Router + Self-Healing)",
            "route": route,
            **res,
        }

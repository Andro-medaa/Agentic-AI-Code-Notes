# WHY THIS FILE EXISTS:
# Module 05-05 (CampusX #27) — Corrective RAG (CRAG) via LangGraph StateGraph.
# Contrasts Naive Single-Pass RAG (blindly feeding top-k local chunks into generation) against CRAG:
#   retrieve -> grade chunks (CORRECT / AMBIGUOUS / INCORRECT)
#     -> CORRECT: sentence-level strip refinement only (zero web search cost)
#     -> AMBIGUOUS / INCORRECT: query rewrite + external web search fallback + strip fusion -> generate.

from __future__ import annotations

import json
import operator
import re
import sys
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from utils.response_utils import fetch_response_text

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Internal Knowledge Base & External Web Fallback Corpus
# ---------------------------------------------------------------------------

LOCAL_KB: list[dict[str, str]] = [
    {
        "doc_id": "KB-REDIS-01",
        "title": "Redis Cluster Tuning",
        "content": (
            "Company cafeteria hours are 8am to 3pm on Fridays. "
            "Redis Cluster shards keyspace across 16384 hash slots. "
            "Set exponential backoff starting at 120ms when handling MOVED or ASK redirections. "
            "Legacy printer IP addresses live on VLAN 40."
        ),
    },
    {
        "doc_id": "KB-K8S-02",
        "title": "PulseAPI Readiness Probes",
        "content": (
            "Office badge replacements require IT ticket clearance. "
            "PulseAPI worker containers may warm caches for up to 25 seconds on cold boot. "
            "Unrelated CSS theme notes mention dark mode defaults."
        ),
    },
    {
        "doc_id": "KB-BILLING-03",
        "title": "Invoice Retention Policy",
        "content": (
            "Enterprise invoices are archived immutably in Glacier for 7 years. "
            "Refund approvals above $500 require FinOps Lead dual sign-off."
        ),
    },
]

EXTERNAL_WEB_INDEX: list[dict[str, str]] = [
    {
        "doc_id": "WEB-UV-2024",
        "title": "uv Python Packaging Lockfile Docs",
        "content": (
            "Astral's uv package manager writes cross-platform dependency pins to `uv.lock`. "
            "Run `uv sync --frozen` in CI to reproduce exact locked package versions cleanly."
        ),
    },
    {
        "doc_id": "WEB-K8S-PROBE",
        "title": "Kubernetes Startup vs Readiness Probe Best Practices",
        "content": (
            "When a Kubernetes container needs 25 seconds warm up startup time, configure a Kubernetes "
            "`startupProbe` with `failureThreshold=6` and `periodSeconds=5` (30s ceiling) alongside "
            "`readinessProbe` `timeoutSeconds=5` so K8s avoids premature restart loops."
        ),
    },
]

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------

_STOPWORDS = {
    "what", "is", "the", "a", "an", "for", "of", "in", "on", "to", "with", "when", "does", "are", "how", "why", "which",
}


def _keywords(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9_]+", text.lower()) if len(tok) > 1 and tok not in _STOPWORDS}


def retrieve_top_k(query: str, corpus: list[dict[str, str]], k: int = 2) -> list[dict[str, str]]:
    """Deterministic keyword-overlap top-k retriever mimicking imperfect local RAG retrieval."""
    qk = _keywords(query)
    scored: list[tuple[int, dict[str, str]]] = []
    for doc in corpus:
        dk = _keywords(f"{doc['title']} {doc['content']}")
        overlap = len(qk & dk)
        scored.append((overlap, doc))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [doc for _, doc in scored[:k]]


def refine_knowledge_strips(query: str, docs: list[dict[str, str]]) -> list[str]:
    """
    CRAG Knowledge Refinement: split documents into individual sentence strips and keep
    ONLY strips sharing meaningful query terms, dropping unrelated distractor filler sentences.
    """
    qk = _keywords(query)
    kept: list[str] = []
    for doc in docs:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", doc["content"]) if s.strip()]
        for sent in sentences:
            sk = _keywords(sent)
            if len(qk & sk) >= 1:
                kept.append(f"[{doc['doc_id']}] {sent}")
    return kept


def decide_crag_route(verdicts: list[Literal["CORRECT", "AMBIGUOUS", "INCORRECT"]]) -> Literal["correct_only", "web_fallback"]:
    """CRAG routing (Yan et al. 2024): if ANY chunk is CORRECT, refine locally (zero web cost); else trigger web fallback."""
    if "CORRECT" in verdicts:
        return "correct_only"
    return "web_fallback"


def web_search_fallback(rewritten_query: str, web_index: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    """Query external web index using the rewritten keyword search query."""
    idx = web_index if web_index is not None else EXTERNAL_WEB_INDEX
    return retrieve_top_k(rewritten_query, idx, k=1)


# ---------------------------------------------------------------------------
# LangGraph CRAG StateGraph + Live Gemini Evaluation
# ---------------------------------------------------------------------------


class ChunkVerdict(BaseModel):
    verdict: Literal["CORRECT", "AMBIGUOUS", "INCORRECT"]
    reason: str = Field(description="Concise justification comparing chunk against question.")


class CRAGState(TypedDict, total=False):
    query: str
    retrieved_docs: list[dict[str, str]]
    verdicts: list[Literal["CORRECT", "AMBIGUOUS", "INCORRECT"]]
    route: Literal["correct_only", "web_fallback"]
    rewritten_query: str
    refined_strips: Annotated[list[str], operator.add]
    web_used: bool
    final_answer: str


# LLM construction & CRAG StateGraph


def make_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=CHAT_MODEL)


def build_crag_graph(*, use_llm_grader: bool = True) -> Any:
    """Construct the LangGraph StateGraph implementing retrieve -> grade -> (refine | rewrite+web) -> generate."""
    llm = make_llm() if use_llm_grader else None

    def retrieve_node(state: CRAGState) -> dict[str, Any]:
        return {"retrieved_docs": retrieve_top_k(state["query"], LOCAL_KB, k=2), "refined_strips": []}

    def grade_node(state: CRAGState) -> dict[str, Any]:
        verdicts: list[Literal["CORRECT", "AMBIGUOUS", "INCORRECT"]] = []
        qk = _keywords(state["query"])
        if llm is not None:
            grader = llm.with_structured_output(ChunkVerdict)
            for doc in state["retrieved_docs"]:
                prompt = (
                    "Grade whether this local chunk can fully, partially, or NOT answer the user query.\n"
                    "- CORRECT: chunk contains specific facts directly answering the query.\n"
                    "- AMBIGUOUS: chunk touches the topic but misses crucial actionable details.\n"
                    "- INCORRECT: chunk is unrelated to the query.\n"
                    f"Query: {state['query']}\nChunk ({doc['doc_id']}): {doc['content']}"
                )
                try:
                    res: ChunkVerdict = grader.invoke([HumanMessage(content=prompt)])  # type: ignore[assignment]
                    verdicts.append(res.verdict)
                except Exception:
                    verdicts.append("AMBIGUOUS")
        else:
            for doc in state["retrieved_docs"]:
                hits = len(qk & _keywords(f"{doc['title']} {doc['content']}"))
                verdicts.append("CORRECT" if hits >= 3 else ("AMBIGUOUS" if hits >= 1 else "INCORRECT"))
        return {"verdicts": verdicts, "route": decide_crag_route(verdicts)}

    def route_edge(state: CRAGState) -> Literal["refine_local", "rewrite_and_web"]:
        return "refine_local" if state["route"] == "correct_only" else "rewrite_and_web"

    def refine_local_node(state: CRAGState) -> dict[str, Any]:
        # Retain ONLY chunks graded CORRECT (or non-INCORRECT) before strip filtering!
        correct_docs = [d for d, v in zip(state["retrieved_docs"], state["verdicts"]) if v == "CORRECT"]
        strips = refine_knowledge_strips(state["query"], correct_docs or state["retrieved_docs"])
        return {"refined_strips": strips, "web_used": False, "rewritten_query": state["query"]}

    def rewrite_and_web_node(state: CRAGState) -> dict[str, Any]:
        query = state["query"]
        if llm is not None:
            rw = fetch_response_text(
                llm.invoke(
                    [
                        SystemMessage(content="Rewrite the question into a crisp 4-7 word technical search query only."),
                        HumanMessage(content=query),
                    ]
                )
            )
            rewritten = rw or query
        else:
            rewritten = " ".join(sorted(_keywords(query)))
        web_docs = web_search_fallback(f"{query} {rewritten}")
        # Keep non-INCORRECT local strips + full verified web fallback sentences
        good_local = [d for d, v in zip(state["retrieved_docs"], state["verdicts"]) if v != "INCORRECT"]
        local_strips = refine_knowledge_strips(query, good_local)
        web_strips = [f"[{d['doc_id']}] {d['content']}" for d in web_docs]
        return {"rewritten_query": rewritten, "refined_strips": local_strips + web_strips, "web_used": True}

    def generate_node(state: CRAGState) -> dict[str, Any]:
        evidence = "\n".join(state.get("refined_strips", [])) or "NO_EVIDENCE"
        if llm is None:
            return {"final_answer": f"Grounded on {len(state.get('refined_strips', []))} strip(s): {evidence}"}
        ans = fetch_response_text(
            llm.invoke(
                [
                    SystemMessage(content="Answer concisely using ONLY the refined evidence strips below and cite [DOC_ID]."),
                    HumanMessage(content=f"Question: {state['query']}\n\nEvidence Strips:\n{evidence}"),
                ]
            )
        )
        return {"final_answer": ans}

    g = StateGraph(CRAGState)
    g.add_node("retrieve", retrieve_node)
    g.add_node("grade", grade_node)
    g.add_node("refine_local", refine_local_node)
    g.add_node("rewrite_and_web", rewrite_and_web_node)
    g.add_node("generate", generate_node)

    g.add_edge(START, "retrieve")
    g.add_edge("retrieve", "grade")
    g.add_conditional_edges("grade", route_edge, {"refine_local": "refine_local", "rewrite_and_web": "rewrite_and_web"})
    g.add_edge("refine_local", "generate")
    g.add_edge("rewrite_and_web", "generate")
    g.add_edge("generate", END)
    return g.compile()


def run_naive_rag_baseline(query: str, llm: ChatGoogleGenerativeAI) -> str:
    """Baseline RAG: blindly passes ungraded, unrefined local top-2 chunks straight to generation."""
    docs = retrieve_top_k(query, LOCAL_KB, k=2)
    ctx = "\n".join(f"[{d['doc_id']}] {d['content']}" for d in docs)
    return fetch_response_text(
        llm.invoke(
            [
                SystemMessage(content="Answer using ONLY the provided local docs. If missing, state MISSING_IN_LOCAL_DOCS."),
                HumanMessage(content=f"Question: {query}\n\nLocal Docs:\n{ctx}"),
            ]
        )
    )


def main() -> None:
    print("=== Module 05-05: Naive RAG vs. Corrective RAG (CRAG) ===")
    llm = make_llm()
    crag = build_crag_graph(use_llm_grader=True)
    test_cases = [
        ("in_kb_clean", "What is the Redis Cluster hash-slot count and MOVED backoff recommendation?", "16384"),
        ("ambiguous_partial", "How should Kubernetes probes be configured when PulseAPI takes 25 seconds to warm up?", "startupProbe"),
        ("out_of_kb_miss", "What dependency lockfile filename does Astral's uv package manager use (`uv.lock`)?", "uv.lock"),
    ]
    summary = []
    for label, query, expected_clue in test_cases:
        naive = run_naive_rag_baseline(query, llm)
        crag_out = crag.invoke({"query": query})
        naive_hit = expected_clue.lower() in naive.lower()
        crag_hit = expected_clue.lower() in crag_out["final_answer"].lower()
        print(f"\nCase [{label}] -> verdicts={crag_out['verdicts']} | route={crag_out['route']} | web_used={crag_out['web_used']}")
        print(f"  Refined Strips Kept : {len(crag_out['refined_strips'])}")
        print(f"  Naive RAG Has Clue? : {naive_hit} | {naive[:110]}...")
        print(f"  CRAG Has Clue?      : {crag_hit} | {crag_out['final_answer'][:110]}...")
        summary.append(
            {
                "case": label,
                "verdicts": crag_out["verdicts"],
                "web_used": crag_out["web_used"],
                "naive_hit": naive_hit,
                "crag_hit": crag_hit,
            }
        )
    print("\n=== Evaluation Summary ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

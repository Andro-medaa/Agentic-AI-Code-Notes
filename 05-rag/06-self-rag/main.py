# WHY THIS FILE EXISTS:
# Module 05-06 (CampusX #28) — Self-RAG via LangGraph StateGraph.
# Implements the four Self-RAG reflection tokens/gates as deterministic + Gemini LangGraph nodes:
#   1. Adaptive Retrieval (`need_retrieval`: skip vector/doc lookup on pure general reasoning/definitions)
#   2. Document Relevance (`IsRel`: drop irrelevant chunks before drafting)
#   3. Groundedness / Support (`IsSup`: reject ungrounded claims & loop back up to `max_retries`)
#   4. Answer Utility (`IsUse`: verify draft directly resolves question; else rewrite query & re-retrieve)

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Literal, TypedDict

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

POLICY_KB: list[dict[str, str]] = [
    {
        "doc_id": "POL-SLA-01",
        "title": "HorizonPay Merchant SLA & Refund Policy",
        "content": (
            "HorizonPay guarantees 99.95% monthly API uptime for Enterprise merchants and "
            "a 4-hour P1 ticket response SLA. Standard merchant refunds clear within 14 calendar days."
        ),
    },
    {
        "doc_id": "POL-CAFE-99",
        "title": "Office Catering Guidelines",
        "content": "Friday lunch catering orders close every Thursday at 2pm local time.",
    },
    {
        "doc_id": "POL-WEBHOOK-02",
        "title": "Webhook Signature Verification",
        "content": (
            "All HorizonPay webhooks carry `X-Horizon-Sig` (HMAC-SHA256) with a 300-second replay timestamp tolerance."
        ),
    },
]

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


def should_retrieve_heuristic(query: str) -> bool:
    """Decide whether query asks about domain-specific/private KB facts vs general CS definitions."""
    q = query.lower()
    domain_markers = ("horizonpay", "sla", "policy", "refund", "webhook", "x-horizon-sig", "uptime", "catering")
    if any(m in q for m in domain_markers):
        return True
    general_markers = ("big-o", "time complexity", "binary search", "what is recursion", "fibonacci")
    if any(m in q for m in general_markers):
        return False
    return True


def filter_relevant_docs_isrel(query: str, docs: list[dict[str, str]]) -> list[dict[str, str]]:
    """Self-RAG `IsRel` deterministic filter: drop docs with zero meaningful query keyword overlap."""
    stops = {"what", "is", "the", "a", "an", "for", "and", "of", "in", "to", "does", "how"}
    qk = {t for t in re.findall(r"[a-z0-9_-]+", query.lower()) if len(t) > 2 and t not in stops}
    kept: list[dict[str, str]] = []
    for doc in docs:
        dk = set(re.findall(r"[a-z0-9_-]+", f"{doc['title']} {doc['content']}".lower()))
        if len(qk & dk) >= 1:
            kept.append(doc)
    return kept


def check_support_issup_heuristic(draft: str, evidence_docs: list[dict[str, str]]) -> Literal["supported", "unsupported"]:
    """
    Self-RAG `IsSup` invariant check: catch invented percentage/number/signature hallucinations
    absent from the grounded evidence corpus (e.g., claiming `99.999%` when docs state `99.95%`).
    Ignores bracketed citation IDs such as `[POL-SLA-01]`.
    """
    evidence_text = " ".join(f"{d['doc_id']} {d['title']} {d['content']}".lower() for d in evidence_docs)
    scrubbed_draft = re.sub(r"\[[A-Za-z0-9_-]+\]", " ", draft.lower())
    draft_nums = set(re.findall(r"\d+(?:\.\d+)?%?", scrubbed_draft))
    ev_nums = set(re.findall(r"\d+(?:\.\d+)?%?", evidence_text))
    hallucinated_nums = {n for n in draft_nums if n not in ev_nums and len(n) >= 2}
    if hallucinated_nums:
        return "unsupported"
    if not evidence_docs and draft.strip():
        return "unsupported"
    return "supported"


def route_after_support(state: dict[str, Any]) -> Literal["verify_use", "regenerate", "give_up"]:
    """Self-RAG `IsSup` conditional edge with bounded retries."""
    if state.get("support_status") == "supported":
        return "verify_use"
    if int(state.get("retries", 0)) < int(state.get("max_retries", 2)):
        return "regenerate"
    return "give_up"


def route_after_utility(state: dict[str, Any]) -> Literal["done", "rewrite_query"]:
    """Self-RAG `IsUse` conditional edge: finish if useful or exhausted, else rewrite and re-retrieve."""
    if state.get("useful") or int(state.get("retries", 0)) >= int(state.get("max_retries", 2)):
        return "done"
    return "rewrite_query"


# ---------------------------------------------------------------------------
# LangGraph Self-RAG StateGraph & Live Gemini Evaluation
# ---------------------------------------------------------------------------


class SupportVerdict(BaseModel):
    supported: bool
    reason: str = Field(description="Cite matching facts or point out unsupported numbers/claims.")


class UtilityVerdict(BaseModel):
    useful: bool
    reason: str


class SelfRAGState(TypedDict, total=False):
    query: str
    active_query: str
    need_retrieval: bool
    retrieved_docs: list[dict[str, str]]
    relevant_docs: list[dict[str, str]]
    draft_answer: str
    support_status: Literal["supported", "unsupported"]
    support_feedback: str
    useful: bool
    retries: int
    max_retries: int
    inject_bad_first_draft: bool
    retrieval_calls: int
    dropped_irrel_count: int
    bounced_hallucinations: int


# LLM construction & Self-RAG StateGraph


def make_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=CHAT_MODEL)


def build_self_rag_graph(*, use_llm: bool = True) -> Any:
    """Build full Self-RAG LangGraph with Retrieve?, IsRel, IsSup, and IsUse gates."""
    llm = make_llm() if use_llm else None

    def decide_retrieval_node(state: SelfRAGState) -> dict[str, Any]:
        need = should_retrieve_heuristic(state["query"])
        return {
            "need_retrieval": need,
            "active_query": state["query"],
            "retries": int(state.get("retries", 0)),
            "max_retries": int(state.get("max_retries", 2)),
            "retrieval_calls": 0,
            "dropped_irrel_count": 0,
            "bounced_hallucinations": 0,
        }

    def generate_direct_node(state: SelfRAGState) -> dict[str, Any]:
        if llm is None:
            return {"draft_answer": "Binary search runs in O(log n) worst-case time on sorted arrays.", "support_status": "supported", "useful": True}
        ans = fetch_response_text(
            llm.invoke([SystemMessage(content="Answer directly and concisely without tools."), HumanMessage(content=state["query"])])
        )
        return {"draft_answer": ans, "support_status": "supported", "useful": True}

    def retrieve_node(state: SelfRAGState) -> dict[str, Any]:
        q = state.get("active_query") or state["query"]
        # Retrieve top 2 docs from POLICY_KB (deliberately including catering distractor on first try for SLA query)
        stops = {"what", "is", "the", "a", "an", "for", "and", "of", "in", "to"}
        qk = {t for t in re.findall(r"[a-z0-9_-]+", q.lower()) if len(t) > 2 and t not in stops}
        ranked = sorted(
            POLICY_KB,
            key=lambda d: len(qk & set(re.findall(r"[a-z0-9_-]+", f"{d['title']} {d['content']}".lower()))),
            reverse=True,
        )
        docs = ranked[:2]
        if POL_CAFE := next((d for d in POLICY_KB if d["doc_id"] == "POL-CAFE-99"), None):
            if POL_CAFE not in docs and state.get("retries", 0) == 0:
                docs = [docs[0], POL_CAFE]
        return {"retrieved_docs": docs, "retrieval_calls": int(state.get("retrieval_calls", 0)) + 1}

    def grade_is_rel_node(state: SelfRAGState) -> dict[str, Any]:
        docs = state.get("retrieved_docs", [])
        rel = filter_relevant_docs_isrel(state.get("active_query", state["query"]), docs)
        dropped = len(docs) - len(rel)
        return {"relevant_docs": rel, "dropped_irrel_count": int(state.get("dropped_irrel_count", 0)) + dropped}

    def generate_grounded_node(state: SelfRAGState) -> dict[str, Any]:
        if state.get("inject_bad_first_draft") and int(state.get("bounced_hallucinations", 0)) == 0:
            # Intentional hallucinated first draft to exercise Self-RAG's IsSup recovery loop
            return {"draft_answer": "HorizonPay guarantees 99.999% uptime and 15-minute P1 responses."}

        ev = "\n".join(f"[{d['doc_id']}] {d['content']}" for d in state.get("relevant_docs", [])) or "NO_RELEVANT_DOCS"
        if llm is None:
            return {"draft_answer": f"Based on policy: {ev}"}
        critique = state.get("support_feedback", "")
        prompt = (
            f"Question: {state['query']}\nEvidence:\n{ev}\n"
            + (f"\nPrevious Critic Feedback (MUST FIX): {critique}\n" if critique else "")
        )
        ans = fetch_response_text(
            llm.invoke([SystemMessage(content="Answer ONLY with facts and numbers present verbatim in Evidence; cite [DOC_ID]."), HumanMessage(content=prompt)])
        )
        return {"draft_answer": ans}

    def verify_is_sup_node(state: SelfRAGState) -> dict[str, Any]:
        rel = state.get("relevant_docs", [])
        draft = state.get("draft_answer", "")
        heur = check_support_issup_heuristic(draft, rel)
        if heur == "unsupported":
            return {
                "support_status": "unsupported",
                "support_feedback": "Draft contains numbers or claims absent from Evidence documents.",
                "retries": int(state.get("retries", 0)) + 1,
                "bounced_hallucinations": int(state.get("bounced_hallucinations", 0)) + 1,
            }
        if llm is not None:
            checker = llm.with_structured_output(SupportVerdict)
            ev = "\n".join(f"[{d['doc_id']}] {d['content']}" for d in rel)
            try:
                verdict: SupportVerdict = checker.invoke(  # type: ignore[assignment]
                    [HumanMessage(content=f"Check if ALL claims in Answer are strictly supported by Evidence.\nEvidence:\n{ev}\nAnswer:\n{draft}")]
                )
                if not verdict.supported:
                    return {
                        "support_status": "unsupported",
                        "support_feedback": verdict.reason,
                        "retries": int(state.get("retries", 0)) + 1,
                        "bounced_hallucinations": int(state.get("bounced_hallucinations", 0)) + 1,
                    }
            except Exception:
                pass
        return {"support_status": "supported", "support_feedback": ""}

    def verify_is_use_node(state: SelfRAGState) -> dict[str, Any]:
        draft = state.get("draft_answer", "")
        if llm is None:
            return {"useful": len(draft.strip()) > 10}
        checker = llm.with_structured_output(UtilityVerdict)
        try:
            res: UtilityVerdict = checker.invoke(  # type: ignore[assignment]
                [HumanMessage(content=f"Does this answer directly address the user question?\nQ: {state['query']}\nA: {draft}")]
            )
            return {"useful": bool(res.useful)}
        except Exception:
            return {"useful": True}

    def rewrite_query_node(state: SelfRAGState) -> dict[str, Any]:
        return {"active_query": f"{state['query']} official policy details", "retries": int(state.get("retries", 0)) + 1}

    g = StateGraph(SelfRAGState)
    g.add_node("decide_retrieval", decide_retrieval_node)
    g.add_node("generate_direct", generate_direct_node)
    g.add_node("retrieve", retrieve_node)
    g.add_node("grade_is_rel", grade_is_rel_node)
    g.add_node("generate", generate_grounded_node)
    g.add_node("verify_is_sup", verify_is_sup_node)
    g.add_node("verify_is_use", verify_is_use_node)
    g.add_node("rewrite_query", rewrite_query_node)

    g.add_edge(START, "decide_retrieval")
    g.add_conditional_edges(
        "decide_retrieval",
        lambda s: "retrieve" if s["need_retrieval"] else "generate_direct",
        {"retrieve": "retrieve", "generate_direct": "generate_direct"},
    )
    g.add_edge("generate_direct", END)
    g.add_edge("retrieve", "grade_is_rel")
    g.add_edge("grade_is_rel", "generate")
    g.add_edge("generate", "verify_is_sup")
    g.add_conditional_edges(
        "verify_is_sup",
        route_after_support,
        {"verify_use": "verify_is_use", "regenerate": "generate", "give_up": END},
    )
    g.add_conditional_edges(
        "verify_is_use",
        route_after_utility,
        {"done": END, "rewrite_query": "rewrite_query"},
    )
    g.add_edge("rewrite_query", "retrieve")
    return g.compile()


def main() -> None:
    print("=== Module 05-06: Self-RAG (Retrieve?, IsRel, IsSup, IsUse Reflection Gates) ===")
    graph = build_self_rag_graph(use_llm=True)
    runs = [
        ("general_skip", {"query": "What is the Big-O time complexity of binary search on a sorted list?"}),
        ("isrel_noise_filter", {"query": "What is HorizonPay's Enterprise uptime target and merchant refund clearing window?"}),
        (
            "issup_hallucination_repair",
            {
                "query": "What is HorizonPay's Enterprise uptime SLA and P1 response time?",
                "inject_bad_first_draft": True,
            },
        ),
    ]
    report = []
    for label, inp in runs:
        out = graph.invoke(inp)
        row = {
            "case": label,
            "retrieval_calls": out.get("retrieval_calls", 0),
            "dropped_irrel": out.get("dropped_irrel_count", 0),
            "bounced_hallucinations": out.get("bounced_hallucinations", 0),
            "support_status": out.get("support_status"),
            "useful": out.get("useful"),
            "answer_preview": out.get("draft_answer", "")[:120],
        }
        print(f"\n[{label}] -> {json.dumps(row)}")
        report.append(row)
    print("\n=== Evaluation Summary ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

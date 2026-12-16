"""Deterministic unit tests for 05-06 Self-RAG reflection gates."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("self_rag_0506", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_adaptive_retrieve_skips_general_cs_definitions():
    assert mod.should_retrieve_heuristic("What is the Big-O time complexity of binary search?") is False
    assert mod.should_retrieve_heuristic("What is HorizonPay's refund SLA?") is True


def test_isrel_drops_catering_distractor_and_issup_catches_number_hallucination():
    rel = mod.filter_relevant_docs_isrel("HorizonPay uptime SLA refund", mod.POLICY_KB)
    assert all(d["doc_id"] != "POL-CAFE-99" for d in rel)
    assert mod.check_support_issup_heuristic("HorizonPay promises 99.999% uptime.", rel) == "unsupported"
    assert mod.check_support_issup_heuristic("HorizonPay guarantees 99.95% uptime.", rel) == "supported"


def test_self_rag_offline_graph_skips_retrieval_and_repairs_hallucinated_draft():
    graph = mod.build_self_rag_graph(use_llm=False)

    direct = graph.invoke({"query": "Explain Big-O time complexity of binary search."})
    assert direct["retrieval_calls"] == 0
    assert direct["need_retrieval"] is False

    repaired = graph.invoke({"query": "HorizonPay uptime SLA?", "inject_bad_first_draft": True})
    assert repaired["bounced_hallucinations"] == 1
    assert repaired["support_status"] == "supported"
    assert "99.95%" in repaired["draft_answer"]

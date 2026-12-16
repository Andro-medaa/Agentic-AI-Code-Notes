"""Deterministic unit tests for 05-05 Corrective RAG (CRAG)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("crag_0505", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_strip_refinement_removes_unrelated_distractor_sentences():
    docs = [mod.LOCAL_KB[0]]  # contains cafeteria + printer noise mixed with Redis facts
    strips = mod.refine_knowledge_strips("Redis Cluster hash slots backoff", docs)
    joined = " ".join(strips)
    assert "16384 hash slots" in joined
    assert "cafeteria" not in joined
    assert "printer" not in joined


def test_crag_routing_triggers_web_fallback_on_incorrect_or_ambiguous_only():
    assert mod.decide_crag_route(["CORRECT", "INCORRECT"]) == "correct_only"
    assert mod.decide_crag_route(["CORRECT", "AMBIGUOUS"]) == "correct_only"
    assert mod.decide_crag_route(["AMBIGUOUS", "AMBIGUOUS"]) == "web_fallback"
    assert mod.decide_crag_route(["INCORRECT", "INCORRECT"]) == "web_fallback"
    assert mod.decide_crag_route([]) == "web_fallback"


def test_crag_offline_graph_resolves_out_of_kb_via_web_fallback():
    graph = mod.build_crag_graph(use_llm_grader=False)
    out = graph.invoke({"query": "Astral uv package manager dependency lockfile uv.lock"})
    assert out["web_used"] is True
    assert any("uv.lock" in s for s in out["refined_strips"])

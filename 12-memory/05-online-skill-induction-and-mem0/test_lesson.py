"""Deterministic unit tests for 12-05 Online Skill Induction, Mem0 CRUD & TroVE Pruning."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("online_skill_mem0_1205", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_mem0_crud_resolves_contradictions_without_stale_leakage():
    store = mod.Mem0MemoryStore()
    store.apply_op("ADD", "tax_rate", "8.0%")
    store.apply_op("ADD", "free_shipping", "Orders > $100 ship free.")
    store.apply_op("UPDATE", "tax_rate", "10.5%")
    store.apply_op("DELETE", "free_shipping")
    store.apply_op("NOOP", "tax_rate")

    active = store.list_active()
    assert active == {"tax_rate": "10.5%"}
    assert "free_shipping" not in active


def test_skillweaver_gate_rejects_imports_and_failing_candidates():
    tests = [(("10",), 10.0), (("20",), 20.0)]

    bad_import = "import os\ndef parse(x):\n    return float(x)"
    res_imp = mod.verify_and_admit_skill(bad_import, "parse", tests)
    assert res_imp["admitted"] is False
    assert "Import" in res_imp["reason"]

    wrong_math = "def parse(x):\n    return float(x) + 1.0"
    res_bad = mod.verify_and_admit_skill(wrong_math, "parse", tests)
    assert res_bad["admitted"] is False

    good_fn = "def parse(x):\n    return float(x)"
    res_ok = mod.verify_and_admit_skill(good_fn, "parse", tests)
    assert res_ok["admitted"] is True
    assert res_ok["fn"]("42") == 42.0


def test_trove_pruning_threshold_drops_bloat():
    # n=1000 -> threshold = 0.5 * log10(1000) = 1.5
    assert abs(mod.trove_usage_threshold(1000) - 1.5) < 1e-9
    registry = {
        "normalize_amount": {"uses": 12},
        "check_vat": {"uses": 2},
        "stale_one_off": {"uses": 1},
        "never_reused": {"uses": 0},
    }
    kept, pruned = mod.prune_skills_trove(registry, num_tasks_seen=1000)
    assert set(kept.keys()) == {"normalize_amount", "check_vat"}
    assert set(pruned) == {"stale_one_off", "never_reused"}

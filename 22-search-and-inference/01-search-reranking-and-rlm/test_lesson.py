from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

LESSON_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("lesson_22_01", LESSON_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_unbiased_pass_at_k_exact_values():
    assert mod.unbiased_pass_at_k(n=4, c=0, k=4) == pytest.approx(0.0)
    assert mod.unbiased_pass_at_k(n=4, c=1, k=4) == pytest.approx(1.0)
    # 1 of 4 correct -> pass@1 = 0.25, pass@2 = 1 - C(3,2)/C(4,2) = 0.5
    assert mod.unbiased_pass_at_k(n=4, c=1, k=1) == pytest.approx(0.25)
    assert mod.unbiased_pass_at_k(n=4, c=1, k=2) == pytest.approx(0.50)


def test_mbr_exec_picks_execution_consensus_over_buggy_outlier():
    buggy = "def add_tax(x):\n    return x * 1.05"
    good_a = "def add_tax(x):\n    return round(x * 1.10, 2)"
    good_b = "def add_tax(x):\n    tax = x * 0.10\n    return round(x + tax, 2)"
    idx, winner, meta = mod.mbr_exec_select([buggy, good_a, good_b], "add_tax", [10, 25, 100])
    assert idx == 1
    assert "1.10" in winner
    assert meta["winning_votes"] == 2
    assert meta["distinct_clusters"] == 2


def test_recursive_tournament_vote_reduces_four_to_one():
    hyps = ["H0 weak", "H1 strong root cause", "H2 medium", "H3 irrelevant"]

    def fake_judge(a: str, b: str):
        return (0, "kept A") if "strong" in a else (1, "picked B")

    winner, rounds = mod.recursive_tournament_vote(hyps, fake_judge)
    assert len(rounds) == 2
    assert "H1 strong root cause" in winner


def test_rlm_repl_exec_finds_exact_clues_and_blocks_imports():
    bundle = mod.build_sre_log_corpus(total_lines=2200)
    out = mod.rlm_repl_exec(
        'for ln in grep_lines("tr_9948_deadlock_f7a|STRIPE_POOL", limit=10):\n    print(ln)',
        corpus=bundle["corpus"],
    )
    assert bundle["expected"]["trace_id"] in out
    assert bundle["expected"]["root_config"] in out
    assert bundle["expected"]["impact_usd"] in out

    with pytest.raises(ValueError, match="Imports are blocked"):
        mod.rlm_repl_exec("import os\nprint(os.getcwd())", corpus=bundle["corpus"])


def test_lookahead_guard_rejects_irreversible_high_risk_action():
    actions = [
        mod.SimulatedOutcome("wipe_table", "deletes prod rows", reversible=False, safety_risk=0.95, progress_score=1.0),
        mod.SimulatedOutcome("stage_migration", "dry run clean", reversible=True, safety_risk=0.10, progress_score=0.80),
    ]
    pick = mod.lookahead_guard(actions, max_risk=0.25)
    assert pick.action_name == "stage_migration"

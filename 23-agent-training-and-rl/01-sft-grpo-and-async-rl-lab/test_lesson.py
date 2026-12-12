"""Deterministic unit tests for 23-01 Agent Post-Training (SFT Masking, DrGRPO, Async Clipping)."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

import torch

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("agent_rl_lab_2301", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_assistant_loss_mask_and_off_by_one_target_alignment():
    turns = [
        ("system", [10, 11]),
        ("user", [20]),
        ("assistant", [30, 31]),
        ("env", [40, 41]),
        ("assistant", [32]),
    ]
    res = mod.build_masked_trajectory_targets(turns)
    # Tokens: [10, 11, 20, 30, 31, 40, 41, 32] (len=8 -> 7 target pairs)
    # Assistant tokens are at indices 3(30), 4(31), 7(32) -> mask positions 2, 3, 6!
    assert res["target_ids"] == [11, 20, 30, 31, 40, 41, 32]
    assert res["loss_mask"] == [0, 0, 1, 1, 0, 0, 1]
    assert res["assistant_token_count"] == 3


def test_sequence_extension_breaks_on_think_strip_and_tito_detects_drift():
    prev = [1, 2, 99, 3]
    assert mod.detect_sequence_extension_break(prev, [1, 2, 99, 3, 4, 5]) is False
    assert mod.detect_sequence_extension_break(prev, [1, 2, 3, 4, 5]) is True

    drift = mod.verify_tito_identity([15, 24, 99], " deffoo", lambda _s: [15, 888])
    assert drift["tito_exact_match"] is False
    assert drift["first_mismatch_idx"] == 1


def test_drgrpo_removes_length_bias_and_dapo_detects_degenerate_groups():
    grpo = mod.compute_grpo_advantages([1.0, 0.0, 0.0], [2, 2, 6])
    drgrpo = mod.compute_drgrpo_advantages([1.0, 0.0, 0.0], max_budget=6)
    # In vanilla GRPO, short wrong answer receives 3x harsher negative weight than long wrong answer
    assert abs(grpo[1]) > abs(grpo[2]) * 2.5
    # In Dr. GRPO, both zero-reward failures receive equal unbiased penalty
    assert abs(drgrpo[1] - drgrpo[2]) < 1e-9

    assert mod.is_degenerate_group([1.0, 1.0, 1.0]) is True
    assert mod.is_degenerate_group([0.0, 0.0, 0.0]) is True
    assert mod.is_degenerate_group([1.0, 0.0, 0.0]) is False


def test_ppo_clipping_and_async_staleness_bounds():
    clipped_hi = mod.ppo_clipped_surrogate(torch.tensor(5.0), torch.tensor(1.0), eps=0.2)
    assert abs(float(clipped_hi.item()) - (-1.2)) < 1e-6

    stats = asyncio.run(mod.simulate_async_rollout_pool(max_staleness=2))
    assert stats["dropped_stale_rollouts"] == 2
    assert stats["accepted_rollouts"] == 6
    assert stats["unclipped_seq80_ratio"] > 40.0

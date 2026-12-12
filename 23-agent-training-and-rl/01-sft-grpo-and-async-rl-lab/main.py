# WHY THIS FILE EXISTS:
# Module 23-01 (CMU 11-768 L03, L08, L09, L11, L12, L23 & Assignment 3 `scottyrl`)
# Hands-on PyTorch CPU Lab for Agent Post-Training & RL Systems:
#   Part A: Assistant-only trajectory loss masking (`m_t`, off-by-one L-1:L-1+c),
#           Sequence Extension + `<think>`-stripping break check, and TITO drift detector
#   Part B: REINFORCE vs. GRPO vs. Dr. GRPO + DAPO dynamic sampling on a PyTorch Number-Search policy
#   Part C: Async `asyncio.Queue` stale rollout simulator (PPO clipping vs trajectory IS explosion)
#           + Composer 2.5 turn-level textual-feedback critique via Gemini

from __future__ import annotations

import asyncio
import json
import math
import random
from dataclasses import dataclass
from typing import Any, Callable

import torch
import torch.nn as nn
import torch.nn.functional as F
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


def build_masked_trajectory_targets(
    turns: list[tuple[str, list[int]]],
) -> dict[str, Any]:
    """
    Build autoregressive next-token targets with assistant-only gradient mask (CMU L08 & A3).
    For combined sequence `tokens[0..N-1]`:
      - `input_ids  = tokens[:-1]` (length N - 1)
      - `target_ids = tokens[1:]`  (exact L-1 -> L off-by-one alignment)
      - `loss_mask[j] == 1` iff `tokens[j + 1]` belongs to an `'assistant'` turn (0 for system/user/env).
    """
    all_tokens: list[int] = []
    token_roles: list[str] = []
    for role, ids in turns:
        norm_role = role.lower().strip()
        for tid in ids:
            all_tokens.append(tid)
            token_roles.append(norm_role)

    if len(all_tokens) < 2:
        raise ValueError("Trajectory must contain at least 2 tokens.")

    input_ids = all_tokens[:-1]
    target_ids = all_tokens[1:]
    loss_mask = [1 if token_roles[idx + 1] == "assistant" else 0 for idx in range(len(input_ids))]
    return {
        "input_ids": input_ids,
        "target_ids": target_ids,
        "loss_mask": loss_mask,
        "assistant_token_count": sum(loss_mask),
    }


def detect_sequence_extension_break(prev_turn_tokens: list[int], next_turn_full_tokens: list[int]) -> bool:
    """
    Sequence Extension (CMU L12 & A3): contiguous multi-turn KV reuse holds ONLY when
    `next_turn_full_tokens` starts with `prev_turn_tokens` verbatim.
    If a chat template strips earlier `<think>` blocks, this returns True (prefix broken!).
    """
    if len(next_turn_full_tokens) < len(prev_turn_tokens):
        return True
    return next_turn_full_tokens[: len(prev_turn_tokens)] != prev_turn_tokens


def verify_tito_identity(
    rollout_token_ids: list[int],
    detokenized_text: str,
    retokenize_fn: Callable[[str], list[int]],
) -> dict[str, Any]:
    """
    TITO (Token-In, Token-Out) vs. string retokenization check (CMU L12).
    Measures whether detokenizing and re-tokenizing introduces boundary drift corrupting rho = pi/mu.
    """
    retok_ids = retokenize_fn(detokenized_text)
    matches = rollout_token_ids == retok_ids
    min_len = min(len(rollout_token_ids), len(retok_ids))
    first_mismatch = next((i for i in range(min_len) if rollout_token_ids[i] != retok_ids[i]), None)
    if first_mismatch is None and not matches:
        first_mismatch = min_len
    return {
        "tito_exact_match": matches,
        "rollout_len": len(rollout_token_ids),
        "retokenized_len": len(retok_ids),
        "first_mismatch_idx": first_mismatch,
    }


def compute_grpo_advantages(rewards: list[float], lengths: list[int], eps: float = 1e-6) -> list[float]:
    """
    Vanilla GRPO per-sample token weight = ((r_i - mean) / std) / |y_i| (biased toward long wrong answers).
    """
    mean_r = sum(rewards) / len(rewards)
    var = sum((r - mean_r) ** 2 for r in rewards) / len(rewards)
    std = math.sqrt(var)
    return [((r - mean_r) / (std + eps)) / max(1, ln) for r, ln in zip(rewards, lengths)]


def compute_drgrpo_advantages(rewards: list[float], max_budget: int = 8) -> list[float]:
    """
    Unbiased Dr. GRPO (arXiv:2503.20783) removes BOTH group std division and variable / |y_i| length norm.
    """
    mean_r = sum(rewards) / len(rewards)
    return [(r - mean_r) / max(1, max_budget) for r in rewards]


def is_degenerate_group(rewards: list[float]) -> bool:
    """DAPO Dynamic Sampling check: returns True when all rewards in a group are identical (zero signal)."""
    return not rewards or (max(rewards) - min(rewards)) <= 1e-9


def trajectory_is_product(per_token_ratio: float, length: int) -> float:
    """Illustrate full-trajectory importance sampling variance explosion (ratio ** length)."""
    return per_token_ratio**length


def ppo_clipped_surrogate(ratio: torch.Tensor, advantage: torch.Tensor, eps: float = 0.2) -> torch.Tensor:
    """Standard PPO-Clip surrogate loss objective (keeps stale off-policy updates bounded)."""
    clipped = torch.clamp(ratio, 1.0 - eps, 1.0 + eps)
    return -torch.minimum(ratio * advantage, clipped * advantage)


# ---------------------------------------------------------------------------
# Miniature PyTorch Number-Search RL Policy (CMU A3 `scottyrl` Inspired)
# ---------------------------------------------------------------------------
# Tokens: 0..7 = DIGIT/GUESS_0..7, 8 = HINT_HIGHER, 9 = HINT_LOWER, 10 = PROMPT_START


class TinyNumberSearchPolicy(nn.Module):
    """Compact GRU policy over a discrete 11-token Number-Search & Hint environment."""

    def __init__(self, vocab_size: int = 11, hidden_dim: int = 32) -> None:
        super().__init__()
        self.emb = nn.Embedding(vocab_size, hidden_dim)
        self.gru = nn.GRU(hidden_dim, hidden_dim, batch_first=True)
        self.head = nn.Linear(hidden_dim, 8)  # action logits over digits 0..7

    def forward_logits(self, token_seq: torch.Tensor) -> torch.Tensor:
        h, _ = self.gru(self.emb(token_seq))
        return self.head(h[:, -1, :])


def _run_number_search_episode(
    policy: TinyNumberSearchPolicy,
    target: int,
    max_turns: int = 3,
    extra_len_bias: int = 0,
) -> dict[str, Any]:
    """
    2-turn / 3-turn interactive Number-Search gym:
    Turn 0 sees [PROMPT_START=10]; guesses d0 in 0..7 -> env appends HINT_HIGHER(8) or HINT_LOWER(9).
    Reward = 1.0 if solved within max_turns else 0.0, minus tiny efficiency penalty.
    """
    seq = [10]
    guesses: list[int] = []
    logprobs: list[torch.Tensor] = []
    solved = False
    for _turn in range(max_turns):
        inp = torch.tensor([seq], dtype=torch.long)
        logits = policy.forward_logits(inp).squeeze(0)
        probs = F.softmax(logits, dim=-1)
        dist = torch.distributions.Categorical(probs)
        action = dist.sample()
        logprobs.append(dist.log_prob(action))
        g = int(action.item())
        guesses.append(g)
        if g == target:
            solved = True
            break
        seq.append(g)
        seq.append(8 if g < target else 9)  # env feedback token (masked m_t = 0 in SFT/RL!)

    reward = 1.0 if solved else 0.0
    effective_len = len(guesses) + extra_len_bias
    return {"solved": solved, "reward": reward, "logprobs": logprobs, "guesses": guesses, "length": effective_len}


def train_rl_comparison(algo: str, steps: int = 90, group_size: int = 6, seed: int = 7) -> dict[str, Any]:
    """Train TinyNumberSearchPolicy cleanly under 'REINFORCE', 'GRPO', or 'DrGRPO'."""
    torch.manual_seed(seed)
    random.seed(seed)
    policy = TinyNumberSearchPolicy()
    opt = torch.optim.Adam(policy.parameters(), lr=0.05)

    solved_hist: list[float] = []
    skipped_degenerate = 0
    avg_len_hist: list[float] = []

    updates_done = 0
    attempts = 0
    while updates_done < steps and attempts < steps * 3:
        attempts += 1
        target = random.randint(0, 7)
        group = [_run_number_search_episode(policy, target, max_turns=3) for _ in range(group_size)]
        rewards = [ep["reward"] for ep in group]
        lengths = [ep["length"] for ep in group]

        if algo in {"GRPO", "DrGRPO"} and is_degenerate_group(rewards):
            skipped_degenerate += 1
            if algo == "DrGRPO":
                # DAPO Dynamic Sampling: keep resampling non-degenerate groups instead of wasting steps
                continue
            solved_hist.append(sum(1 for ep in group if ep["solved"]) / group_size)
            avg_len_hist.append(sum(lengths) / len(lengths))
            updates_done += 1
            continue

        solved_hist.append(sum(1 for ep in group if ep["solved"]) / group_size)
        avg_len_hist.append(sum(lengths) / len(lengths))

        if algo == "REINFORCE":
            advs = [r - 0.45 for r in rewards]
        elif algo == "GRPO":
            advs = compute_grpo_advantages(rewards, lengths)
        else:  # DrGRPO: unbiased R_i - mean(R) with constant token budget=1 (no /std, no /|y_i|)
            advs = compute_drgrpo_advantages(rewards, max_budget=1)

        loss_terms = []
        for ep, adv in zip(group, advs):
            # Only assistant action logprobs enter loss (env hints 8/9 never appear in logprobs!)
            ep_logp = torch.stack(ep["logprobs"]).sum()
            loss_terms.append(-adv * ep_logp)
        loss = torch.stack(loss_terms).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        updates_done += 1

    early = sum(solved_hist[:15]) / max(1, len(solved_hist[:15]))
    late = sum(solved_hist[-15:]) / max(1, len(solved_hist[-15:]))
    return {
        "algo": algo,
        "early_solve_rate": round(early, 3),
        "late_solve_rate": round(late, 3),
        "skipped_degenerate_groups": skipped_degenerate,
        "mean_turns_late": round(sum(avg_len_hist[-15:]) / max(1, len(avg_len_hist[-15:])), 2),
    }


async def simulate_async_rollout_pool(max_staleness: int = 2) -> dict[str, Any]:
    """Bounded-staleness asyncio.Queue rollout trainer (scottyrl / AReaL pattern)."""
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=4)
    accepted = 0
    dropped_stale = 0
    trainer_version = 4

    async def producer() -> None:
        for idx, roll_ver in enumerate([1, 2, 3, 4, 1, 3, 4, 4]):
            await queue.put({"id": idx, "policy_version": roll_ver, "per_token_ratio": 1.05})
        await queue.put({"id": -1})  # sentinel

    async def consumer() -> None:
        nonlocal accepted, dropped_stale
        while True:
            item = await queue.get()
            if item["id"] == -1:
                break
            staleness = trainer_version - item["policy_version"]
            if staleness > max_staleness:
                dropped_stale += 1
            else:
                accepted += 1

    await asyncio.gather(producer(), consumer())
    unclipped_80 = round(trajectory_is_product(1.05, 80), 2)
    clipped_val = float(torch.clamp(torch.tensor(1.05**5), 0.8, 1.2).item())
    return {
        "accepted_rollouts": accepted,
        "dropped_stale_rollouts": dropped_stale,
        "unclipped_seq80_ratio": unclipped_80,
        "ppo_clipped_ratio": round(clipped_val, 2),
    }


# ---------------------------------------------------------------------------
# Live Runners (Parts A, B, C)
# ---------------------------------------------------------------------------


def make_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=CHAT_MODEL)


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            str(item["text"]) if isinstance(item, dict) and "text" in item else str(item)
            for item in content
            if isinstance(item, str) or (isinstance(item, dict) and "text" in item)
        )
    return str(content)


def run_part_a_sft_masking_seq_ext_and_tito() -> dict[str, Any]:
    """Verify off-by-one loss masking, Sequence Extension <think> break, and TITO drift."""
    print("\n=== Part A: Trajectory Loss Masking, Sequence Extension & TITO Identity ===")
    turns = [
        ("system", [100, 101]),
        ("user", [200, 201, 202]),
        ("assistant", [300, 301, 302]),
        ("env", [400, 401, 402]),
        ("assistant", [303, 304]),
    ]
    masked = build_masked_trajectory_targets(turns)
    print(f"Total Tokens=13 -> input/target pairs={len(masked['input_ids'])}, assistant_loss_tokens(m_t=1)={masked['assistant_token_count']}")
    print(f"Loss Mask Vector        : {masked['loss_mask']}")

    t1_full = [100, 101, 200, 900, 901, 300, 301]  # includes <think> [900, 901]
    t2_cont = t1_full + [400, 302]
    t2_stripped = [100, 101, 200, 300, 301, 400, 302]  # Qwen-style stripped <think>!
    clean_ext = not detect_sequence_extension_break(t1_full, t2_cont)
    broken_ext = detect_sequence_extension_break(t1_full, t2_stripped)
    print(f"Sequence Extension      : intact_prefix={clean_ext} | <think>_stripped_break={broken_ext}")

    # TITO vs naive string retokenization drift
    rollout_ids = [15, 24, 99]  # e.g., [" ", "def", "foo"]
    drift = verify_tito_identity(rollout_ids, " deffoo", lambda _s: [15, 888])
    print(f"TITO vs Retokenization  : exact_match={drift['tito_exact_match']} (len {drift['rollout_len']} -> {drift['retokenized_len']})")
    return {
        "masked_assistant_tokens": masked["assistant_token_count"],
        "think_strip_broke_seq_ext": broken_ext,
        "tito_drift_caught": not drift["tito_exact_match"],
    }


def run_part_b_pytorch_rl_shootout() -> dict[str, Any]:
    """Compare REINFORCE, GRPO, and DrGRPO (+ DAPO dynamic sampling) on TinyNumberSearchPolicy."""
    print("\n=== Part B: PyTorch Number-Search RL (REINFORCE vs. GRPO vs. DrGRPO) ===")
    grpo_ex = compute_grpo_advantages([1.0, 0.0, 0.0], [2, 2, 6])
    drgrpo_ex = compute_drgrpo_advantages([1.0, 0.0, 0.0], max_budget=6)
    print(f"Length Bias Contrast    : GRPO wrong-short vs wrong-long = {round(grpo_ex[1], 3)} vs {round(grpo_ex[2], 3)} (asymmetric!)")
    print(f"DrGRPO Unbiased         : wrong-short vs wrong-long = {round(drgrpo_ex[1], 3)} vs {round(drgrpo_ex[2], 3)} (equal!)")

    runs = {}
    for algo in ("REINFORCE", "GRPO", "DrGRPO"):
        res = train_rl_comparison(algo, steps=90, group_size=6, seed=42)
        runs[algo] = res
        print(
            f"  {algo:<10} -> early_solve={res['early_solve_rate']:.3f} -> late_solve={res['late_solve_rate']:.3f} "
            f"| skipped_degen={res['skipped_degenerate_groups']} | mean_turns={res['mean_turns_late']}"
        )
    return runs


def run_part_c_async_staleness_and_composer_feedback() -> dict[str, Any]:
    """Run async stale rollout queue + Composer 2.5 turn-level textual critique via Gemini."""
    print("\n=== Part C: Async RL Staleness + Composer 2.5 Turn-Level Textual Critique ===")
    async_res = asyncio.run(simulate_async_rollout_pool(max_staleness=2))
    print(
        f"Async Queue (stale<=2)  : accepted={async_res['accepted_rollouts']}, dropped_stale={async_res['dropped_stale_rollouts']} "
        f"| unclipped seq80 IS={async_res['unclipped_seq80_ratio']} vs PPO clip={async_res['ppo_clipped_ratio']}"
    )

    failing_traj = (
        "Target=5. Turn 0 guessed 3 -> env returned HINT_HIGHER (search > 3).\n"
        "Turn 1 guessed 1 -> env returned HINT_HIGHER.\n"
        "Turn 2 guessed 2 -> FAILED (scalar reward = 0)."
    )
    critique = _extract_text(
        make_llm().invoke(
            [
                SystemMessage(content="Act as Composer 2.5 targeted turn-level feedback teacher. Be concise (<=25 words)."),
                HumanMessage(content=f"Pinpoint which exact turn contradicted environment feedback and what teacher KL should reinforce:\n{failing_traj}"),
            ]
        ).content
    ).strip()
    print(f"Composer Text Feedback  : {critique[:160]}")
    return {"async_stats": async_res, "composer_feedback_preview": critique[:100]}


def main() -> None:
    part_a = run_part_a_sft_masking_seq_ext_and_tito()
    part_b = run_part_b_pytorch_rl_shootout()
    part_c = run_part_c_async_staleness_and_composer_feedback()
    print("\n=== Evaluation Summary ===")
    print(json.dumps({"part_a": part_a, "part_b": part_b, "part_c": part_c}, indent=2))


if __name__ == "__main__":
    main()

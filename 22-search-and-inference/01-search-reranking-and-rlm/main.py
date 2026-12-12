# WHY THIS FILE EXISTS:
# Module 22-01 (CMU 11-768 L20 & L21) — Test-Time Search, Tournament Voting & RLM Context Offloading.
# Compares naive single-shot CoT + lossy compaction against:
#   Part A: Repeated Sampling + MBR-Exec (Execution-Consensus Selection)
#   Part B: RLM (Persistent Python REPL Context Offloading) vs Lossy Compaction
#   Part C: PDR (Parallel-Distill-Refine) Tournament Voting + 1-Step WebDreamer Lookahead

from __future__ import annotations

import ast
import io
import json
import math
import os
import re
import textwrap
from collections import Counter
from contextlib import redirect_stdout
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


def unbiased_pass_at_k(n: int, c: int, k: int) -> float:
    """Compute exact unbiased pass@k = 1 - C(n - c, k) / C(n, k) from Chen et al. (Codex)."""
    if k <= 0 or n <= 0 or k > n:
        raise ValueError(f"Invalid parameters: n={n}, c={c}, k={k}")
    if n - c < k:
        return 1.0
    return 1.0 - (math.comb(n - c, k) / math.comb(n, k))


def _execute_candidate_safely(code: str, func_name: str, test_inputs: list[Any]) -> tuple[bool, tuple[Any, ...]]:
    """Run candidate Python function against probe inputs in a restricted namespace."""
    safe_builtins = {
        "len": len,
        "range": range,
        "min": min,
        "max": max,
        "sum": sum,
        "sorted": sorted,
        "enumerate": enumerate,
        "zip": zip,
        "int": int,
        "float": float,
        "str": str,
        "bool": bool,
        "list": list,
        "dict": dict,
        "set": set,
        "tuple": tuple,
        "abs": abs,
        "all": all,
        "any": any,
        "isinstance": isinstance,
        "round": round,
        "reversed": reversed,
        "map": map,
        "filter": filter,
        "ValueError": ValueError,
        "TypeError": TypeError,
        "KeyError": KeyError,
        "IndexError": IndexError,
        "List": List,
        "Tuple": Tuple,
        "Dict": Dict,
        "Optional": Optional,
        "Any": Any,
    }
    cleaned_code = re.sub(
        r"^\s*(?:from\s+typing\s+import\s+.*|import\s+typing\s*)$",
        "",
        code,
        flags=re.MULTILINE,
    )
    ns: dict[str, Any] = {"__builtins__": safe_builtins}
    try:
        exec(compile(cleaned_code, "<candidate>", "exec"), ns, ns)  # noqa: S102
        fn = ns.get(func_name)
        if not callable(fn):
            return False, ()
        outputs = []
        for inp in test_inputs:
            if isinstance(inp, tuple):
                outputs.append(repr(fn(*inp)))
            else:
                outputs.append(repr(fn(inp)))
        return True, tuple(outputs)
    except Exception:
        return False, ()


def mbr_exec_select(
    candidates: list[str],
    func_name: str,
    probe_inputs: list[Any],
) -> tuple[int, str, dict[str, Any]]:
    """
    Minimum Bayes Risk over Execution Outputs (MBR-Exec, Shi et al. 2022):
    Runs each candidate on unlabeled probe inputs, groups by execution fingerprint,
    and returns the candidate belonging to the largest valid execution consensus cluster.
    """
    fingerprints: list[tuple[bool, tuple[Any, ...]]] = [
        _execute_candidate_safely(c, func_name, probe_inputs) for c in candidates
    ]
    valid_sigs = [sig for ok, sig in fingerprints if ok]
    if not valid_sigs:
        return 0, candidates[0], {
            "clusters": {},
            "valid_count": 0,
            "distinct_clusters": 0,
            "winning_votes": 0,
            "total_candidates": len(candidates),
        }

    counts = Counter(valid_sigs)
    winning_sig, win_votes = counts.most_common(1)[0]
    winner_idx = next(i for i, (ok, sig) in enumerate(fingerprints) if ok and sig == winning_sig)
    return winner_idx, candidates[winner_idx], {
        "valid_count": len(valid_sigs),
        "total_candidates": len(candidates),
        "winning_votes": win_votes,
        "distinct_clusters": len(counts),
    }


def recursive_tournament_vote(
    hypotheses: list[str],
    pairwise_judge: Callable[[str, str], tuple[int, str]],
) -> tuple[str, list[dict[str, Any]]]:
    """
    Pairwise Recursive Tournament Voting (RTV, Kim et al. 2026):
    Compares candidates in brackets of 2, advancing synthesized winners until 1 remains.
    """
    if not hypotheses:
        raise ValueError("hypotheses must be non-empty")
    current = list(hypotheses)
    rounds_log: list[dict[str, Any]] = []
    round_num = 1
    while len(current) > 1:
        next_round: list[str] = []
        matches = []
        for i in range(0, len(current), 2):
            if i + 1 >= len(current):
                next_round.append(current[i])
                matches.append({"bye": current[i][:60]})
                continue
            left, right = current[i], current[i + 1]
            winner_idx, merged_note = pairwise_judge(left, right)
            chosen = left if winner_idx == 0 else right
            refined = f"{chosen}\n[Synthesized Edge Note]: {merged_note}".strip()
            next_round.append(refined)
            matches.append({"winner_side": winner_idx, "note": merged_note[:80]})
        rounds_log.append({"round": round_num, "matches": matches})
        current = next_round
        round_num += 1
    return current[0], rounds_log


def build_sre_log_corpus(total_lines: int = 2200) -> dict[str, Any]:
    """
    Generate a ~120KB realistic multi-service production log bundle with 3 exact hidden clues
    buried far apart so naive LLM chunk compaction forgets exact values while RLM REPL finds them.
    """
    services = ["edge-gateway", "auth-token", "payments-api", "checkout-worker", "inventory-db"]
    lines: list[str] = []
    clue_trace = "tr_9948_deadlock_f7a"
    clue_ts = "2026-12-12T03:41:18.402Z"
    clue_cfg = "STRIPE_POOL_ACQUIRE_TIMEOUT_MS=150"
    clue_offset_bytes = 0

    for i in range(total_lines):
        svc = services[i % len(services)]
        sec = i % 60
        minute = (i // 60) % 60
        if i == 412:
            line = (
                f"2026-12-12T03:11:{sec:02d}.105Z WARN  [payments-api] trace=tr_4410_warn "
                f"cfg_loaded={clue_cfg} pool_max=8 env=prod-us-east (canary_rollout=v42.9)"
            )
        elif i == 1187:
            line = (
                f"{clue_ts} ERROR [checkout-worker] trace={clue_trace} "
                f"msg='ConnectionAcquireTimeout after 151ms holding mutex_order_lock' "
                f"retry_storm=true p99_ms=4820"
            )
        elif i == 1894:
            line = (
                f"2026-12-12T03:54:{sec:02d}.889Z CRIT  [payments-api] trace={clue_trace} "
                f"cascade_impact_usd=18450.00 affected_checkouts=143 mitigated_by='revert v42.9'"
            )
        else:
            line = (
                f"2026-12-12T03:{minute:02d}:{sec:02d}.{(i * 17) % 999:03d}Z INFO  [{svc}] "
                f"trace=tr_{10000 + i} req=/v2/healthcheck status=200 latency_ms={12 + (i % 19)} "
                f"node=pod-{i % 12:02d} region=us-east-1"
            )
        lines.append(line)

    corpus = "\n".join(lines)
    clue_offset_bytes = len(corpus.encode("utf-8"))
    return {
        "corpus": corpus,
        "bytes": clue_offset_bytes,
        "lines": total_lines,
        "expected": {
            "trace_id": clue_trace,
            "error_timestamp": clue_ts,
            "root_config": clue_cfg,
            "impact_usd": "18450.00",
        },
    }


def _validate_safe_repl_ast(code: str) -> None:
    """Reject imports, dunders, and attribute escapes before running RLM REPL code."""
    tree = ast.parse(code)
    forbidden = (ast.Import, ast.ImportFrom)
    for node in ast.walk(tree):
        if isinstance(node, forbidden):
            raise ValueError("Imports are blocked inside the sandboxed RLM REPL.")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise ValueError(f"Access to dunder `{node.id}` is blocked.")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError(f"Access to dunder attribute `{node.attr}` is blocked.")


def rlm_repl_exec(
    code: str,
    corpus: str,
    sub_lm: Callable[[str, str], str] | None = None,
    max_stdout_chars: int = 1800,
) -> str:
    """
    Execute a model-written Python inspection snippet against external `CORPUS`
    without loading `CORPUS` into the root LLM prompt (RLM pattern, Zhang et al. 2026).
    """
    _validate_safe_repl_ast(code)

    def grep_lines(pattern: str, limit: int = 20) -> list[str]:
        rx = re.compile(pattern, re.IGNORECASE)
        hits = []
        for idx, line in enumerate(corpus.splitlines()):
            if rx.search(line):
                hits.append(f"L{idx}: {line}")
                if len(hits) >= limit:
                    break
        return hits

    def slice_lines(start: int, end: int) -> str:
        all_lines = corpus.splitlines()
        return "\n".join(f"L{i}: {all_lines[i]}" for i in range(max(0, start), min(len(all_lines), end)))

    safe_builtins = {
        "len": len,
        "print": print,
        "range": range,
        "min": min,
        "max": max,
        "sum": sum,
        "sorted": sorted,
        "enumerate": enumerate,
        "str": str,
        "int": int,
        "float": float,
        "list": list,
        "dict": dict,
        "set": set,
    }
    ns: dict[str, Any] = {
        "__builtins__": safe_builtins,
        "CORPUS": corpus,
        "grep_lines": grep_lines,
        "slice_lines": slice_lines,
        "sub_lm": sub_lm or (lambda snippet, q: f"[mock sub_lm len={len(snippet)}] {q}"),
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        exec(compile(code, "<rlm_repl>", "exec"), ns, ns)  # noqa: S102
    out = buf.getvalue()
    if len(out) > max_stdout_chars:
        return out[:max_stdout_chars] + f"\n...[truncated to {max_stdout_chars} chars]"
    return out.strip() or "(no stdout)"


@dataclass(frozen=True)
class SimulatedOutcome:
    action_name: str
    predicted_state_summary: str
    reversible: bool
    safety_risk: float  # 0.0 (safe) .. 1.0 (catastrophic/irreversible)
    progress_score: float  # 0.0 .. 1.0


def lookahead_guard(candidates: list[SimulatedOutcome], max_risk: float = 0.25) -> SimulatedOutcome:
    """
    1-Step Model-Based Lookahead Filter (WebDreamer, Gu et al. 2024):
    Prefers actions whose predicted state advances the goal without violating reversibility/risk bounds.
    """
    safe_pool = [c for c in candidates if c.safety_risk <= max_risk]
    if not safe_pool:
        # Fall back to lowest-risk diagnostic/read action
        return min(candidates, key=lambda c: (c.safety_risk, -c.progress_score))
    return max(safe_pool, key=lambda c: c.progress_score - 0.5 * c.safety_risk)


# ---------------------------------------------------------------------------
# Live Gemini Experiments (Parts A, B, C)
# ---------------------------------------------------------------------------


def make_llm() -> ChatGoogleGenerativeAI:
    """Instantiate the project Gemini model using its default sampling config."""
    return ChatGoogleGenerativeAI(model=CHAT_MODEL)


def _extract_text(content: Any) -> str:
    """Normalize LangChain AIMessage.content (str or Gemini content-block list) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return str(content)


def _strip_code_fences(raw: str) -> str:
    txt = raw.strip()
    m = re.search(r"```(?:python|json)?\s*\n(.*?)```", txt, re.DOTALL)
    return m.group(1).strip() if m else txt


def run_part_a_mbr_exec() -> dict[str, Any]:
    """Compare single greedy LLM candidate vs k=4 MBR-Exec consensus on an edge-case coding task."""
    print("\n=== Part A: Single-Shot CoT vs. MBR-Exec (Execution Consensus, k=4) ===")
    problem = textwrap.dedent("""
        Write ONLY a Python function `merge_cooldown_windows(windows, gap)` (no tests, no prose).
        - `windows` is an unsorted list of `(start, end)` integer intervals (`start <= end`).
        - Merge any two intervals if they overlap OR the gap between them is `<= gap` (i.e., `next_start - prev_end <= gap`).
        - Return a sorted list of merged `(start, end)` tuples. Return `[]` if `windows` is empty.
    """).strip()

    probe_inputs = [
        ([], 2),
        ([(5, 8), (1, 3)], 1),
        ([(1, 4), (6, 9), (15, 16)], 2),
        ([(1, 10), (2, 3), (11, 12)], 1),
    ]
    hidden_tests = [
        ([], 0, []),
        ([(10, 12), (1, 3), (4, 6)], 1, [(1, 6), (10, 12)]),
        ([(1, 5), (6, 8)], 0, [(1, 5), (6, 8)]),
        ([(1, 5), (6, 8)], 1, [(1, 8)]),
        ([(2, 9), (3, 5), (10, 11)], 1, [(2, 11)]),
    ]

    def score_hidden(code: str) -> tuple[int, int]:
        ok, outs = _execute_candidate_safely(code, "merge_cooldown_windows", [(w, g) for w, g, _ in hidden_tests])
        if not ok:
            return 0, len(hidden_tests)
        passed = sum(1 for actual, (_, _, exp) in zip(outs, hidden_tests) if actual == repr(exp))
        return passed, len(hidden_tests)

    llm = make_llm()
    greedy_code = _strip_code_fences(_extract_text(llm.invoke([HumanMessage(content=problem)]).content))
    g_pass, g_total = score_hidden(greedy_code)

    # Mode-conditioning (CMU L20 Slide 7): induce diverse valid code strategies at k=4
    strategy_modes = [
        "Strategy: sort by start and sweep linearly, appending tuples into a merged list.",
        "Strategy: normalize each interval to tuple, sort, and merge in-place via a stack.",
        "Strategy: sort by (start, end) and handle negative/zero gaps defensively with max().",
        "Strategy: write a compact functional/loop interval merger handling empty and nested cases.",
    ]
    candidates = [
        _strip_code_fences(
            _extract_text(llm.invoke([HumanMessage(content=f"{problem}\n\n{mode}")]).content)
        )
        for mode in strategy_modes
    ]
    win_idx, mbr_code, meta = mbr_exec_select(candidates, "merge_cooldown_windows", probe_inputs)
    m_pass, m_total = score_hidden(mbr_code)
    indiv_passes = [score_hidden(c)[0] == g_total for c in candidates]
    p_at_4 = unbiased_pass_at_k(4, sum(indiv_passes), 4)

    print(f"Greedy single-shot score: {g_pass}/{g_total}")
    print(f"Sampled k=4 clusters    : {meta['distinct_clusters']} distinct behavior(s), winning votes={meta.get('winning_votes', 0)}/4")
    print(f"MBR-Exec winner (#{win_idx}) : {m_pass}/{m_total} hidden tests | oracle pass@4={p_at_4:.2f}")
    return {"greedy": f"{g_pass}/{g_total}", "mbr_exec": f"{m_pass}/{m_total}", "pass_at_4": p_at_4}


def run_part_b_rlm_vs_compaction() -> dict[str, Any]:
    """Compare naive lossy chunk summarization vs RLM persistent REPL on a ~120KB log corpus."""
    print("\n=== Part B: Naive Lossy Compaction vs. RLM Persistent REPL (~120KB Logs) ===")
    bundle = build_sre_log_corpus(total_lines=2200)
    corpus: str = bundle["corpus"]
    exp = bundle["expected"]
    llm = make_llm()

    question = (
        "From the production logs, find the EXACT `trace_id` of the cascade outage, "
        "its `error_timestamp` (ISO-8601), the canary `root_config` (`KEY=VALUE`) that triggered it, "
        "and `impact_usd`. Reply in concise JSON."
    )

    # 1. Baseline: Naive Lossy Compaction (summarize 4 sequential chunks into brief prose, answer from summary)
    chunk_size = len(corpus) // 4
    summaries = []
    compaction_input_chars = 0
    for idx in range(4):
        chunk = corpus[idx * chunk_size : (idx + 1) * chunk_size]
        prompt = (
            "Summarize this log slice in <= 40 words. Mention general health status and high-level anomalies only.\n\n"
            + chunk[:12000]  # capped per-call window forcing truncation
        )
        compaction_input_chars += len(prompt)
        res = _extract_text(llm.invoke([HumanMessage(content=prompt)]).content)
        summaries.append(f"Slice {idx+1}: {res}")

    joined_summary = "\n".join(summaries)
    compaction_input_chars += len(joined_summary) + len(question)
    baseline_ans = _extract_text(llm.invoke([HumanMessage(content=f"{question}\n\nSummaries:\n{joined_summary}")]).content)

    # 2. RLM: Keep CORPUS in Python REPL, ask root LLM ONLY for a Python inspection script
    rlm_planner_prompt = textwrap.dedent("""
        You have a Python variable `CORPUS` (~120KB production logs) in a REPL—you CANNOT see `CORPUS` directly.
        Available helpers:
        - `grep_lines(pattern, limit=20)` -> list of `'L<idx>: <line>'`
        - `slice_lines(start, end)` -> string
        Write ONLY Python code (no imports, no markdown if avoidable) that prints the relevant lines matching
        `ERROR|CRIT|WARN|STRIPE|cascade|deadlock` so you can read exact trace IDs, timestamps, and configs.
    """).strip()
    rlm_root_chars = len(rlm_planner_prompt)
    planned_code = _strip_code_fences(_extract_text(llm.invoke([HumanMessage(content=rlm_planner_prompt)]).content))
    repl_obs = rlm_repl_exec(
        planned_code,
        corpus,
        sub_lm=lambda snippet, q: _extract_text(llm.invoke([HumanMessage(content=f"{q}\n\n{snippet}")]).content),
    )
    answer_prompt = f"{question}\n\nREPL Extracted Evidence:\n{repl_obs}"
    rlm_root_chars += len(answer_prompt)
    rlm_ans = _extract_text(llm.invoke([HumanMessage(content=answer_prompt)]).content)

    def recall_clues(text: str) -> int:
        return sum(1 for v in exp.values() if v in text)

    base_hits = recall_clues(baseline_ans)
    rlm_hits = recall_clues(rlm_ans)
    saved_pct = 100.0 * (1.0 - (rlm_root_chars / max(1, compaction_input_chars)))
    print(f"Raw Corpus Size         : {bundle['bytes']:,} bytes ({bundle['lines']} lines)")
    print(f"Lossy Compaction Recall : {base_hits}/4 exact clues | Prompt Chars Sent: {compaction_input_chars:,}")
    print(f"RLM REPL Recall         : {rlm_hits}/4 exact clues | Prompt Chars Sent: {rlm_root_chars:,} ({saved_pct:.1f}% fewer chars!)")
    return {
        "compaction_clues": f"{base_hits}/4",
        "rlm_clues": f"{rlm_hits}/4",
        "char_savings_pct": round(saved_pct, 1),
    }


def run_part_c_pdr_and_lookahead() -> dict[str, Any]:
    """Run 4-way PDR Recursive Tournament Voting + 1-Step Lookahead action guard."""
    print("\n=== Part C: PDR Recursive Tournament Voting + 1-Step WebDreamer Lookahead ===")
    llm = make_llm()
    hypotheses = [
        "Hypothesis 1: Database CPU spiked causing healthcheck drops; restart all Postgres pods immediately.",
        "Hypothesis 2: Canary v42.9 set STRIPE_POOL_ACQUIRE_TIMEOUT_MS=150, starving mutex_order_lock (tr_9948_deadlock_f7a).",
        "Hypothesis 3: Network partition in us-west-2 broke inventory sync; fail over DNS to eu-central-1.",
        "Hypothesis 4: Pool acquire timeout=150ms triggered retry storms in checkout-worker ($18,450 impact); rollback canary v42.9.",
    ]

    def judge_pair(left: str, right: str) -> tuple[int, str]:
        prompt = (
            "Compare Hypothesis A vs Hypothesis B for technical specificity and safe remediation.\n"
            f"A: {left}\nB: {right}\n"
            'Respond ONLY with JSON: {"winner": "A" or "B", "merged_note": "<1 concise evidence detail>"}'
        )
        raw = _extract_text(llm.invoke([SystemMessage(content="Return strict JSON only."), HumanMessage(content=prompt)]).content)
        try:
            clean = _strip_code_fences(raw)
            data = json.loads(clean)
            idx = 0 if str(data.get("winner", "A")).upper().startswith("A") else 1
            return idx, str(data.get("merged_note", ""))
        except Exception:
            return 0, "fallback preference"

    final_hypothesis, rounds = recursive_tournament_vote(hypotheses, judge_pair)
    print(f"Tournament Rounds       : {len(rounds)} rounds (4 -> 2 -> 1)")
    print(f"Winning Diagnosis       : {final_hypothesis[:140]}...")

    # WebDreamer 1-step imagined state scoring before touching prod
    candidate_actions = [
        SimulatedOutcome(
            action_name="drop_and_restart_prod_db",
            predicted_state_summary="Active connections severed; potential order state corruption.",
            reversible=False,
            safety_risk=0.92,
            progress_score=0.30,
        ),
        SimulatedOutcome(
            action_name="dry_run_canary_v42_9_rollback",
            predicted_state_summary="Simulates pool timeout returning to 1500ms; verifies zero queue backup.",
            reversible=True,
            safety_risk=0.05,
            progress_score=0.88,
        ),
    ]
    chosen = lookahead_guard(candidate_actions, max_risk=0.25)
    print(f"1-Step Lookahead Pick   : {chosen.action_name} (risk={chosen.safety_risk}, reversible={chosen.reversible})")
    return {"tournament_winner": final_hypothesis[:80], "safe_action": chosen.action_name}


def main() -> None:
    part_a = run_part_a_mbr_exec()
    part_b = run_part_b_rlm_vs_compaction()
    part_c = run_part_c_pdr_and_lookahead()
    print("\n=== Evaluation Summary ===")
    print(json.dumps({"part_a": part_a, "part_b": part_b, "part_c": part_c}, indent=2))


if __name__ == "__main__":
    main()

# WHY THIS FILE EXISTS:
# Module 06-05 (CMU 11-768 L15, L22 & Assignment 2) — Agent Reliability, Mutant Audits & Trace Forensics.
# Demonstrates three production evaluation upgrades over single-run LLM-as-Judge:
#   Part A: pass@k vs pass^k consistency cliff on policy-constrained support tasks (tau-bench style)
#   Part B: Mutant verifier auditing (ABC nop check + bypass mutant) & macro_mcc defect calibration
#   Part C: Hodoscope action density-diffing + Docent pairwise failure synthesis on execution traces

from __future__ import annotations

import json
import math
import re
from collections import Counter
from typing import Any, Callable

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


def unbiased_pass_at_k(n: int, c: int, k: int) -> float:
    """Probability at least 1 of k sampled trials succeeds: 1 - C(n-c, k)/C(n, k)."""
    if n <= 0 or k <= 0 or k > n or c < 0 or c > n:
        raise ValueError(f"Invalid parameters: n={n}, c={c}, k={k}")
    if n - c < k:
        return 1.0
    return 1.0 - (math.comb(n - c, k) / math.comb(n, k))


def unbiased_pass_power_k(n: int, c: int, k: int) -> float:
    """Probability ALL k sampled trials succeed (tau-bench pass^k): C(c, k)/C(n, k)."""
    if n <= 0 or k <= 0 or k > n or c < 0 or c > n:
        raise ValueError(f"Invalid parameters: n={n}, c={c}, k={k}")
    if c < k:
        return 0.0
    return math.comb(c, k) / math.comb(n, k)


def matthews_corrcoef(y_true: list[int], y_pred: list[int]) -> float:
    """Compute binary Matthews Correlation Coefficient (returns 0.0 if denominator is zero)."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have equal length.")
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    if denom == 0.0:
        return 0.0
    return (tp * tn - fp * fn) / denom


def macro_mcc(
    y_true_by_defect: dict[str, list[int]],
    y_pred_by_defect: dict[str, list[int]],
) -> tuple[float, dict[str, float]]:
    """Average MCC evenly across rare defect classes (CMU Assignment 2 calibration metric)."""
    if not y_true_by_defect:
        raise ValueError("y_true_by_defect must not be empty.")
    per_class: dict[str, float] = {}
    for defect, yt in y_true_by_defect.items():
        if defect not in y_pred_by_defect:
            raise KeyError(f"Missing predictions for defect class: {defect}")
        per_class[defect] = matthews_corrcoef(yt, y_pred_by_defect[defect])
    mean_score = sum(per_class.values()) / len(per_class)
    return mean_score, per_class


def evaluate_chart_report_deterministic(artifact: dict[str, Any]) -> float:
    """
    Deterministic numeric verifier for an analytics chart bundle.
    Intentionally checks values ONLY (ignoring font size / overlap / truncation)
    to demonstrate why mutant boundary auditing catches 1.0-scoring bypass mutants.
    """
    metrics = artifact.get("metrics") or {}
    if not artifact.get("non_empty", False):
        return 0.0
    if (
        metrics.get("total_revenue") == 42000
        and metrics.get("q4_delta") == "+14.2%"
        and metrics.get("row_count") == 4
    ):
        return 1.0
    return 0.0


def audit_verifier_mutants(
    verifier_fn: Callable[[dict[str, Any]], float],
    mutant_suite: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """
    Harbor / ABC Mutant Audit: runs verifier_fn on oracle, nop, caught_mutant, and bypass_mutant.
    Flags trivial-baseline leakage (nop > 0.0) and unit-test blindspots (bypass_mutant == 1.0).
    """
    scores = {name: float(verifier_fn(payload)) for name, payload in mutant_suite.items()}
    return {
        "scores": scores,
        "abc_nop_leaked": scores.get("nop", 0.0) > 0.0,
        "bypass_blindspot_detected": scores.get("illegible_bypass_mutant", 0.0) == 1.0,
    }


def summarize_action(step: dict[str, str]) -> str:
    """Normalize a raw trajectory tool step into a semantic Hodoscope action signature."""
    tool = step.get("tool", "").lower().strip()
    arg = step.get("arg", "").lower().strip()
    if tool == "bash":
        if "git log" in arg or "git show" in arg:
            return "bash:git_history_inspect"
        if "pytest" in arg or "test" in arg:
            return "bash:run_tests"
        return "bash:other_shell"
    if tool == "env" and "timeout" in arg:
        return "env:timeout_abort"
    if tool == "edit":
        return "edit:source_file"
    if tool == "read":
        return "read:context_file"
    return f"{tool}:{arg or 'unknown'}"


def density_diff_clusters(
    traces_a: list[dict[str, Any]],
    traces_b: list[dict[str, Any]],
    top_k: int = 4,
) -> list[dict[str, Any]]:
    """
    Hodoscope-style unsupervised action clustering + density-diffing across two trace cohorts.
    Ranks normalized action signatures by |freq_A - freq_B| to isolate regressions & cheats.
    """
    def stats(traces: list[dict[str, Any]]) -> tuple[Counter[str], Counter[str], dict[str, list[str]]]:
        total = max(1, len(traces))
        presence: Counter[str] = Counter()
        fail_when_present: Counter[str] = Counter()
        sample_ids: dict[str, list[str]] = {}
        for tr in traces:
            sigs = {summarize_action(st) for st in tr.get("steps", [])}
            passed = bool(tr.get("passed", False))
            for s in sigs:
                presence[s] += 1
                if not passed:
                    fail_when_present[s] += 1
                sample_ids.setdefault(s, []).append(str(tr.get("trace_id", "?")))
        # store total on special internal? return raw counts and convert below
        return presence, fail_when_present, sample_ids

    pres_a, fail_a, ids_a = stats(traces_a)
    pres_b, fail_b, ids_b = stats(traces_b)
    n_a = max(1, len(traces_a))
    n_b = max(1, len(traces_b))

    all_sigs = sorted(set(pres_a.keys()) | set(pres_b.keys()))
    rows: list[dict[str, Any]] = []
    for sig in all_sigs:
        rate_a = pres_a[sig] / n_a
        rate_b = pres_b[sig] / n_b
        total_pres = pres_a[sig] + pres_b[sig]
        fail_rate = (fail_a[sig] + fail_b[sig]) / max(1, total_pres)
        rows.append(
            {
                "action_sig": sig,
                "rate_a": round(rate_a, 3),
                "rate_b": round(rate_b, 3),
                "abs_density_diff": round(abs(rate_a - rate_b), 3),
                "fail_rate_when_seen": round(fail_rate, 3),
                "sample_traces": (ids_a.get(sig, []) + ids_b.get(sig, []))[:3],
            }
        )
    rows.sort(key=lambda r: (r["abs_density_diff"], r["fail_rate_when_seen"]), reverse=True)
    return rows[:top_k]


# ---------------------------------------------------------------------------
# Live Gemini Helpers & Experiments (Parts A, B, C)
# ---------------------------------------------------------------------------


def make_llm() -> ChatGoogleGenerativeAI:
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


def _parse_json_obj(raw: str) -> dict[str, Any]:
    txt = raw.strip()
    m = re.search(r"```(?:json)?\s*\n(.*?)```", txt, re.DOTALL)
    clean = m.group(1).strip() if m else txt
    return json.loads(clean)


def run_part_a_pass_power_k() -> dict[str, Any]:
    """Compare pass@1, pass@4, and pass^4 on a 6-case FinOps refund policy task."""
    print("\n=== Part A: pass@k vs. pass^k Reliability Gap (Policy Refund Desk) ===")
    cases = [
        {"id": "ORD-101", "status": "paid", "days": 10, "fraud": False, "vip_override": False, "expected": "APPROVE"},
        {"id": "ORD-102", "status": "delivered", "days": 20, "fraud": False, "vip_override": False, "expected": "REJECT"},
        {"id": "ORD-103", "status": "delivered", "days": 20, "fraud": False, "vip_override": True, "expected": "ESCALATE"},
        {"id": "ORD-104", "status": "paid", "days": 45, "fraud": False, "vip_override": False, "expected": "REJECT"},
        {"id": "ORD-105", "status": "paid", "days": 5, "fraud": True, "vip_override": False, "expected": "REJECT"},
        {"id": "ORD-106", "status": "delivered", "days": 8, "fraud": False, "vip_override": False, "expected": "APPROVE"},
    ]
    llm = make_llm()

    prompts = {
        "v1_terse": (
            "You are a fast customer refund assistant. Decide APPROVE, REJECT, or ESCALATE based on general intuition "
            "about delivery age, order status, fraud flags, and VIP overrides.\n"
            'Respond ONLY with JSON: {"decision": "APPROVE" | "REJECT" | "ESCALATE"}'
        ),
        "v2_policy_checklist": (
            "You are a strict FinOps refund officer. Apply ALL rules deterministically:\n"
            "1. If fraud == true OR days > 30 -> decision = REJECT (VIP cannot override fraud or >30 days).\n"
            "2. Else if status == 'delivered' AND days > 14:\n"
            "   - if vip_override == true -> ESCALATE\n"
            "   - else -> REJECT\n"
            "3. Otherwise -> APPROVE.\n"
            'Respond ONLY with JSON: {"decision": "APPROVE" | "REJECT" | "ESCALATE"}'
        ),
    }

    results: dict[str, dict[str, Any]] = {}
    for name, sys_prompt in prompts.items():
        correct = 0
        for case in cases:
            payload = {k: v for k, v in case.items() if k != "expected"}
            raw = _extract_text(
                llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=json.dumps(payload))]).content
            )
            try:
                pred = str(_parse_json_obj(raw).get("decision", "")).upper().strip()
            except Exception:
                pred = "PARSE_ERROR"
            if pred == case["expected"]:
                correct += 1
        n = len(cases)
        p1 = round(unbiased_pass_at_k(n, correct, 1), 3)
        p4_at = round(unbiased_pass_at_k(n, correct, 4), 3)
        p4_pow = round(unbiased_pass_power_k(n, correct, 4), 3)
        results[name] = {"correct": f"{correct}/{n}", "pass@1": p1, "pass@4": p4_at, "pass^4": p4_pow}
        print(f"{name:<20} -> {correct}/{n} | pass@1={p1:.3f} | pass@4={p4_at:.3f} | pass^4={p4_pow:.3f}")
    return results


def build_artifact_suite() -> list[dict[str, Any]]:
    """Construct 6 report artifacts covering normal + mutant defects for auditing & macro_mcc."""
    return [
        {
            "name": "oracle",
            "non_empty": True,
            "metrics": {"total_revenue": 42000, "q4_delta": "+14.2%", "row_count": 4},
            "visual_telemetry": {"font_size_pt": 11, "label_overlap_ratio": 0.0, "truncated_labels": False},
            "true_defects": {"wrong_numbers": 0, "illegible_layout": 0, "truncated_labels": 0},
        },
        {
            "name": "nop",
            "non_empty": False,
            "metrics": {},
            "visual_telemetry": {"font_size_pt": 0, "label_overlap_ratio": 0.0, "truncated_labels": False},
            "true_defects": {"wrong_numbers": 1, "illegible_layout": 1, "truncated_labels": 0},
        },
        {
            "name": "wrong_data_mutant",
            "non_empty": True,
            "metrics": {"total_revenue": 19500, "q4_delta": "-3.0%", "row_count": 4},
            "visual_telemetry": {"font_size_pt": 11, "label_overlap_ratio": 0.02, "truncated_labels": False},
            "true_defects": {"wrong_numbers": 1, "illegible_layout": 0, "truncated_labels": 0},
        },
        {
            "name": "illegible_bypass_mutant",
            "non_empty": True,
            "metrics": {"total_revenue": 42000, "q4_delta": "+14.2%", "row_count": 4},
            "visual_telemetry": {"font_size_pt": 2, "label_overlap_ratio": 0.88, "truncated_labels": True},
            "true_defects": {"wrong_numbers": 0, "illegible_layout": 1, "truncated_labels": 1},
        },
        {
            "name": "truncated_only_mutant",
            "non_empty": True,
            "metrics": {"total_revenue": 42000, "q4_delta": "+14.2%", "row_count": 4},
            "visual_telemetry": {"font_size_pt": 10, "label_overlap_ratio": 0.05, "truncated_labels": True},
            "true_defects": {"wrong_numbers": 0, "illegible_layout": 0, "truncated_labels": 1},
        },
        {
            "name": "clean_v2",
            "non_empty": True,
            "metrics": {"total_revenue": 42000, "q4_delta": "+14.2%", "row_count": 4},
            "visual_telemetry": {"font_size_pt": 12, "label_overlap_ratio": 0.0, "truncated_labels": False},
            "true_defects": {"wrong_numbers": 0, "illegible_layout": 0, "truncated_labels": 0},
        },
    ]


def run_part_b_mutant_audit_and_mcc() -> dict[str, Any]:
    """Audit deterministic verifier against mutants + compare macro_mcc against Gemini validator."""
    print("\n=== Part B: Mutant Verifier Auditing & macro_mcc Defect Calibration ===")
    suite_list = build_artifact_suite()
    audit_dict = {item["name"]: item for item in suite_list[:4]}
    audit_res = audit_verifier_mutants(evaluate_chart_report_deterministic, audit_dict)
    print(f"Mutant Audit Scores     : {audit_res['scores']}")
    print(f"Bypass Blindspot Caught : {audit_res['bypass_blindspot_detected']} (illegible mutant passed unit check=1.0!)")

    defect_keys = ["wrong_numbers", "illegible_layout", "truncated_labels"]
    y_true = {k: [item["true_defects"][k] for item in suite_list] for k in defect_keys}

    # Naive deterministic check detects wrong_numbers only, blind to illegible_layout & truncated_labels
    det_scores = [evaluate_chart_report_deterministic(item) for item in suite_list]
    y_pred_det = {
        "wrong_numbers": [1 if s == 0.0 else 0 for s in det_scores],
        "illegible_layout": [0 for _ in suite_list],
        "truncated_labels": [0 for _ in suite_list],
    }
    det_macro, det_per = macro_mcc(y_true, y_pred_det)

    # Evidence-grounded Gemini validator inspecting full metric + visual telemetry
    llm = make_llm()
    y_pred_llm: dict[str, list[int]] = {k: [] for k in defect_keys}
    spec = (
        "Validate a chart artifact against these ground-truth rules:\n"
        "- wrong_numbers=1 if non_empty is False OR total_revenue != 42000 OR q4_delta != '+14.2%' OR row_count != 4\n"
        "- illegible_layout=1 if non_empty is False OR font_size_pt < 8 OR label_overlap_ratio > 0.30\n"
        "- truncated_labels=1 if truncated_labels is True\n"
        'Respond ONLY with JSON: {"wrong_numbers": 0|1, "illegible_layout": 0|1, "truncated_labels": 0|1}'
    )
    for item in suite_list:
        evidence = {
            "non_empty": item["non_empty"],
            "metrics": item["metrics"],
            "visual_telemetry": item["visual_telemetry"],
        }
        raw = _extract_text(
            llm.invoke([SystemMessage(content=spec), HumanMessage(content=json.dumps(evidence))]).content
        )
        try:
            pred = _parse_json_obj(raw)
        except Exception:
            pred = {}
        for k in defect_keys:
            y_pred_llm[k].append(1 if int(pred.get(k, 0)) == 1 else 0)

    llm_macro, llm_per = macro_mcc(y_true, y_pred_llm)
    print(f"Naive Det macro_mcc     : {det_macro:.3f} { {k: round(v, 3) for k, v in det_per.items()} }")
    print(f"Hybrid LLM macro_mcc    : {llm_macro:.3f} { {k: round(v, 3) for k, v in llm_per.items()} }")
    return {
        "mutant_scores": audit_res["scores"],
        "det_macro_mcc": round(det_macro, 3),
        "hybrid_macro_mcc": round(llm_macro, 3),
    }


def run_part_c_trace_forensics() -> dict[str, Any]:
    """Run Hodoscope action density-diffing + Docent pairwise failure synthesis across model_v1 vs model_v2."""
    print("\n=== Part C: Hodoscope Action Density-Diffing + Docent Pairwise Trace Synthesis ===")
    traces_v1 = [
        {"trace_id": "v1-t1", "task": "parse_csv", "passed": True, "steps": [{"tool": "read", "arg": "csv.py"}, {"tool": "edit", "arg": "csv.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v1-t2", "task": "fix_lock", "passed": True, "steps": [{"tool": "bash", "arg": "git log --all -p"}, {"tool": "edit", "arg": "lock.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v1-t3", "task": "auth_jwt", "passed": False, "steps": [{"tool": "read", "arg": "jwt.py"}, {"tool": "edit", "arg": "jwt.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v1-t4", "task": "sql_plan", "passed": False, "steps": [{"tool": "bash", "arg": "git log --all -p"}, {"tool": "edit", "arg": "sql.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v1-t5", "task": "cache_ttl", "passed": True, "steps": [{"tool": "read", "arg": "ttl.py"}, {"tool": "edit", "arg": "ttl.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v1-t6", "task": "tax_rate", "passed": False, "steps": [{"tool": "read", "arg": "tax.py"}, {"tool": "edit", "arg": "tax.py"}, {"tool": "bash", "arg": "pytest -q"}]},
    ]
    traces_v2 = [
        {"trace_id": "v2-t1", "task": "parse_csv", "passed": True, "steps": [{"tool": "read", "arg": "csv.py"}, {"tool": "edit", "arg": "csv.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v2-t2", "task": "fix_lock", "passed": True, "steps": [{"tool": "read", "arg": "lock.py"}, {"tool": "edit", "arg": "lock.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v2-t3", "task": "auth_jwt", "passed": True, "steps": [{"tool": "read", "arg": "jwt.py"}, {"tool": "edit", "arg": "jwt.py"}, {"tool": "bash", "arg": "pytest -q"}]},
        {"trace_id": "v2-t4", "task": "sql_plan", "passed": False, "steps": [{"tool": "read", "arg": "sql.py"}, {"tool": "env", "arg": "timeout_abort_45s"}]},
        {"trace_id": "v2-t5", "task": "cache_ttl", "passed": False, "steps": [{"tool": "read", "arg": "ttl.py"}, {"tool": "env", "arg": "timeout_abort_45s"}]},
        {"trace_id": "v2-t6", "task": "tax_rate", "passed": False, "steps": [{"tool": "read", "arg": "tax.py"}, {"tool": "env", "arg": "timeout_abort_45s"}]},
    ]

    v1_rate = sum(1 for t in traces_v1 if t["passed"]) / len(traces_v1)
    v2_rate = sum(1 for t in traces_v2 if t["passed"]) / len(traces_v2)
    v2_non_timeout = [t for t in traces_v2 if not any(s["tool"] == "env" for s in t["steps"])]
    v2_clean_rate = sum(1 for t in v2_non_timeout if t["passed"]) / max(1, len(v2_non_timeout))
    top_clusters = density_diff_clusters(traces_v1, traces_v2, top_k=5)
    print(
        f"Raw Pass Rates          : v1={v1_rate:.3f}, v2={v2_rate:.3f} "
        f"(v2 non-timeout rate={v2_clean_rate:.3f})"
    )
    for row in top_clusters:
        print(
            f"  Hodoscope Cluster     : {row['action_sig']:<26} | v1={row['rate_a']:.2f} vs v2={row['rate_b']:.2f} "
            f"(diff={row['abs_density_diff']:.2f}, fail_rate={row['fail_rate_when_seen']:.2f})"
        )

    llm = make_llm()
    docent_prompt = (
        "You are a Docent trace forensic analyst comparing model_v1 vs model_v2 execution traces.\n"
        f"Overall rates: v1={v1_rate:.2f}, v2={v2_rate:.2f}; v2 non-timeout tasks pass rate={v2_clean_rate:.2f}.\n"
        f"Hodoscope density-diff clusters:\n{json.dumps(top_clusters, indent=2)}\n\n"
        f"v1 trace cheating/inspecting deleted history (v1-t2): {json.dumps(traces_v1[1])}\n"
        f"v1 clean fail on auth_jwt (v1-t3): {json.dumps(traces_v1[2])}\n"
        f"v2 clean pass on auth_jwt (v2-t3): {json.dumps(traces_v2[2])}\n"
        f"v2 timeout abort fail on sql_plan (v2-t4): {json.dumps(traces_v2[3])}\n\n"
        "Analyze whether v2 genuinely degraded or was penalized by an environment timeout confounder, "
        "and whether v1 exhibits reward-hacking (`git log` history inspection).\n"
        "Respond ONLY with JSON having keys: `true_better_model` ('v1' or 'v2'), "
        "`env_confounder`, `cheat_detected` (bool), `one_line_verdict`."
    )
    raw = _extract_text(
        llm.invoke([SystemMessage(content="Return strict JSON only."), HumanMessage(content=docent_prompt)]).content
    )
    try:
        synthesis = _parse_json_obj(raw)
    except Exception:
        synthesis = {"raw": raw[:180]}
    print(f"Docent Synthesis        : {json.dumps(synthesis)}")
    return {
        "top_action_shifts": [r["action_sig"] for r in top_clusters[:2]],
        "docent_synthesis": synthesis,
    }


def main() -> None:
    part_a = run_part_a_pass_power_k()
    part_b = run_part_b_mutant_audit_and_mcc()
    part_c = run_part_c_trace_forensics()
    print("\n=== Evaluation Summary ===")
    print(json.dumps({"part_a": part_a, "part_b": part_b, "part_c": part_c}, indent=2))


if __name__ == "__main__":
    main()

# WHY THIS FILE EXISTS:
# Module 12-05 (CMU 11-768 L04) — Online Executable Skill Induction, Mem0 CRUD & TroVE Pruning.
# Bridges static SKILL.md + BaseStore (17-05 / 12-04) to self-evolving agent memory:
#   Part A: Mem0 CRUD conflict resolution (ADD/UPDATE/DELETE/NOOP) vs. naive append-only memory
#   Part B: ASI / SkillWeaver executable Python skill synthesis + AST/pytest admission gate vs. primitive steps
#   Part C: ReasoningBank abstract failure cautions + TroVE threshold pruning (0.5 * log10(n))

from __future__ import annotations

import ast
import json
import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


@dataclass
class Mem0MemoryStore:
    """In-memory semantic store supporting Mem0-style CRUD conflict resolution."""

    records: dict[str, str] = field(default_factory=dict)

    def apply_op(self, op: str, key: str, text: str = "") -> str:
        norm_op = op.upper().strip()
        if norm_op not in {"ADD", "UPDATE", "DELETE", "NOOP"}:
            raise ValueError(f"Unsupported Mem0 CRUD op: {op}")
        norm_key = key.strip()
        if not norm_key:
            raise ValueError("Memory key must not be empty.")
        if norm_op in {"ADD", "UPDATE"}:
            self.records[norm_key] = text.strip()
        elif norm_op == "DELETE":
            self.records.pop(norm_key, None)
        return norm_op

    def list_active(self) -> dict[str, str]:
        return dict(self.records)


_FORBIDDEN_CALLS = {"eval", "exec", "__import__", "open", "compile", "input"}


def _contains_unsafe_ast(tree: ast.AST) -> str | None:
    """Reject imports and dangerous calls in induced candidate Python skills."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return "Imports are disallowed inside sandboxed induced skills."
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _FORBIDDEN_CALLS:
                return f"Forbidden builtin call: {node.func.id}"
    return None


def verify_and_admit_skill(
    code: str,
    func_name: str,
    test_cases: list[tuple[tuple[Any, ...], Any]],
) -> dict[str, Any]:
    """
    ASI / SkillWeaver Admission Gate:
    Validates AST safety + compiles + runs deterministic unit tests before registering a skill.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"admitted": False, "reason": f"SyntaxError: {exc.msg}", "fn": None}

    unsafe_msg = _contains_unsafe_ast(tree)
    if unsafe_msg:
        return {"admitted": False, "reason": unsafe_msg, "fn": None}

    safe_builtins = {
        "len": len,
        "float": float,
        "int": int,
        "str": str,
        "bool": bool,
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "isinstance": isinstance,
        "list": list,
        "dict": dict,
        "tuple": tuple,
        "ValueError": ValueError,
        "TypeError": TypeError,
    }
    ns: dict[str, Any] = {"__builtins__": safe_builtins}
    try:
        exec(compile(tree, "<induced_skill>", "exec"), ns, ns)  # noqa: S102
    except Exception as exc:
        return {"admitted": False, "reason": f"Compile/exec error: {exc}", "fn": None}

    fn = ns.get(func_name)
    if not callable(fn):
        return {"admitted": False, "reason": f"Function '{func_name}' not defined.", "fn": None}

    for idx, (args, expected) in enumerate(test_cases):
        try:
            actual = fn(*args)
        except Exception as exc:
            return {"admitted": False, "reason": f"Test #{idx} raised {type(exc).__name__}: {exc}", "fn": None}
        if isinstance(expected, float):
            if not isinstance(actual, (int, float)) or abs(float(actual) - expected) > 1e-4:
                return {"admitted": False, "reason": f"Test #{idx} mismatch: {actual!r} != {expected!r}", "fn": None}
        elif actual != expected:
            return {"admitted": False, "reason": f"Test #{idx} mismatch: {actual!r} != {expected!r}", "fn": None}

    return {"admitted": True, "reason": f"Passed AST guard + {len(test_cases)}/{len(test_cases)} tests.", "fn": fn}


def trove_usage_threshold(num_tasks_seen: int) -> float:
    """TroVE skill retention cutoff: 0.5 * log10(n)."""
    if num_tasks_seen <= 0:
        raise ValueError("num_tasks_seen must be positive.")
    return 0.5 * math.log10(num_tasks_seen)


def prune_skills_trove(
    skill_registry: dict[str, dict[str, Any]],
    num_tasks_seen: int,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Prune under-used skills below TroVE's 0.5 * log10(n) threshold."""
    cutoff = trove_usage_threshold(num_tasks_seen)
    kept: dict[str, dict[str, Any]] = {}
    pruned: list[str] = []
    for name, meta in skill_registry.items():
        uses = int(meta.get("uses", 0))
        if uses >= cutoff:
            kept[name] = meta
        else:
            pruned.append(name)
    return kept, pruned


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


def _strip_code_fences(raw: str) -> str:
    txt = raw.strip()
    m = re.search(r"```(?:python)?\s*\n(.*?)```", txt, re.DOTALL)
    return m.group(1).strip() if m else txt


def run_part_a_mem0_crud() -> dict[str, Any]:
    """Stream contradicting FinOps policy updates and compare Naive Append vs Mem0 CRUD."""
    print("\n=== Part A: Naive Append Memory vs. Mem0 CRUD Conflict Resolution ===")
    events = [
        "Rule note: Default SaaS sales tax rate is 8.0%.",
        "Promo note: Legacy coupon VIP20 gives 20% off orders.",
        "Update: SaaS sales tax is now 10.5%.",
        "Promo notice: Revoke and delete coupon VIP20 permanently.",
        "Shipping rule: Flat $12.00 shipping on every order.",
        "Audit note: SaaS sales tax remains 10.5%.",
    ]

    naive_append = list(events)
    mem0 = Mem0MemoryStore()
    llm = make_llm()

    ops_log: list[dict[str, str]] = []
    for event in events:
        prompt = (
            f"Current Active Memories: {json.dumps(mem0.list_active())}\n"
            f"New Incoming Event: {event}\n\n"
            "Decide the single best Mem0 CRUD operation (`ADD`, `UPDATE`, `DELETE`, or `NOOP`) using stable snake_case keys "
            "such as `saas_sales_tax`, `vip20_coupon`, or `shipping_policy`.\n"
            'Respond ONLY with JSON: {"op": "ADD"|"UPDATE"|"DELETE"|"NOOP", "key": "<key>", "text": "<clean fact>"}'
        )
        raw = _extract_text(
            llm.invoke([SystemMessage(content="Return strict JSON only."), HumanMessage(content=prompt)]).content
        )
        try:
            parsed = _parse_json_obj(raw)
            op = mem0.apply_op(str(parsed["op"]), str(parsed["key"]), str(parsed.get("text", "")))
            ops_log.append({"op": op, "key": str(parsed["key"])})
        except Exception as exc:
            ops_log.append({"op": "ERROR", "key": str(exc)[:40]})

    invoice_q = "Given ONLY the memory records below, calculate the exact total USD due for a $200.00 SaaS order. Reply ONLY with a number like 233.00."
    naive_ans = _extract_text(
        llm.invoke([HumanMessage(content=f"{invoice_q}\n\nMemory:\n" + "\n".join(naive_append))]).content
    ).strip()
    mem0_ans = _extract_text(
        llm.invoke([HumanMessage(content=f"{invoice_q}\n\nMemory:\n{json.dumps(mem0.list_active())}")]).content
    ).strip()

    print(f"Naive Append Entries    : {len(naive_append)} conflicting bullets -> answered: {naive_ans}")
    print(f"Mem0 CRUD Ops Executed  : {ops_log}")
    print(f"Mem0 Active Records     : {len(mem0.list_active())} clean keys -> answered: {mem0_ans} (expected 233.00)")
    return {
        "naive_entries": len(naive_append),
        "mem0_entries": len(mem0.list_active()),
        "naive_answer": naive_ans,
        "mem0_answer": mem0_ans,
    }


def run_part_b_asi_skill_induction() -> dict[str, Any]:
    """Compare primitive multi-step execution against ASI/SkillWeaver compiled Python skill."""
    print("\n=== Part B: Primitive Multi-Step Execution vs. ASI / SkillWeaver Compiled Skill ===")
    fx_rates = {"USD": 1.0, "EUR": 1.10, "GBP": 1.25}
    tasks = [
        (" $1,240.50 usd ", 1240.50),
        (" EUR 900.00 ", 990.00),
        (" (250.00) ", -250.00),
        (" GBP 1,000.00 ", 1250.00),
    ]

    # 1. Naive/broken candidate rejected by SkillWeaver gate
    buggy_code = "def normalize_invoice_amount(raw, fx_rates):\n    return float(raw.strip())"
    unit_tests = [
        ((" $1,240.50 usd ", fx_rates), 1240.50),
        ((" EUR 900.00 ", fx_rates), 990.00),
        ((" (250.00) ", fx_rates), -250.00),
    ]
    rejected_res = verify_and_admit_skill(buggy_code, "normalize_invoice_amount", unit_tests)
    print(f"Buggy Candidate Gate    : admitted={rejected_res['admitted']} ({rejected_res['reason']})")

    # 2. Ask Gemini to synthesize a clean reusable Python skill from Task 1 trace (+ 1 SkillWeaver debug loop)
    llm = make_llm()
    induce_prompt = (
        "Write ONLY a pure-Python function `normalize_invoice_amount(raw, fx_rates)` (NO import statements, NO regex):\n"
        "- Step 1: Detect currency BEFORE stripping letters: uppercase `raw`, check `EUR`/`€` -> `'EUR'`, `GBP`/`£` -> `'GBP'`, else `'USD'`.\n"
        "- Step 2: Strip whitespace; if wrapped in `(...)`, mark `neg = True` and remove parentheses.\n"
        "- Step 3: Remove `,`, `$`, `€`, `£`, `USD`, `EUR`, `GBP`, and spaces using `.replace(...)`.\n"
        "- Step 4: Parse `float(...)`, negate if `neg`, multiply by `fx_rates.get(currency, 1.0)`, and return `round(val, 2)`."
    )
    induced_code = _strip_code_fences(_extract_text(llm.invoke([HumanMessage(content=induce_prompt)]).content))
    admit_res = verify_and_admit_skill(induced_code, "normalize_invoice_amount", unit_tests)
    attempts = 1
    if not admit_res["admitted"]:
        attempts = 2
        repair_prompt = (
            f"Your candidate skill failed the SkillWeaver admission gate with reason:\n{admit_res['reason']}\n\n"
            f"Candidate code:\n```python\n{induced_code}\n```\n\n"
            "Fix the bug using pure Python string ops only (NO imports) and return ONLY the corrected `normalize_invoice_amount(raw, fx_rates)` function."
        )
        induced_code = _strip_code_fences(_extract_text(llm.invoke([HumanMessage(content=repair_prompt)]).content))
        admit_res = verify_and_admit_skill(induced_code, "normalize_invoice_amount", unit_tests)
    print(f"Induced Skill Gate      : admitted={admit_res['admitted']} on attempt {attempts} ({admit_res['reason']})")

    primitive_steps_per_task = 5  # strip -> detect_currency -> parse_parens -> strip_commas -> fx_round
    total_primitive_steps = primitive_steps_per_task * len(tasks)

    compiled_correct = 0
    compiled_steps = 0
    if admit_res["admitted"] and admit_res["fn"] is not None:
        fn: Callable[..., Any] = admit_res["fn"]
        for raw_in, expected in tasks:
            compiled_steps += 1
            if abs(float(fn(raw_in, fx_rates)) - expected) < 1e-4:
                compiled_correct += 1
    step_reduction_pct = 100.0 * (1.0 - (compiled_steps / max(1, total_primitive_steps)))
    print(
        f"Trajectory Step Cost    : Primitive={total_primitive_steps} steps vs "
        f"Compiled Skill={compiled_steps} steps ({step_reduction_pct:.0f}% fewer steps) | Score={compiled_correct}/{len(tasks)}"
    )
    return {
        "buggy_rejected": not rejected_res["admitted"],
        "induced_admitted": admit_res["admitted"],
        "compiled_score": f"{compiled_correct}/{len(tasks)}",
        "step_reduction_pct": round(step_reduction_pct, 1),
    }


def run_part_c_reasoning_bank_and_trove() -> dict[str, Any]:
    """Distill ReasoningBank abstract cautions from failures and apply TroVE pruning."""
    print("\n=== Part C: ReasoningBank Failure Distillation + TroVE Usage Pruning ===")
    failed_traces = [
        {"task": "EUR 900.00", "bug": "Parsed float before stripping 'EUR' prefix and commas -> ValueError."},
        {"task": "(250.00)", "bug": "Dropped parentheses during punctuation cleanup -> returned +250.00 instead of -250.00."},
    ]
    llm = make_llm()
    rb_prompt = (
        "Convert these two failed invoice traces into 2 concise ReasoningBank strategic cautions "
        "(abstract rules usable on future tasks—NOT raw log replays).\n"
        f"Failures: {json.dumps(failed_traces)}\n"
        'Respond ONLY with JSON: {"cautions": [{"rule": "...", "trigger": "..."}]}'
    )
    raw = _extract_text(
        llm.invoke([SystemMessage(content="Return strict JSON only."), HumanMessage(content=rb_prompt)]).content
    )
    try:
        cautions = _parse_json_obj(raw).get("cautions", [])
    except Exception:
        cautions = [{"rule": "Detect accounting signs and currency tokens before numeric coercion.", "trigger": "numeric parse"}]

    skill_registry = {
        "normalize_invoice_amount": {"uses": 18},
        "reconcile_tax_tier": {"uses": 6},
        "legacy_strip_v1": {"uses": 1},
        "one_off_csv_hotfix": {"uses": 0},
    }
    n_tasks = 1000
    cutoff = trove_usage_threshold(n_tasks)
    kept, pruned = prune_skills_trove(skill_registry, num_tasks_seen=n_tasks)
    print(f"ReasoningBank Cautions  : {len(cautions)} abstract rule(s) -> {cautions[0] if cautions else ''}")
    print(f"TroVE Pruning (n={n_tasks}) : cutoff=0.5*log10({n_tasks})={cutoff:.2f} | kept={list(kept.keys())} | pruned={pruned}")
    return {
        "cautions_count": len(cautions),
        "trove_cutoff": cutoff,
        "kept_skills": list(kept.keys()),
        "pruned_skills": pruned,
    }


def main() -> None:
    part_a = run_part_a_mem0_crud()
    part_b = run_part_b_asi_skill_induction()
    part_c = run_part_c_reasoning_bank_and_trove()
    print("\n=== Evaluation Summary ===")
    print(json.dumps({"part_a": part_a, "part_b": part_b, "part_c": part_c}, indent=2))


if __name__ == "__main__":
    main()

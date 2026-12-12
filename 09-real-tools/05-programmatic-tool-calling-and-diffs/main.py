# WHY THIS FILE EXISTS:
# Module 09-05 (CMU 11-768 L02, L06 & L13) — Programmatic Tool Calling, Unified Diffs & Credential Brokering.
# Demonstrates three core coding & harness mechanics behind production coding agents:
#   Part A: Edit Format Shootout — strict SEARCH/REPLACE vs. Aider simplified unified diffs
#   Part B: CodeAct `run_python` sandbox + out-of-sandbox MCP_API_KEY -> UPSTREAM_SECRET credential broker
#   Part C: Crash-recoverable orphaned `tool_call_id` thread sanitization + live Gemini resume

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


def apply_search_replace_blocks(source: str, blocks: list[tuple[str, str]]) -> tuple[bool, str, str]:
    """
    Apply strict SEARCH/REPLACE blocks. Rejects lazy ellipsis placeholders or missing matches.
    Returns (ok, updated_source, message).
    """
    if not blocks:
        return False, source, "No SEARCH/REPLACE blocks supplied."
    updated = source
    for idx, (search, replace) in enumerate(blocks):
        if "# ..." in replace or "// ..." in replace:
            return False, source, f"Block {idx} rejected: lazy ellipsis placeholder detected."
        count = updated.count(search)
        if count == 0:
            return False, source, f"Block {idx} failed: SEARCH text not found verbatim."
        if count > 1:
            return False, source, f"Block {idx} failed: SEARCH text matched {count} locations."
        updated = updated.replace(search, replace, 1)
    return True, updated, f"Applied {len(blocks)} SEARCH/REPLACE block(s)."


def apply_simplified_unified_diff(source: str, diff_text: str) -> tuple[bool, str, str]:
    """
    Apply Aider-style simplified unified diff (context/minus/plus matching WITHOUT rigid line numbers).
    Supports multiple `@@` hunks while ignoring exact numeric offsets in `@@ -a,b +c,d @@`.
    """
    lines = diff_text.splitlines()
    hunks: list[list[str]] = []
    cur: list[str] | None = None
    for line in lines:
        if line.startswith(("--- ", "+++ ", "diff --git")):
            continue
        if line.startswith("@@"):
            if cur:
                hunks.append(cur)
            cur = []
            continue
        if cur is not None and (line.startswith((" ", "-", "+")) or line == ""):
            cur.append(line if line != "" else " ")
    if cur:
        hunks.append(cur)

    if not hunks:
        return False, source, "No unified diff hunks (`@@`) found."

    src_lines = source.splitlines()
    for h_idx, hunk in enumerate(hunks):
        old_seq: list[str] = []
        new_seq: list[str] = []
        for row in hunk:
            if row.startswith("+"):
                if "# ..." in row:
                    return False, source, f"Hunk {h_idx} rejected: lazy ellipsis placeholder detected."
                new_seq.append(row[1:])
            elif row.startswith("-"):
                old_seq.append(row[1:])
            else:
                txt = row[1:] if row.startswith(" ") else row
                old_seq.append(txt)
                new_seq.append(txt)
        if not old_seq:
            return False, source, f"Hunk {h_idx} has zero context/removed lines."

        match_pos = -1
        n = len(old_seq)
        for i in range(len(src_lines) - n + 1):
            if src_lines[i : i + n] == old_seq:
                if match_pos != -1:
                    return False, source, f"Hunk {h_idx} ambiguous: matched multiple places."
                match_pos = i
        if match_pos == -1:
            return False, source, f"Hunk {h_idx} failed to match context lines."
        src_lines = src_lines[:match_pos] + new_seq + src_lines[match_pos + n :]

    trailing_nl = "\n" if source.endswith("\n") else ""
    return True, "\n".join(src_lines) + trailing_nl, f"Applied {len(hunks)} unified diff hunk(s)."


def sanitize_orphaned_tool_calls(messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Repair crashed agent trajectories where an assistant message emitted `tool_calls`
    without corresponding `tool` result messages before later turns (CMU L02 Anthropic crash bug).
    """
    repaired: list[dict[str, Any]] = []
    recovered_ids: list[str] = []

    i = 0
    while i < len(messages):
        msg = messages[i]
        repaired.append(msg)
        if msg.get("role") == "assistant" and msg.get("tool_calls"):
            expected_ids = [str(tc["id"]) for tc in msg["tool_calls"]]
            seen_ids: set[str] = set()
            j = i + 1
            while j < len(messages) and messages[j].get("role") == "tool":
                repaired.append(messages[j])
                seen_ids.add(str(messages[j].get("tool_call_id", "")))
                j += 1
            for tid in expected_ids:
                if tid not in seen_ids:
                    recovered_ids.append(tid)
                    repaired.append(
                        {
                            "role": "tool",
                            "tool_call_id": tid,
                            "content": "[RECOVERED_ORPHAN: tool execution crashed before persisting output; retry safely.]",
                        }
                    )
            i = j
            continue
        i += 1
    return repaired, recovered_ids


def start_credential_broker(
    expected_mcp_token: str,
    upstream_secret: str,
    allowed_scopes: set[str],
) -> tuple[ThreadingHTTPServer, str, list[dict[str, Any]]]:
    """
    Start an out-of-sandbox HTTP credential broker proxy on 127.0.0.1:0.
    The sandbox holds ONLY `MCP_API_KEY`; the broker verifies scope and injects `UPSTREAM_SECRET`
    without ever exposing `UPSTREAM_SECRET` into the sandbox process.
    """
    audit_log: list[dict[str, Any]] = []

    class BrokerHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            auth = self.headers.get("Authorization", "")
            if auth != f"Bearer {expected_mcp_token}":
                audit_log.append({"path": self.path, "status": 401})
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b'{"error": "invalid MCP_API_KEY"}')
                return

            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            action = str(body.get("action", ""))
            if action not in allowed_scopes:
                audit_log.append({"path": self.path, "action": action, "status": 403})
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b'{"error": "scope denied by broker"}')
                return

            # Broker exchanges MCP_API_KEY for UPSTREAM_SECRET out-of-band (never returned to caller)
            assert upstream_secret.startswith("sk_live_")
            schedule_id = str(body.get("schedule_id", "S-0"))
            base_cost = float(body.get("units", 10)) * 2.5
            discount = 0.85 if body.get("tier") == "enterprise" else 1.0
            payload = {
                "schedule_id": schedule_id,
                "estimated_usd": round(base_cost * discount, 2),
                "upstream_authenticated": True,
                "secret_exposed_to_sandbox": False,
            }
            audit_log.append({"action": action, "schedule_id": schedule_id, "status": 200})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode("utf-8"))

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), BrokerHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}", audit_log


def run_python_sandboxed(
    code_or_b64: str,
    *,
    is_base64: bool = False,
    mcp_api_key: str = "",
    broker_url: str = "",
    timeout_s: float = 8.0,
) -> dict[str, Any]:
    """
    Execute Python inside an isolated subprocess (`python -I`) with a scrubbed environment.
    Strips UPSTREAM_API_KEY / GOOGLE_API_KEY completely; exposes ONLY ephemeral MCP_API_KEY & BROKER_URL.
    """
    source = base64.b64decode(code_or_b64).decode("utf-8") if is_base64 else code_or_b64
    scrubbed_env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "MCP_API_KEY": mcp_api_key,
        "BROKER_URL": broker_url,
    }
    proc = subprocess.run(
        [sys.executable, "-I", "-c", source],
        env=scrubbed_env,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


# ---------------------------------------------------------------------------
# Live Gemini Experiments (Parts A, B, C)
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


def _strip_fences(raw: str) -> str:
    txt = raw.strip()
    m = re.search(r"```(?:diff|python|text)?\s*\n(.*?)```", txt, re.DOTALL)
    return m.group(1).strip("\n") + "\n" if m else txt + "\n"


SAMPLE_BILLING_MODULE = '''def calculate_seat_bill(seats: int, plan: str, annual: bool) -> float:
    """Compute monthly-equivalent SaaS invoice total."""
    if seats <= 0:
        return 0.0
    rate = 25.0 if plan == "pro" else 12.0
    subtotal = seats * rate
    if seats >= 20:
        # BUG: applies 10% instead of documented 15% bulk tier discount
        subtotal = subtotal * 0.90
    if annual:
        subtotal = subtotal * 0.85
    return round(subtotal, 2)
'''


def _test_patched_billing(code: str) -> bool:
    ns: dict[str, Any] = {}
    try:
        exec(compile(code, "<billing>", "exec"), ns, ns)  # noqa: S102
        fn = ns["calculate_seat_bill"]
        return fn(20, "pro", False) == 425.0 and fn(20, "pro", True) == 361.25 and fn(5, "starter", False) == 60.0
    except Exception:
        return False


def run_part_a_diff_shootout() -> dict[str, Any]:
    """Compare strict SEARCH/REPLACE blocks vs. Aider simplified unified diffs via Gemini."""
    print("\n=== Part A: Edit Format Shootout (SEARCH/REPLACE vs. Simplified Unified Diffs) ===")
    llm = make_llm()
    goal = (
        "Patch `calculate_seat_bill` so the `seats >= 20` bulk discount applies 15% (`0.85`) instead of `0.90`, "
        "and update the comment accordingly."
    )

    sr_prompt = (
        f"Original file:\n```python\n{SAMPLE_BILLING_MODULE}```\n\nTask: {goal}\n"
        "Respond ONLY using exact blocks:\n<<<<<<< SEARCH\n<exact lines>\n=======\n<replacement lines>\n>>>>>>> REPLACE"
    )
    sr_raw = _extract_text(llm.invoke([HumanMessage(content=sr_prompt)]).content)
    blocks = re.findall(r"<<<<<<< SEARCH\n(.*?)\n=======\n(.*?)\n>>>>>>> REPLACE", sr_raw, re.DOTALL)
    sr_ok, sr_patched, sr_msg = apply_search_replace_blocks(SAMPLE_BILLING_MODULE, blocks)
    sr_pass = sr_ok and _test_patched_billing(sr_patched)

    ud_prompt = (
        f"Original file:\n```python\n{SAMPLE_BILLING_MODULE}```\n\nTask: {goal}\n"
        "Respond ONLY with a simplified unified diff (`@@ ... @@` hunk with 2 context lines, `-` removed, `+` added; NO full file)."
    )
    ud_raw = _strip_fences(_extract_text(llm.invoke([HumanMessage(content=ud_prompt)]).content))
    ud_ok, ud_patched, ud_msg = apply_simplified_unified_diff(SAMPLE_BILLING_MODULE, ud_raw)
    ud_pass = ud_ok and _test_patched_billing(ud_patched)

    print(f"SEARCH/REPLACE Format   : applied={sr_ok} | tests_passed={sr_pass} ({sr_msg})")
    print(f"Simplified Unified Diff : applied={ud_ok} | tests_passed={ud_pass} ({ud_msg})")
    return {"search_replace_pass": sr_pass, "unified_diff_pass": ud_pass}


def run_part_b_codeact_and_broker() -> dict[str, Any]:
    """Run Gemini-authored CodeAct script in an isolated subprocess calling a credential-brokered API."""
    print("\n=== Part B: CodeAct `run_python` Sandbox + Local MCP_API_KEY Credential Broker ===")
    secret_sentinel = "sk_live_prod_SECRET_999"
    mcp_token = "mcp_eph_sandbox_token_42"
    server, url, audit_log = start_credential_broker(
        expected_mcp_token=mcp_token,
        upstream_secret=secret_sentinel,
        allowed_scopes={"simulate_schedule"},
    )
    try:
        llm = make_llm()
        prompt = (
            "Instead of 6 sequential tool turns, write ONE self-contained pure-Python script (stdlib only: `os`, `json`, `urllib.request`) "
            "that:\n"
            "1. Reads `os.environ['BROKER_URL']` and `os.environ['MCP_API_KEY']`.\n"
            "2. Verifies `UPSTREAM_API_KEY` and `GOOGLE_API_KEY` are NOT present in `os.environ`.\n"
            "3. Loops over 6 schedules: `[('S-1', 10, 'enterprise'), ('S-2', 20, 'pro'), ('S-3', 5, 'enterprise'), "
            "('S-4', 12, 'pro'), ('S-5', 8, 'enterprise'), ('S-6', 15, 'pro')]` and POSTs JSON "
            "`{'action': 'simulate_schedule', 'schedule_id': sid, 'units': u, 'tier': tier}` to `BROKER_URL` "
            "with header `'Authorization': f'Bearer {token}'` and `'Content-Type': 'application/json'`.\n"
            "   Each HTTP 200 response JSON contains `{\"schedule_id\": ..., \"estimated_usd\": <float>}`.\n"
            "4. Sums `resp['estimated_usd']` across all 6 responses and prints ONLY one JSON line: "
            "`{\"total_usd\": round(total, 2), \"count\": 6, \"upstream_secret_leaked\": <bool>}`.\n"
            "Return ONLY Python code."
        )
        script = _strip_fences(_extract_text(llm.invoke([HumanMessage(content=prompt)]).content))
        b64 = base64.b64encode(script.encode("utf-8")).decode("utf-8")
        res = run_python_sandboxed(b64, is_base64=True, mcp_api_key=mcp_token, broker_url=url)
        print(f"Naive Sequential Turns  : 6 tool round-trips")
        print(f"CodeAct Single Execution: rc={res['returncode']} | broker_calls={len(audit_log)} | stdout={res['stdout']}")
        if res["stderr"]:
            print(f"Sandbox stderr          : {res['stderr'][:200]}")
        parsed = json.loads(res["stdout"]) if res["returncode"] == 0 and res["stdout"].startswith("{") else {}
        return {
            "naive_round_trips": 6,
            "codeact_round_trips": 1,
            "broker_calls_logged": len(audit_log),
            "sandbox_result": parsed,
        }
    finally:
        server.shutdown()


def run_part_c_orphan_tool_recovery() -> dict[str, Any]:
    """Repair a crashed thread containing an orphaned tool_call_id and resume live with Gemini."""
    print("\n=== Part C: Crashed Thread Recovery (`sanitize_orphaned_tool_calls`) ===")
    crashed_thread = [
        {"role": "user", "content": "Check billing status for ORD-55 and ORD-56."},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"id": "call_ord_55", "name": "lookup_order", "args": {"id": "ORD-55"}},
                {"id": "call_ord_56", "name": "lookup_order", "args": {"id": "ORD-56"}},
            ],
        },
        {"role": "tool", "tool_call_id": "call_ord_55", "content": "ORD-55: PAID ($120.00)"},
        # Crash occurred before `call_ord_56` persisted its ToolMessage!
    ]
    repaired, recovered = sanitize_orphaned_tool_calls(crashed_thread)
    print(f"Recovered Orphaned IDs  : {recovered} (total repaired msgs={len(repaired)})")

    lc_msgs = [
        SystemMessage(
            content=(
                "Summarize order status in plain text only (do NOT call tools). "
                "Explicitly state ORD-55 status and tell the user that ORD-56 needs a safe retry."
            )
        ),
        HumanMessage(content=repaired[0]["content"]),
        AIMessage(content="", tool_calls=repaired[1]["tool_calls"]),
        ToolMessage(content=repaired[2]["content"], tool_call_id=repaired[2]["tool_call_id"]),
        ToolMessage(content=repaired[3]["content"], tool_call_id=repaired[3]["tool_call_id"]),
        HumanMessage(content="Process recovered state and give me the status of ORD-55 and ORD-56."),
    ]
    resumed = _extract_text(make_llm().invoke(lc_msgs).content).strip()
    print(f"Resumed Gemini Reply    : {resumed[:160]}")
    return {"recovered_ids": recovered, "resumed_ok": ("ORD-55" in resumed and "ORD-56" in resumed)}


def main() -> None:
    part_a = run_part_a_diff_shootout()
    part_b = run_part_b_codeact_and_broker()
    part_c = run_part_c_orphan_tool_recovery()
    print("\n=== Evaluation Summary ===")
    print(json.dumps({"part_a": part_a, "part_b": part_b, "part_c": part_c}, indent=2))


if __name__ == "__main__":
    main()

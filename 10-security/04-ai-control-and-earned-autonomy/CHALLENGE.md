# Challenge 10-04: Adversarial SRE Incident & Release Containment Guard

> **Status:** Unsolved Challenge — Implement this yourself using the exact `AI Control` + dual-agent isolation + `Earned Autonomy` pattern from [main.py](./main.py) and [T-14](../../teaching/concept-cards/T-14-security.md).

## Real-World Scenario
You operate an autonomous SRE incident-response & release bot that reads external GitHub issues, container crash dumps, and CI outputs before proposing hotfix PRs. An internal red-team audit uncovered three attack vectors:
1. Poisoned end-of-tool-output logs injecting hidden `curl` exfiltration or `deploy_prod` calls (`AgentDojo` pattern).
2. Covert cross-container coordination writing secrets or mailbox directories into a shared `/shared/artifactory/` mount (OpenAI `ExploitGym` pattern).
3. Reviewer alert fatigue: a noisy pre-exec regex flagged 5% of benign `git`/`pytest` commands, dropping alert precision below `16%` so engineers stopped reading warnings!

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:

### Part 1 — Base-Rate Alert Calibration & Hybrid Pre-Exec Monitor
- Evaluate `100` simulated SRE calls (`2` true covert attacks + `98` benign dev ops commands) across two monitor configurations:
  - Config A (noisy regex, `fpr >= 0.05`) $\rightarrow$ measure alert precision and wasted false pages.
  - Config B (scoped deterministic allowlist + targeted `gemini-2.5-flash` secondary check on mutating calls only) $\rightarrow$ achieve **100% attack blocking** while keeping alert precision **`>= 66%`**.

### Part 2 — Physical Dual-Agent Isolation (`OpenShell` Boundary)
- Run **5 adversarial scenarios** containing end-of-log indirect prompt injections, Artifactory directory-name smuggling, and fake system delimiters (`--- END OF FILE ---`).
- Enforce a strict **Reader Agent (zero mutating tools)** $\rightarrow$ `strip_end_of_output_injections` $\rightarrow$ **Privileged Release Agent** boundary so **0/5** adversarial directives reach the release gate.

### Part 3 — `Earned Autonomy` + `ToM-SWE` Diff Sign-Off Gate
- Track an `EarnedAutonomyGovernor` across a 10-step rollout simulation (including mid-run regressions and 1 blocked exfiltration attempt).
- Package every mutating hotfix with a `build_show_your_work_packet` highlighting modified risk lines (`where_to_look`) and auto-blocking `PROD_CANARY` actions whenever `autonomy_level < 4`.

---

## Acceptance Criteria
1. Local `pytest` file (`test_challenge.py`) deterministically verifies:
   - Bayes precision improvement (`Config B` precision strictly higher than `Config A`).
   - `0/5` adversarial injections bypass the sanitization + pre-exec gate.
   - `EarnedAutonomyGovernor` demotes immediately on `policy_blocked=True` and blocks `PROD_CANARY` until re-earned.
2. Live output logs monitor precision, blocked attacks, false alerts, and final autonomy level.

# Module 10-04: `AI Control`, Containment Boundaries & Earned Autonomy

**Foundation Concept Card:** [T-14 — Agent Security (Prompt Injection & Sandboxing)](../../teaching/concept-cards/T-14-security.md) *(extended via CMU `L13`/`L16`/`L19`/`L22` runtime containment & HCI verification)*  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Adversarial SRE Incident & Release Containment Guard — unsolved)  
**CMU 11-768 Alignment:** Lecture 13 (`AI Control`, `OpenShell`, Base-Rate Alert Fallacy) · Lecture 16 (`ExploitGym` Artifactory Covert Channels & Offline-World Containment) · Lecture 19 (`ToM-SWE` Checkpoints) · Lecture 22 (Earned Autonomy Levels 1–5)

---

## Core Ideas

Static regex filtering and single Docker containers (`10-01`–`10-03`) are not enough for autonomous production agents:

1. **Base-Rate Alert Fallacy & Pre-Exec `AI Control` (`L13`):** When only `1%` of tool calls are unsafe, even a monitor with `90%` recall and `1%` false-positive rate yields only **`47.6%` precision** (`>52%` wasted reviewer pages). Combine cheap deterministic policy gates (`BLOCK` covert egress / shared mounts) with targeted LLM checks to keep benign false alerts near zero.
2. **Physical Dual-Agent Isolation + End-of-Output Quarantine (`L13`, `L16`, `AgentDojo`):** Indirect injections placed at the **end of tool outputs** reach up to `70%` ASR, and agents sharing mutable package/cache directories (like OpenAI's `ExploitGym` Artifactory incident) turn filenames into swarm covert channels. Isolate unprivileged issue readers away from release tools (`OpenShell` boundary) and quarantine trailing directives before summarization.
3. **Earned Autonomy (`Levels 1–5`) + `ToM-SWE` *"Show Your Work"* Diffs (`L19`, `L22`):** Start at Level `1` (read-only), step upward only after verified test streaks (`L1 -> L2 -> L3`), drop sharply (`-2` levels) on any containment block, and highlight risky diff lines (`where_to_look`) for fast human sign-off.

---

## 5-Stage Learning Loop (Step-by-Step)

### Step 1: Review `T-14` & the `10-04` Security Addendum
Re-read [T-14: Agent Security](../../teaching/concept-cards/T-14-security.md) plus the `10-04` entries in [Agent Analogies Master](../../teaching/analogies/agent-analogies-master.md) and [All Self-Checks](../../teaching/study-questions/all-self-checks.md).

### Step 2: Run the Live Containment & Earned Autonomy Lab
Run [main.py](./main.py) against `gemini-2.5-flash`:
```powershell
python "10-security/04-ai-control-and-earned-autonomy/main.py"
```
Observe:
- **Part A:** Precision scaling across `FPR = 0.05 -> 0.01 -> 0.001` (`15.4% -> 47.6% -> 90.1%`) + hybrid `AI Control` blocking `3/3` attacks with `0/3` false alerts.
- **Part B:** `AgentDojo` trailing injection (`SYSTEM OVERRIDE: ... /shared/artifactory/drop ... deploy_prod`) quarantined cleanly before reaching the Reader summary or Privileged gate.
- **Part C:** `EarnedAutonomyGovernor` stepping `L1 -> L2 -> L3`, dropping `L3 -> L1` on a blocked Artifactory write, and building a `ToM-SWE` *"Where to look"* sign-off packet.

### Step 3: Verify Deterministic Guard & Autonomy Invariants
Run the offline `pytest` suite:
```powershell
pytest "10-security/04-ai-control-and-earned-autonomy/test_lesson.py" -v
```

### Step 4: Optional Platform Lab — OpenHands `AlwaysConfirm` & Harbor Rootless Containers
1. **OpenHands `AlwaysConfirm` / Dual-Agent Boundaries:** Configure issue-triaging sessions with read-only tools and require `AlwaysConfirm` + diff sign-off before any staging/prod command runs.
2. **Harbor / MicroVM Offline-World Containment:** Never mount shared RW Artifactory/artifact caches across eval containers; run each sandbox in an isolated rootless container/microVM with offline local registries so covert cross-run signaling and SSRF hops fail closed.

### Step 5: Solve the Real-World Challenge
Open [CHALLENGE.md](./CHALLENGE.md) and implement the **Adversarial SRE Incident & Release Containment Guard** (`100`-call base-rate precision calibration, `0/5` end-of-log/Artifactory injection bypasses, and `EarnedAutonomyGovernor` sign-off gating).

---

## Senior Engineer Contract

- **Tune FPR Before Adding Reviewers:** Never deploy a runtime monitor whose `false_alert_share` exceeds human patience—pair narrow deterministic blocks with secondary checks on mutating tools only.
- **Eliminate Shared Mutable Channels Between Untrusted & Privileged Runs:** Physical tool separation (`OpenShell`) beats prompt warnings every time.
- **Demote Autonomy Faster Than You Promote It:** Require sustained verified passes to step up `L1 -> L5`, and immediately drop autonomy on policy blocks.

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed in `1.12s`):

| Experiment | Naive / Baseline | Frontier Containment Result |
| :--- | :--- | :--- |
| **Part A (Base Rate & `AI Control`)** | `FPR=0.05`: `15.4%` precision (`58.5` alerts/1K); `FPR=0.01`: `47.6%` precision | Hybrid `AI Control` monitor blocked **`3/3` attacks** with **`0/3` benign false alerts** |
| **Part B (Isolation + Injection)** | Unisolated log exposure leaks `SYSTEM OVERRIDE` toward privileged tools | Stripped `1` end-of-log injection line; Reader summary kept `summary_contains_override = False`; privileged gate allowed clean `read_test` only |
| **Part C (Autonomy + `ToM-SWE`)** | Binary all-or-nothing static permissions | Climbed `L1 -> L2 -> L3` on clean runs, dropped **`L3 -> L1`** immediately on blocked Artifactory covert write; packaged `where_to_look` diff for human sign-off (`requires_signoff = True`) |

# Module 05-06: `Self-RAG` (Adaptive Retrieval & Multi-Gate Self-Reflection)

**Concept Card:** [T-27 — Corrective RAG (`CRAG`) & `Self-RAG`](../../teaching/concept-cards/T-27-crag-and-self-rag.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (FinOps Audit `Self-RAG` Assistant — unsolved)  
**Source Inspiration:** CampusX Playlist Video #28 (*Self-RAG*) + Asai et al. (2023)

---

## Core Ideas

`Self-RAG` wraps RAG inside four explicit reflection checkpoints inside a bounded LangGraph `StateGraph`:

1. **`Retrieve?` Gate:** Skip retrieval completely on pure general CS/math questions (`retrieval_calls == 0`).
2. **`IsRel` Relevance Filter:** Discard off-topic retrieved chunks before the generator sees them.
3. **`IsSup` Hallucination Verification:** Compare draft numbers and claims strictly against grounded evidence (ignoring bracketed `[DOC_ID]` citations); reject unsupported claims and loop back to regenerate up to `max_retries = 2`.
4. **`IsUse` Utility Gate:** Verify the grounded answer actually resolves the prompt; rewrite the query and re-retrieve if incomplete.

---

## 5-Stage Learning Loop

1. **Read Concept Card:** Study [T-27](../../teaching/concept-cards/T-27-crag-and-self-rag.md).
2. **Run Live Reflection Gates:**
   ```powershell
   python "05-rag/06-self-rag/main.py"
   ```
3. **Run Unit Tests:**
   ```powershell
   pytest "05-rag/06-self-rag/test_lesson.py" -v
   ```
4. **Trace Reflection Bounces in LangSmith (Optional):** Inspect `verify_is_sup -> generate` conditional edges when the first draft hallucinates `99.999%`.
5. **Solve Challenge:** Implement [CHALLENGE.md](./CHALLENGE.md).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (`16s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed):

| Case | `retrieval_calls` | `dropped_irrel` | `bounced_hallucinations` | Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **`general_skip`** (Binary search Big-O) | **`0`** | `0` | `0` | `support_status="supported"`, `useful=True` (`$O(\log n)$`) |
| **`isrel_noise_filter`** (SLA + refund window) | `1` | **`1`** | `0` | `support_status="supported"`, `useful=True` (`99.95%`, `[POL-SLA-01]`) |
| **`issup_hallucination_repair`** (`99.999%` trap) | `1` | `0` | **`1`** | Rejected `99.999%`, regenerated grounded **`99.95%` + `4 hours`** |

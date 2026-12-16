# Module 05-05: Corrective RAG (`CRAG`)

**Concept Card:** [T-27 — Corrective RAG (`CRAG`) & `Self-RAG`](../../teaching/concept-cards/T-27-crag-and-self-rag.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Multi-Source Regulatory Compliance `CRAG` Pipeline — unsolved)  
**Source Inspiration:** CampusX Playlist Video #27 (*Corrective RAG*) + Yan et al. (2024)

---

## Core Ideas

Naive RAG blindly stuffs top-$k$ retrieved chunks into the LLM prompt even when chunks are stale, noisy, or completely irrelevant. **`CRAG`** inserts a deterministic + LLM **verification and correction layer** inside a LangGraph `StateGraph`:

1. **Chunk Grader (`CORRECT` / `AMBIGUOUS` / `INCORRECT`):** Grade every retrieved chunk individually *before* generation.
2. **Routing Rule:** If **any** local chunk is `CORRECT`, stay local (`route="correct_only"`, `web_used=False`). If **none** are `CORRECT`, trigger `rewrite_and_web` (`route="web_fallback"`).
3. **Knowledge Refinement (`refine_knowledge_strips`):** Split documents into individual sentence strips and retain only strips relevant to the query, stripping cafeteria/VLAN filler noise cleanly.

---

## 5-Stage Learning Loop

1. **Read Concept Card:** Study [T-27](../../teaching/concept-cards/T-27-crag-and-self-rag.md).
2. **Run Live Comparison:**
   ```powershell
   python "05-rag/05-corrective-rag-crag/main.py"
   ```
3. **Run Unit Tests:**
   ```powershell
   pytest "05-rag/05-corrective-rag-crag/test_lesson.py" -v
   ```
4. **Inspect Trace in LangSmith (Optional):** Check conditional edge branching between `refine_local` (`0` web calls) and `rewrite_and_web`.
5. **Solve Challenge:** Implement [CHALLENGE.md](./CHALLENGE.md).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (`20s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed in `3.30s`):

| Query Scenario | Naive RAG | `CRAG` Route & Result |
| :--- | :--- | :--- |
| **`in_kb_clean`** (Redis 16384 slots) | `True` (saw raw noise too) | `verdicts=['CORRECT', 'INCORRECT']`, **`web_used=False`**, kept `2` clean strips, **`crag_hit=True`** |
| **`ambiguous_partial`** (25s K8s probes) | `False` (`MISSING_IN_LOCAL_DOCS`) | `verdicts=['AMBIGUOUS', 'INCORRECT']`, `route=web_fallback`, **`crag_hit=True`** (`startupProbe`) |
| **`out_of_kb_miss`** (`uv.lock` file) | `False` (`MISSING_IN_LOCAL_DOCS`) | `verdicts=['INCORRECT', 'INCORRECT']`, `route=web_fallback`, **`crag_hit=True`** (`WEB-UV-2024`) |

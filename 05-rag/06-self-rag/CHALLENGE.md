# Challenge 05-06: FinOps Audit `Self-RAG` Assistant

> **Status:** Unsolved Challenge — Implement this yourself using the 4-gate `Self-RAG` StateGraph pattern from [main.py](./main.py) and [T-27](../../teaching/concept-cards/T-27-crag-and-self-rag.md).

## Real-World Scenario
Your FinOps compliance bot answers vendor SLA, tax exemption, and webhook verification questions. Currently it wastes vector lookups on generic math queries, ingests off-topic cafeteria docs, and sometimes hallucinates stricter SLAs (`99.999%` instead of `99.95%`).

---

## Requirements

Create `challenge_solution.py` inside this folder implementing a bounded `Self-RAG` LangGraph pipeline:
1. **`Retrieve?` Gate:** Bypass retrieval completely (`retrieval_calls == 0`) on general arithmetic/programming questions.
2. **`IsRel` Relevance Filter:** Score retrieved chunks and discard off-topic distractors before drafting.
3. **`IsSup` Hallucination Verification:** Compare generated numbers, signature headers, and percentages strictly against `relevant_docs`; reject unsupported drafts and regenerate up to `max_retries = 2`.
4. **`IsUse` Utility Gate:** Verify the grounded answer directly resolves the question (re-writing query and re-retrieving if partial) before terminating cleanly.

---

## Acceptance Criteria
1. Local `pytest` test file (`test_challenge.py`) verifies:
   - Retrieval skip increments `retrieval_calls == 0` on non-KB prompts.
   - Irrelevant docs are filtered before generation.
   - Unsupported numbers (`99.999%`) trigger regeneration and converge on `99.95%` cleanly within `max_retries = 2`.
2. Live `gemini-2.5-flash` run logs retrieval skips, dropped distractor count, hallucination bounce-backs, and final grounded answers.

# Challenge 05-05: Multi-Source Regulatory Compliance `CRAG` Pipeline

> **Status:** Unsolved Challenge — Implement this yourself using the exact `CRAG` StateGraph pattern from [main.py](./main.py).

## Real-World Scenario
Your legal-ops team answers compliance questions against internal SOC-2 / GDPR policy docs. Standard top-$k$ RAG fails in two costly ways:
1. When rules changed recently (e.g., new 2026 EU AI Act logging limits), local docs are stale/incomplete (`AMBIGUOUS` or `INCORRECT`), yet the agent still answers confidently from outdated snippets.
2. When a policy doc *is* right, noisy boilerplate paragraphs bloat the prompt and confuse extraction.

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:
1. **3-Way Document Grader (`CORRECT`, `AMBIGUOUS`, `INCORRECT`):** Grade all top-3 retrieved local chunks using structured Pydantic verdicts.
2. **Knowledge Refinement (`refine_knowledge_strips`):** Strip distractor paragraphs so at least `50%` of unrelated filler sentences are discarded before synthesis.
3. **Query Rewrite + External Search Fallback (`rewrite_and_web`):** Trigger an external regulatory lookup whenever zero local docs grade `CORRECT` OR any critical doc grades `INCORRECT`, rewriting vague questions into crisp legal-search keywords.
4. **Confidence Comparison Report:** Print side-by-side Naive RAG vs. `CRAG` answers across 4 benchmark queries (2 local-valid, 1 ambiguous partial, 1 out-of-KB update).

---

## Acceptance Criteria
1. Local `pytest` file (`test_challenge.py`) deterministically verifies strip refinement removes filler sentences and `CRAG` routes `INCORRECT` queries to external fallback without web calls on clean local hits.
2. Live run achieves `4/4` grounded citations (`[LOCAL:...]` or `[WEB:...]`) across all benchmark queries.

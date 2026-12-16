# Concept Card `T-27`: Corrective RAG (`CRAG`) & `Self-RAG`

**Source Alignment:** CampusX LangGraph Playlist Videos #27 & #28 · Yan et al. (`CRAG`, 2024) · Asai et al. (`Self-RAG`, 2023)  
**Builds On:** [T-11: Retrieval-Augmented Generation](./T-11-rag.md) · [T-22: Hybrid RAG & Multimodal Loops](./T-22-hybrid-rag-and-multimodal.md)  
**Companion Lessons:** [05-05 (`CRAG`)](../../05-rag/05-corrective-rag-crag/README.md) · [05-06 (`Self-RAG`)](../../05-rag/06-self-rag/README.md)

---

## 🧠 The One-Line Idea
Never blindly generate from top-$k$ retrieval: **`CRAG`** grades chunks and swaps to query-rewritten web fallback + sentence refinement when local context fails, while **`Self-RAG`** adds reflection gates *before, during, and after* generation (`Retrieve?` $\rightarrow$ `IsRel` $\rightarrow$ `IsSup` $\rightarrow$ `IsUse`).

---

## 🌍 Real-World Analogy
Think of a **senior medical researcher writing a clinical brief**:
- **`CRAG` (Library vs. External Literature Search):** First check the hospital binder. If a binder page is crisp and right (`CORRECT`), highlight only the useful sentences (*Knowledge Refinement*) and don't waste hours searching outside journals. If every page in the binder is incomplete or unrelated (`AMBIGUOUS` / `INCORRECT`), rewrite your query and search PubMed (*Web Fallback*).
- **`Self-RAG` (Four Quality Checkpoints):** Before opening any book, ask *"Do I even need to look this up (`Retrieve?`), or is it a trivial definition?"* When pulling pages, toss off-topic pages (`IsRel`), verify every claim in your draft cites the exact page without inventing doses (`IsSup`), and double-check that your draft actually answered the doctor's question (`IsUse`).

---

## 🤔 Why Does This Matter in Production RAG?
1. **`CRAG` Eliminates Stale/Empty-KB Hallucinations:** Naive RAG either crashes on `"not found"` or blends distractor boilerplate into prompts. Strip-level filtering cuts noise, while conditional fallback rescues missing facts **only** when zero local chunks grade `CORRECT`.
2. **`Self-RAG` Cuts Unnecessary Retrieval & Post-Generation Lies:** `Retrieve?` skips retrieval latency on general reasoning prompts, `IsRel` shields the generator from irrelevant distractors, `IsSup` bounces unsupported claims back for regeneration, and `IsUse` prevents technically grounded non-answers (`"Document X mentions billing"` instead of answering the rate!).
3. **Bounded Retries Always Mandatory:** Every reflection loop (`IsSup` / `IsUse`) MUST carry a strict `attempt < max_retries` exit guard so imperfect queries never spin infinitely.

---

## 👀 What It Looks Like in Code (10 lines max)
```python
# Self-RAG 4-gate LangGraph routing pattern
g.add_conditional_edges("decide", lambda s: "retrieve" if s["need_retrieval"] else "generate_direct")
g.add_edge("retrieve", "grade_is_rel")       # keep ONLY relevant chunks
g.add_edge("grade_is_rel", "generate")
g.add_conditional_edges("verify_is_sup", route_after_support)  # unsupported & retries < 2 -> generate
g.add_conditional_edges("verify_is_use", route_after_utility)  # not_useful & retries < 2 -> rewrite_query
```

---

## ❓ Questions to Ask Yourself After
1. *In `CRAG`, why should `CORRECT + INCORRECT` stay on the local refinement branch rather than burning an external web call — and when SHOULD external fallback fire?*
2. *What is the exact difference between **`IsSup`** (groundedness / hallucination check) and **`IsUse`** (utility check) in `Self-RAG`?*

---

## 🔗 Next Concept to Read
- Practical Labs: [05-05 (`CRAG`)](../../05-rag/05-corrective-rag-crag/README.md) $\rightarrow$ [05-06 (`Self-RAG`)](../../05-rag/06-self-rag/README.md)
- Next Card: `T-28: LangGraph Production Internals, Full-Spec FastMCP & Dynamic Prioritization`

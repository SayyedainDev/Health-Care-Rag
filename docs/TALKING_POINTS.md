# Resume & Interview Talking Points

How to present this project on your resume and defend it in interviews.

---

## Resume bullet points (copy-adapt these)

> **Healthcare Clinic RAG Assistant** — LangChain, LangGraph, FAISS, Groq, LangSmith
>
> - Built a guardrailed RAG chatbot that answers patient queries strictly from clinic policy documents, with source citations and deterministic pre-LLM safety filtering for medical-advice requests.
> - Implemented **HyDE (Hypothetical Document Embeddings)** query transformation and validated it with a custom evaluation harness measuring hit@k and MRR against baseline dense retrieval.
> - Orchestrated a 6-node **LangGraph** stateful workflow with conditional safety/emergency/fallback routing and per-thread conversation memory via checkpointing.
> - Instrumented the full pipeline with **LangSmith** tracing for step-level visibility into agent reasoning, retrieval quality, and latency.

Pick 2–3 bullets; don't list all four on a resume with multiple projects.

---

## The 30-second pitch

"I built a RAG assistant for a healthcare clinic where hallucination is genuinely dangerous. The interesting parts are the retrieval and the safety design: I use HyDE — the LLM writes a hypothetical policy excerpt for each patient question and I search with that, because patients phrase questions very differently from how policy documents are written. And safety doesn't rely on prompting: a deterministic classifier blocks medical-advice requests before the LLM is ever called, routed through a LangGraph workflow with explicit conditional edges. I also built an eval harness to prove HyDE actually improves retrieval, and traced everything with LangSmith."

---

## Likely interview questions & strong answers

### "What is HyDE and why did you use it?"

HyDE = Hypothetical Document Embeddings (Gao et al., 2022). The core problem it solves: **questions and answers live in different regions of embedding space.** A patient asks *"can I drink anything before my test?"* but the document says *"plain water is allowed during the fasting period"* — lexically and semantically these embed differently. HyDE asks the LLM to write a fake policy excerpt that would answer the question; that excerpt is document-shaped, so its embedding lands near the real chunk.

Two design decisions worth mentioning:
1. **I concatenate the original question with the hypothetical excerpt** rather than replacing it — the real keywords are preserved, so HyDE can add signal but not destroy it.
2. **It fails open** — if HyDE generation errors (rate limit, timeout), the tool silently falls back to plain similarity search. Retrieval never breaks.

Trade-off to admit: HyDE adds one extra LLM call per retrieval → extra latency and cost. That's why it's toggleable (`USE_HYDE`) and why I built the eval to check it's worth it.

### "Why LangGraph instead of a simple chain?"

Because the control flow is **conditional, not linear**. Three routes exist after classifying a question: unsafe → fixed safety response (no LLM), emergency/normal → agent, and after the agent: found → answer, not-found → fixed fallback. A chain can't express that cleanly; a graph makes every route explicit, testable, and visible in traces. LangGraph also gives checkpointed per-thread memory for free, which is what makes follow-up questions ("can I drink water during *that time*?") work.

### "How do you prevent hallucination?"

Layered approach:
1. **Retrieval-grounded prompting** — the agent is instructed to answer only from tool output and cite the source file.
2. **Programmatic fallback detection** — the graph inspects whether the retrieval tool actually returned content; if not, a *fixed* fallback string is returned. The "I don't know" path is code, not a prompt hope.
3. **Deterministic safety guardrail** — medical-advice patterns are caught by a keyword classifier *before* the LLM runs. For the highest-risk category I don't trust the model at all.

### "How do you know HyDE actually helps?"

**This is your best answer in the whole interview, because it's a real negative result.** I built `evals/retrieval_eval.py`: 10 labeled questions (question → expected source document), each run through baseline and HyDE retrieval, scored on **hit@3** (correct document in top 3?) and **MRR** (how high was it ranked?).

The result: on my 8-document corpus, **baseline already scored 100% hit@3 / 0.95 MRR — HyDE showed no lift.** The corpus is so small that plain dense retrieval saturates. So I keep HyDE toggleable (`USE_HYDE`), and the eval is the evidence for that decision: I didn't just bolt on a fancy technique and claim it helped — I measured, found it didn't at this scale, and can articulate *when* it would (larger corpus, more chunks per document, patient phrasing further from document language).

Interviewers trust candidates who report negative results far more than ones who claim every technique "improved accuracy." Do not claim a percentage improvement — you'll be asked how you measured it.

Honest limitation to volunteer: 10 questions is a smoke test, not a benchmark. Next step would be a larger corpus + question set where the comparison becomes meaningful, and answer-level metrics (faithfulness/relevance via RAGAS or LLM-as-judge).

### "What does LangSmith give you?"

Step-level traces of every run: which graph route was taken, the agent's tool-call reasoning, the exact HyDE excerpt generated, which chunks FAISS returned, and per-call token counts and latency. When retrieval returns the wrong chunk, I can see *why* (bad hypothetical? bad chunking?) instead of guessing. It's the difference between debugging with print statements and having distributed tracing.

### "Why FAISS / MiniLM / Groq?"

- **FAISS**: 8 documents → in-memory index is the right size; a managed vector DB would be over-engineering. I'd move to pgvector/Qdrant if documents grew or needed persistence + metadata filtering.
- **all-MiniLM-L6-v2**: local, free, fast, 384-dim — fine at this corpus size. Embeddings are normalized so inner-product search behaves as cosine similarity.
- **Groq + Llama 3.3 70B**: free tier, very low latency (nice for the HyDE round-trip), and temperature 0 for deterministic answers.

### "What would you improve with more time?"

- **Hybrid retrieval** (BM25 + dense) with reciprocal rank fusion, and a cross-encoder reranker.
- **Larger eval set + answer-level evals** (faithfulness, groundedness) wired into CI.
- **Smarter guardrails** — keyword matching is transparent and cheap but brittle; a small classifier model or LLM-based moderation layer would catch paraphrases ("what should I swallow for this pain").
- **Persistent memory** — swap `InMemorySaver` for a SQLite/Postgres checkpointer so conversations survive restarts.
- **Streaming responses** in the UI.

Knowing the weaknesses is as impressive as the features — volunteer these before being asked.

---

## Concepts you must be able to explain cold

| Concept | One-liner |
|---|---|
| RAG | Retrieve relevant chunks, stuff them in context, generate a grounded answer |
| Embeddings | Text → vector where semantic similarity ≈ geometric closeness |
| Chunking (500/50) | Small enough for precise retrieval, overlap so facts aren't split across boundaries |
| HyDE | Search with an LLM-generated hypothetical answer instead of the raw question |
| ReAct agent | LLM loops reason → tool call → observe until it can answer |
| LangGraph state | TypedDict flowing through nodes; reducers (`operator.add`) merge updates |
| Checkpointing | Graph state saved per thread_id → multi-turn memory |
| hit@k / MRR | Retrieval quality: did the right doc appear, and how high was it ranked |

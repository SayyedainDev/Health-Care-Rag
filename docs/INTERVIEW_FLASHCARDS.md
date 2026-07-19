# Interview Flashcards (Memorize These)

## Card 1: The 60-Second Pitch
**"Tell me about your project."**

> I built an AI assistant for a healthcare clinic — a domain where hallucination is dangerous. The bot answers questions *only* from clinic policy documents. I added three layers of safety: (1) a keyword classifier blocks medical-advice requests before the LLM runs, (2) retrieval grounding so answers come only from documents, (3) source citations so patients can verify answers. I used HyDE to improve retrieval when patient wording diverges from document text, LangGraph to orchestrate the workflow, and LangSmith to trace every step. The whole thing is evaluated — HyDE showed zero improvement on my small corpus, but the eval harness will catch when it becomes valuable as data scales.

**Time:** 60 seconds. **Delivers:** Problem, solution, 4 techniques, honesty about negative results.

---

## Card 2: RAG in 30 Seconds
**"What is RAG?"**

> Retrieval-Augmented Generation. Instead of the LLM making up an answer from its training data, we first retrieve relevant documents, then use those documents to generate a grounded answer. My project retrieves clinic policy chunks using FAISS embeddings, feeds them to the LLM with the patient's question, and the LLM answers based only on those chunks. This reduces hallucination and lets me cite sources.

---

## Card 3: HyDE in 60 Seconds
**"Why did you use HyDE?"**

> A patient asks "can I drink anything before my test?" but the document says "water is allowed during fasting." These are the same semantically but different lexically, so they embed far apart. HyDE solves this: I ask the LLM to draft a fake policy excerpt for the patient's question, then search with *question + excerpt*. The excerpt is document-shaped, so it embeds close to the real chunks. 

**But here's the honest part:** My eval showed zero improvement on 8 documents — both baseline and HyDE hit 100% accuracy. So HyDE is optional in my code. The value would appear on a larger corpus or more paraphrasing. I kept the eval harness to prove this claim instead of assuming.

---

## Card 4: LangGraph in 45 Seconds
**"Why LangGraph instead of a simple chain?"**

> The workflow has conditional branches: unsafe questions get a fixed safety response (no LLM), emergencies and normal questions hit the agent, and after the agent: found answer → return it, no answer → return fixed fallback. A chain is linear; it can't branch. LangGraph lets me draw this as an explicit state machine with nodes and conditional edges — everyone can see the flow, no magic in prompts. It also gives me per-thread conversation memory automatically, so "can I drink water during *that time*?" understands "that time" = the fasting period from the previous turn.

---

## Card 5: Guardrails in 45 Seconds
**"How do you ensure safety?"**

> I don't rely on prompting. Three layers: (1) **Deterministic classifier** — before the LLM ever runs, I check the question for patterns like "what medicine" or "diagnose me". If found, return a fixed safety response immediately. (2) **Retrieval grounding** — the agent answers only from retrieved chunks; if retrieval found nothing, I return "I don't know" instead of hallucinated advice. (3) **Source citations** — every answer includes the source file, so it's verifiable.

**Limitation:** Keyword matching is brittle (paraphrasing might slip through). Better approaches: a learned classifier or moderation API. But the keyword list is transparent — anyone can audit it.

---

## Card 6: "Your eval is too small"
**You will hear this.** Here's your response:

> You're right, 10 labeled questions is a smoke test. But it's better than zero. The eval harness is designed to scale: as I add more real user questions and annotate answers for correctness, the same pipeline measures them. If this were production, I'd target 50-100 questions with answer-level metrics (faithfulness, relevance) via RAGAS or LLM-as-judge. The architecture supports it; I just haven't scaled yet because the corpus is small. The harness is the tool; the data is the constraint.

---

## Card 7: "Why not just use GPT-4?"
**You will hear this too.** Here's the answer:

> GPT-4 is more capable, but it doesn't solve the safety problem. Prompting "please refuse medical advice" is a *suggestion*, not a guarantee — I've seen GPT-4 ignore safety instructions. For healthcare, I need guardrails at the *code* level that run before the model. That's why I use a keyword classifier before calling the LLM at all. Also, Groq is free and faster than OpenAI (matters for HyDE latency). I'm not married to Llama — the architecture works with any LLM. I chose the tool that balanced cost, speed, and safety.

---

## Card 8: "Keyword guardrails are too brittle"
**Expected objection.**

> Absolutely. Paraphrases like "what should I swallow for this pain?" might slip through. The right solution is a small classifier model or semantic moderation API. But at launch with a small user base, a transparent keyword list is *auditable* — anyone can see what gets blocked and agree it's reasonable. As I get real user data and false negatives appear, I upgrade to a learned model. Transparency beats sophistication when safety matters.

---

## Card 9: Related GenAI Concepts (Why you're qualified)
**"What else do you know about this space?"**

Pick 2-3:

- **Prompt engineering alone isn't enough** — you need code-level constraints for critical applications.
- **Chain-of-thought is implicit in ReAct** — the agent reasons step-by-step (think → act → observe), which is more robust than end-to-end generation.
- **Few-shot learning could help** — if I include 2-3 examples in the system prompt, the LLM sees the expected format and hallucinates less.
- **Token counting / cost optimization** — HyDE costs 2x the tokens (draft excerpt + agent thinking). For scale, I'd optimize by semantic caching or using a cheaper model for HyDE.
- **RAGAS evaluation** — measures faithfulness (no hallucination) and relevance (answers the question). Missing from my current evals.

---

## Card 10: Three Improvements You'd Make
**"What would you do differently?"**

1. **Hybrid retrieval** — BM25 (keyword) + dense (embeddings) with reciprocal rank fusion. Catches queries where keywords matter.
2. **Cross-encoder reranker** — retrieve 10 chunks, rerank with a small model, return top-3. Improves precision without much latency cost.
3. **Larger eval set + answer-level metrics** — 50-100 questions with LLM-as-judge scoring faithfulness. Data-driven optimization beats guessing.

**Why mention these:** Shows you know retrieval trade-offs, reranking is useful, and evals scale. You've thought about next steps.

---

## Card 11: The Three-Layer Defense (Your safety pitch)
**Interviewer:** "How do you make sure the bot doesn't give bad medical advice?"

**You:**
1. **Layer 1**: Deterministic keyword guardrail — blocks unsafe questions *before* LLM (no model randomness).
2. **Layer 2**: Retrieval grounding — answers come *only* from clinic documents; if retrieval finds nothing, bot says "I don't know."
3. **Layer 3**: Source citations — every answer includes the document it came from, so it's verifiable.

**Limitation to mention:** Keyword matching is transparent but brittle. Next upgrade: learned classifier.

---

## Card 12: The Honest Answer (Interview-winning)
**"Your HyDE eval showed zero improvement. Why keep it?"**

> Because the absence of evidence is evidence. On 8 documents, both methods saturate at 100% hit@3 — HyDE adds latency and cost for zero gain. So I kept it optional and documented the non-result. But the eval harness stays because it's the tool for answering this question as the corpus grows. If we scale to 1000 documents and user questions become more paraphrased, the same harness will show whether HyDE helps. I'd rather measure than assume, and admit negative results than fake positive ones.

**Why this wins:** Shows critical thinking, honesty, and data-driven thinking. You sound mature.

---

## Card 13: The Architecture Diagram (Draw This)

```
Question → classifier → unsafe? → safety_node → "I'm not a doctor" → memory → answer
              ↓
           normal/emergency
              ↓
          run_agent (ReAct)
              ↓
     clinic_policy_search tool
         ├─ HyDE: LLM drafts excerpt
         ├─ embed: question + excerpt
         └─ FAISS: get top-3 chunks
              ↓
          agent reads chunks
              ↓
         found answer? → yes → memory → answer
              ↓
            no
              ↓
         fallback_node → "not in docs" → memory → answer
```

**One sentence each:**
- **Classifier**: Stop bad questions before LLM
- **HyDE**: Draft fake policy so search finds real ones
- **Memory**: Remember previous turns (per thread_id)
- **Fallback**: Honest "I don't know" beats hallucination

---

## Card 14: Embeddings (ELI5)
**"How do embeddings work?"**

> Text → numbers that encode meaning. I use `all-MiniLM-L6-v2` which turns every chunk and question into a 384-dimensional vector. Vectors with similar meaning point in similar directions. So FAISS measures how close the question vector is to each chunk vector — closest ones are most relevant. Why MiniLM? It's small (fast, free), local (no API), and good enough for this domain.

---

## Card 15: The Closing Line
**When they ask "Do you have questions for us?"**

Don't ask about salary/vacation. Ask:

> "How do you handle safety in your LLM applications? Do you have observability (tracing) for debugging, or just logs?"

**Why:** Shows you care about the right problems (safety + debugging). You sound thoughtful, not just eager.

---

## Card 16: If You Get Stuck
**"I don't know" is better than bullshit.** Say:

> "That's a great question. I haven't explored [X] yet, but my instinct is [Y]. How would you approach it?"

This shows honesty and invites collaboration. Interviewers prefer this over made-up answers.

---

## Card 17: Tone Tips
- **Confident but humble** — you built something real, but you know its limits
- **Data-driven** — point to measurements (evals, metrics) not claims
- **Think operationally** — mention tracing, cost, latency, not just accuracy
- **Admit gaps** — say "I'd upgrade to X" instead of pretending current approach is perfect

---

## Practice Routine (30 Minutes Before Interview)

1. **(5 min)** Recite Card 1 (60-second pitch) without notes 3 times
2. **(5 min)** Recite Cards 2-5 (RAG, HyDE, LangGraph, Guardrails) once each
3. **(5 min)** Draw Card 13 (architecture) on paper from memory
4. **(5 min)** Practice Card 9 (related concepts) — pick 2 to mention naturally
5. **(5 min)** Skim Cards 6-8 (objections you'll face) and practice responses
6. **(5 min)** Close your eyes, visualize a patient question flowing through your system

**You are ready.**

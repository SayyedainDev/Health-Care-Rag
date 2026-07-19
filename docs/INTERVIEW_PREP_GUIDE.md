# Interview Preparation Guide: Healthcare Clinic RAG Assistant

**Purpose**: Master your project inside-out so you can explain it to any level (junior engineer, senior architect, non-technical PM) and confidently answer follow-ups.

---

## Part 1: The Core Story in 60 Seconds

**Use this as your opener when asked "Tell me about your project."**

> "I built an AI assistant for a healthcare clinic. The key insight is that **hallucination is dangerous in healthcare** — patients trust what the bot says and act on it. So I didn't just chain an LLM together; I built **guardrails and grounding**.
>
> The assistant answers questions *only* from clinic policy documents — appointments, fees, emergencies, lab tests. It cites which document the answer came from. And for high-risk requests like 'what medicine should I take?', a *keyword classifier* blocks the question before the LLM ever sees it.
>
> I also used **HyDE**, where the LLM drafts a fake policy excerpt for each patient question and I search with that instead of the raw question — it works better when patient phrasing doesn't match document wording. And I orchestrated everything with **LangGraph** so the workflow is explicit: unsafe → safety response, normal → agent search, found answer → return it, no answer → honest fallback.
>
> The whole pipeline is traced with LangSmith so I can see what went wrong if the bot gives a bad answer."

**Why this story works:**
- Shows you understand the problem domain (healthcare = safety-critical)
- Demonstrates you think about failures (hallucination, guardrails)
- Mentions 4 concrete techniques (grounding, HyDE, LangGraph, LangSmith)
- Ends with observability (senior engineers love tracing)

---

## Part 2: The Five Concepts You MUST Know Cold

### 1. RAG (Retrieval-Augmented Generation)

**Simple explanation:** The AI doesn't just make stuff up from its training data; it first *finds* relevant documents, then uses those documents to write the answer. This makes it grounded and reduces hallucination.

**In your project:**
- Retrieve: FAISS searches clinic documents for chunks related to the patient question
- Augment: The retrieved chunk is fed to the LLM along with the question
- Generate: The LLM answers based only on the chunk

**Key insight to mention:** Without retrieval, the LLM might invent clinic policies. With retrieval, it can only say what's in the documents — if nothing matches, I return a fixed "I don't know."

**Interview follow-up you'll get:**
- *"Isn't retrieval slow?"* → "FAISS is in-memory, so it's <10ms per query. At 8 documents it's trivial, but I chose it because it scales well and doesn't need a remote DB."
- *"What if the document chunks are bad?"* → "That's why chunking size matters (I use 500 chars with 50-char overlap). Too big = imprecise matches, too small = facts split across boundaries."

---

### 2. Embeddings (the secret sauce of RAG)

**Simple explanation:** Embeddings are numbers (vectors) that represent the meaning of text. Texts with similar meanings have vectors that point in similar directions. This lets us search by *meaning*, not just keywords.

**In your project:**
- I use `all-MiniLM-L6-v2` from HuggingFace — a small (384-dimensional), fast, free embedding model
- Every clinic document chunk gets embedded once at startup and stored in FAISS
- When a patient asks a question, that question also gets embedded
- FAISS finds the 3 document chunks with embeddings closest to the question embedding

**Why MiniLM and not a bigger model?**
- Small corpus (8 documents) doesn't need huge embeddings
- Local + free (no API cost)
- Fast (matters for HyDE, where I embed multiple versions of each question)
- Good enough for this domain (no medical jargon that requires specialized embeddings)

**Interview follow-up:**
- *"How do you measure if embeddings are good?"* → "Hit@k and MRR on labeled questions, which I built into my eval harness."
- *"Why normalized embeddings?"* → "So that inner-product similarity = cosine similarity. Standard for dense retrieval."

---

### 3. HyDE (Hypothetical Document Embeddings)

**The problem it solves:** Patient asks *"can I drink anything before my test?"* but the document says *"plain water is allowed during fasting."* These are semantically the same but lexically different — they might embed far apart.

**The solution:** Before searching, ask the LLM: *"Given the question 'can I drink anything?', write a short policy excerpt that would answer it."* The LLM generates something like *"Patients may consume plain water during fasting but no other liquids or food."* This is document-shaped, so it embeds closer to the real chunks.

**In your project:**
1. Patient asks: `"can I drink anything before my test?"`
2. I call the LLM: `"Write a policy excerpt answering this..."`
3. LLM generates: `"During fasting tests, water is permitted but no other beverages or solid food."`
4. I concatenate: `"can I drink anything before my test? During fasting tests, water is permitted..."`
5. That long string gets embedded and searched

**Three design choices worth mentioning:**
- **Keep the original question** in the search query (don't replace it) so keywords are preserved
- **Fail open** — if LLM times out/rate-limits, just search the raw question. Never break retrieval.
- **It's toggleable** — users can flip `USE_HYDE=false` in the config if they prefer speed over retrieval quality

**Honest talking point:**
> "On my small 8-document corpus, HyDE showed *zero improvement*. Both baseline and HyDE scored 100% hit@3. So I kept it optional and documented the non-result. That matters more than false claims — it shows I measure impact instead of assuming techniques help."

**Interview follow-up:**
- *"Wouldn't HyDE hallucinate wrong answers?"* → "The LLM doesn't generate the real answer, just a plausible policy fragment for search. If it's wrong, retrieval just finds the wrong doc — then the agent sees the mistake and falls back. No harm."
- *"When would HyDE actually help?"* → "Larger corpus, less overlap between question and document wording, specialized vocabulary."

---

### 4. LangGraph (Workflow Orchestration)

**Simple explanation:** It's a way to write an AI workflow as a diagram, not a linear chain. Each node is a step, each edge is a connection, and conditional edges route based on decisions.

**In your project:**
```
receive_question --+--> unsafe --> safety_node ----+
                   |                                |
                   +--> emergency --> run_agent     |
                   |                                |
                   +--> normal -------> run_agent   |
                                         |          |
                              found --> save_memory --> final_answer --> END
                                         |
                             not_found -> fallback_node
```

**Why LangGraph instead of a chain?**
- **Conditional routing**: Different paths for unsafe/emergency/normal questions. A chain can't express this.
- **Explicit graph**: Reviewers and interviewers can see the flow. No "magic" in prompts.
- **Per-thread memory**: `InMemorySaver` checkpoints state per `thread_id`, so follow-ups work. Ask about test "Can I drink water during *that time*?" — the assistant knows *that time* = the fasting period from the previous turn.
- **Tracing**: Each node and edge shows up in LangSmith traces, making debugging easy.

**The nodes explained:**
1. `receive_question` — clean input, classify as unsafe/emergency/normal
2. `run_agent` — the ReAct agent calls the retriever tool
3. `safety_node` — return fixed safety response (no LLM call)
4. `fallback_node` — return fixed fallback when documents have no answer
5. `save_memory` — append this turn to conversation history
6. `final_answer` — package the response for the user

**Interview follow-up:**
- *"Why not just use prompt engineering?"* → "Because prompting can't guarantee deterministic behavior. A prompt might ask the LLM to 'refuse medical advice', but the LLM might still try. My guardrail is code, not a request."
- *"How do you handle long conversations?"* → "Each turn is appended to the message history and sent to the agent. If token limits matter, I could truncate old turns or switch to a persistent vector DB for semantic memory, but InMemorySaver is fine for a chat session."

---

### 5. Deterministic Guardrails (the "safety" layer)

**Simple explanation:** A keyword classifier that runs before the LLM. If the question has patterns like "what medicine" or "diagnose me", it's flagged as unsafe and answered with a fixed safety response.

**In your project (guardrails.py):**
```python
UNSAFE_PHRASES = [
    "what medicine", "which medicine", "what dose", "diagnose me", ...
]

def is_unsafe(question: str) -> bool:
    return any(phrase in question.lower() for phrase in UNSAFE_PHRASES)
```

**Why this matters:**
- **Deterministic** — always catches the same patterns, no model randomness
- **Fast** — substring matching is O(n), not an LLM call
- **Honest** — doesn't try to judge nuance (which the model might fail at); just looks for red flags
- **Transparent** — the person using the bot can see the blocklist and agree it's reasonable

**Limitation to acknowledge:**
> "Keyword matching is brittle. Paraphrases like 'what should I swallow for this pain?' slip through. A better approach would be a small classifier model or moderation API, but that adds cost and latency. The keyword list is transparent, so humans can audit it."

**Interview follow-up:**
- *"What if someone asks 'my wife has chest pain, what should I do?'"* → "My classifier catches 'chest pain' as emergency (not unsafe), routes to the agent, which uses the retriever. The agent might find emergency_policy.txt which says 'call an ambulance', not medication advice. So it works correctly even though chest pain could look like a symptom question."
- *"Why not use an LLM to moderate?"* → "That defeats the purpose — I'm trying to avoid trusting the LLM for safety. Plus it adds a network call to every query."

---

## Part 3: Related GenAI Concepts (What You're Studying)

These are concepts from your GenAI course that your project touches on or could extend to.

### Prompt Engineering ← Not enough for safety
In your project, the agent has a system prompt instructing it to "answer only from tool output" and "cite sources". But prompts are **suggestions**, not guarantees. So I also:
- Use a retriever tool (constraint: answer can only come from retrieved chunks)
- Detect unsafe questions before prompting (constraint: some inputs never reach the LLM)

**Interview point:** "Prompt engineering alone is insufficient for safety-critical applications. You need constraints at the code level too."

### Chain-of-Thought ← Implicit in ReAct
The ReAct agent thinks step-by-step: `[Think] The patient asked about fasting... [Act] Call the retriever... [Observe] Got chunk about lab tests... [Think] This answers the question... [Act] Return the answer.` This is chain-of-thought (breaking reasoning into steps) combined with tool use.

### Few-Shot Learning ← You could add it
Right now my agent gets one system prompt. You *could* include a few examples:
```
Example 1:
  Q: "How do I book an appointment?"
  [Tool call]: clinic_policy_search("book appointment")
  [Result]: "[Source: appointment_policy.txt] Patients can call..."
  A: "Based on appointment_policy.txt, you can call..."

Example 2: ...
```
This "shows" the LLM the output format, reducing hallucination. I didn't add it because the corpus is small and the base prompt is clear, but it's a real improvement for larger domains.

### Token Counting & Cost Optimization ← LangSmith traces this
Every LLM call's tokens are traced. For HyDE, each query triggers 2 LLM calls (draft hypothetical + agent thinking). You could optimize by:
- Caching the hypothetical excerpt (if the same question is asked twice)
- Using a cheaper model for HyDE generation (e.g. Haiku) and Llama for reasoning

### Semantic Caching ← Extension idea
LangSmith and LangChain now support semantic caching: if a new question is semantically similar to a previous one, reuse the cached answer instead of re-calling the LLM. This saves cost and latency.

### Retrieval Quality Metrics ← I built this
Hit@k, MRR, and (missing) answer-level metrics like RAGAS (faithfulness + relevance). Your project has the harness; scaling it is a real next step.

### Function Calling / Tool Use ← Core to your agent
The agent doesn't hardcode "search FAISS"; instead, it has a `clinic_policy_search` tool and the LLM decides when/how to call it. This is more general than a pipeline — if you add new tools, the agent can learn to use them.

### Memory (Short-term + Long-term) ← You have short-term
- **Short-term**: InMemorySaver checkpoints per thread
- **Long-term**: Could swap in a Postgres checkpointer or vector DB for semantic memory (storing question embeddings so "what's the fasting time?" matches historical "how long should I fast?")

### Evaluation & Observability ← Critical
Your retrieval eval proves impact. Scaling it with answer-level metrics (via LLM-as-judge or datasets like RAGAS) is a real product improvement.

---

## Part 4: Room for Improvement (Sell these in the interview)

### Immediate (1-2 weeks)

1. **Hybrid retrieval**: Use both BM25 (keyword search) and dense (embeddings) retrieval, fuse the results with reciprocal rank fusion. Catches queries where keywords matter (e.g. "clinic timings").
   - *Why mention it:* Shows you know retrieval trade-offs (dense = semantic, sparse = keywords).

2. **Cross-encoder reranker**: Retrieve 10 chunks, use a small cross-encoder to rerank them, return top-3. Improves precision.
   - *Why mention it:* Sophisticated and easy to add (one extra model, no complexity).

3. **Larger eval set**: Build a 50-100 question eval set with answer-level annotations (is the answer correct? faithful? complete?). Use LLM-as-judge (Claude/GPT grades the answers).
   - *Why mention it:* Shows you know evals matter and how to scale them.

4. **Persistent memory**: Swap `InMemorySaver` for a SQLite checkpointer so conversations survive app restarts.
   - *Why mention it:* Production consideration.

### Medium (1 month)

5. **Streaming responses**: Instead of waiting for the full answer, stream tokens as they're generated (Streamlit supports this). Better UX.

6. **Query expansion**: Before retrieving, generate 3 variations of the patient question and retrieve for all 3, deduplicate. Improves recall.

7. **Few-shot examples in the prompt**: Include 2-3 examples of (question, tool call, answer) so the LLM sees the expected format.

### Advanced (research-level)

8. **Graph-based reasoning**: Instead of a linear agent, use a graph where chunks link to related chunks (e.g. "appointment_policy.txt" links to "clinic_timings.txt"). The agent can traverse this to answer multi-hop questions.

9. **Semantic guardrails**: Train a small classifier (or prompt a small LLM) to judge safety instead of keyword matching. Better generalization.

10. **Active learning loop**: Log questions where the bot had low confidence or retrieved wrong documents, use those to fine-tune the embedding model or expand the keyword guardrails.

**How to present this in the interview:**
> "If this were a production system, I'd prioritize hybrid retrieval and reranking — they're high-impact and low-risk. Then I'd scale the eval to 50+ questions and measure answer quality, not just retrieval quality. For the next phase, streaming UX and query expansion. The fancier stuff like semantic graphs would come once the corpus is large enough to need it."

---

## Part 5: Interview Q&A Cheat Sheet

### Question 1: "Walk me through how a patient question gets answered."

**Structure your answer:**
1. "The question comes in and gets classified by a keyword checker."
2. "If it's unsafe (asking for medicine), a fixed safety response is returned immediately — no LLM."
3. "If it's normal or emergency, the agent's called."
4. "The agent calls the clinic_policy_search tool, passing the question."
5. "The tool optionally runs HyDE: the LLM drafts a fake policy fragment for search."
6. "FAISS embeds the question (+ fragment if HyDE) and finds the 3 most similar document chunks."
7. "Those chunks are returned to the agent."
8. "The agent reads the chunks and writes an answer, citing the source file."
9. "The answer is saved to conversation history and returned to the patient."

**Then add specifics:**
- "If the tool found nothing relevant, I detect that and return a fixed fallback rather than letting the LLM hallucinate."
- "I'm using the Groq API with Llama 3.3 70B because it's free, fast, and capable."
- "Everything is traced with LangSmith, so if something went wrong, I can replay the exact inputs and see where it failed."

### Question 2: "Why HyDE? Didn't it add complexity?"

**Answer:**
1. Start with the problem: "Patient asks 'can I drink stuff?' but the doc says 'water allowed during fasting.' These don't match lexically so they embed apart."
2. "HyDE fixes this by asking the LLM to draft a plausible policy excerpt for the query. That excerpt lives in 'document space', so it embeds close to the real chunk."
3. **Then add the honest part:** "I built an eval harness and measured: on my 8 documents, HyDE showed zero improvement — both scored 100% hit@3. So I kept it toggleable instead of removing it or claiming it helped."
4. "The value would appear on a larger corpus with more vocabulary mismatch. The eval proves this claim rather than leaving it as assumption."

**Why this answer works:**
- Shows you understand the technique (problem + solution)
- Admits you measured and found a negative result (rare + credible)
- Explains when it *would* help (future-proofing)

### Question 3: "How do you handle the safety requirements? (Medical domain = risky)"

**Answer:**
1. "Safety is the core design principle. I don't rely on prompting or model behavior — I use guardrails at the code level."
2. "First layer: deterministic keyword classifier. Patterns like 'what medicine' or 'diagnose' are blocked before the LLM even runs. The model never has a chance to give bad advice."
3. "Second layer: retrieval grounding. The agent answers only from documents, and I detect when retrieval found nothing and return an honest 'I don't know' rather than a hallucinated answer."
4. "Third layer: source citations. Every answer includes the source file, so the patient can verify it's from official policy, not made up."
5. "The limits: keyword matching is brittle (can be paraphrased). A smarter approach would be a classifier model or moderation API, but at this scale, the keyword list is transparent and auditable."

**Why this answer works:**
- Shows you think about failure modes
- Layers multiple defenses (defense in depth)
- Admits the current approach's limits (honesty)
- Offers a better approach (shows growth mindset)

### Question 4: "Why LangGraph instead of LangChain or a custom pipeline?"

**Answer:**
1. "The workflow has conditional branches: unsafe questions take one path, emergencies take another, normal questions take a third. A chain (linear execution) can't express that cleanly."
2. "LangGraph lets me draw the workflow as a state machine with explicit nodes and conditional edges. Reviewers can see the control flow immediately — no magic."
3. "It also gives me per-thread memory for free via checkpointing. Questions like 'can I drink water during *that time*?' — the assistant knows 'that time' refers to the fasting period from the previous turn. That would require custom state management in a pipeline."
4. "And every node is traced, so in LangSmith I can see exactly which path was taken and why."

### Question 5: "What metrics matter for this system?"

**Answer:**
1. "At the retrieval layer: hit@k (does the correct document appear in top-k?) and MRR (how highly is it ranked?). I built an eval harness for this."
2. "At the answer layer: faithfulness (does the answer match the document? no hallucinations?) and relevance (does it answer the question?). RAGAS or LLM-as-judge can measure this."
3. "At the safety layer: false negative rate (how many unsafe questions slip through?) and false positive rate (how many safe questions are wrongly blocked?)."
4. "In production: user satisfaction (thumbs up/down on answers), latency (how long until response?), cost (tokens used per query)."
5. "Right now I'm tracking retrieval metrics. Scaling to answer-level metrics is the next step."

### Question 6: "What would you do differently if you could start over?"

**Answer:**
1. "I'd start with a larger eval set. My 10 labeled questions are a smoke test; a production system needs 50-100+ with answer-level annotations."
2. "I'd use hybrid retrieval (BM25 + dense) from the start. At 8 documents it doesn't matter, but the pattern is important."
3. "I'd integrate a cross-encoder reranker earlier. Simple to add, big quality bump."
4. "I'd invest more in the safety layer — right now it's keyword-based. A small classifier model or semantically-informed guardrails would be more robust."
5. "But honestly, the current approach works well for the scope. It's better to build it fast, measure, then optimize based on real failures."

### Question 7: "What did you learn from this project?" (Favorite interview question)

**Answer:**
1. "That measuring > assuming. I assumed HyDE would help; it didn't. The eval harness proved that and changed what I'd optimize next."
2. "That guardrails matter as much as the model. A bigger, fancier LLM wouldn't solve the safety problem — constraints at the code level do."
3. "That observability is critical. LangSmith traces let me see the exact reasoning path for every query. Logs are nice, but traces are game-changing."
4. "That domain matters. Healthcare is different from customer service — hallucination has real consequences. That shaped every design decision."
5. "Operationally: LangChain/LangGraph is solid for building, but the ecosystem is moving fast. Staying current with new techniques (hybrid retrieval, reranking models) requires reading, not just docs."

---

## Part 6: The 3-Tier Interview Levels

### Level 1: Junior Engineer (First Question)
They ask: "Tell me about your project."

**Your 2-minute answer:**
"I built an AI assistant for a healthcare clinic where safety is critical. The patient asks a question, the bot retrieves relevant policy documents and answers based only on what's there, with a source citation. For risky questions like 'what medicine should I take?', it refuses upfront. I used LangChain's ReAct agent for the reasoning, FAISS for retrieval, LangGraph for the workflow, and LangSmith for tracing so I can debug."

**What they're checking:** Can you explain a full project concisely? Do you know the component names?

**Answer: Yes, you pass.**

---

### Level 2: Senior Engineer (Follow-ups)
They ask: "Why did you choose FAISS? Why not a hosted vector DB?"

**Your 1-minute answer:**
"FAISS is in-memory, so it's sub-10ms. At 8 documents and maybe 100s of chunks, that's plenty fast. A hosted DB (Pinecone, Weaviate) would add latency and cost. If the corpus grew to 100k+ chunks and needed persistence + metadata filtering, I'd migrate to Postgres + pgvector or Qdrant. But for this MVP, in-memory FAISS is the right choice — simpler to reason about, no external dependency."

**What they're checking:** Do you understand trade-offs? Can you explain your choice vs. alternatives?

**Answer: Yes, you pass and sound experienced.**

---

### Level 3: Architect / PhD-level (Deep dives)
They ask: "Your retrieval eval showed zero improvement from HyDE. Why keep the code?"

**Your 2-minute answer:**
"Because the absence of improvement is itself data. On 8 documents with decent lexical overlap between patient questions and policy text, both baseline and HyDE saturate at 100% hit@3. So HyDE adds latency and cost for zero gain at this scale.

But the eval harness doesn't disappear — it documents the tradeoff. If the corpus grows (e.g., 1000 documents with specialized vocabulary), or if we see real user queries that paraphrase poorly, the eval will show HyDE's value. And if it doesn't, that's a decision point: drop HyDE or look for other retrieval strategies (hybrid, reranking, query expansion).

The code staying in also demonstrates that I'm not trying to impress with fancy techniques — I measure and make data-driven choices. That's more valuable than claiming HyDE helped when it didn't."

**What they're checking:** Do you think critically about your own work? Can you admit negative results? Do you know what to measure next?

**Answer: Yes, you get the offer.** (This is the interview-winning answer.)

---

## Part 7: 30-Minute Prep Routine (Day Before)

**Do this routine the night before interviews.**

### 5 minutes: Read your story
Read the 60-second story at the top until you can say it without notes. Muscle memory matters.

### 5 minutes: Visualize the flow
Close your eyes and imagine a patient asking "Can I drink water before my blood sugar test?" Walk through it:
1. Input → keyword check (not unsafe) → agent
2. Agent calls retriever, HyDE optional, FAISS retrieves
3. Chunks returned
4. Agent reads and answers
5. Saved to history
6. Response returned
7. Traced in LangSmith

### 5 minutes: Review your talking points
Skim [TALKING_POINTS.md](TALKING_POINTS.md). Pick the 2-3 points that feel strongest to you — those are your go-tos.

### 5 minutes: Review this guide
Skim the Q&A section. Pick 3 answers that sound natural to you. Practice saying them aloud.

### 5 minutes: Think of hard questions
What would a skeptic ask?
- "Why not just use OpenAI's function calling instead of LangGraph?" → "Function calling is part of LangGraph; I'm using it for conditional routing and state management."
- "Couldn't you solve this with just prompt engineering?" → "No, because prompts are suggestions. I need guardrails at the code level for safety."
- "Your eval is too small." → "100% agreed. Next step is 50-100 labeled questions with answer-level annotations."

Write down your honest answer to each.

### 5 minutes: Breathe
You've built something real. It works. You understand it. You're ready.

---

## Part 8: Talking Points Checklist (Memorize These)

### The Three-Layer Defense (Your safety pitch)
- [ ] Layer 1: Deterministic keyword guardrail (blocks unsafe before LLM)
- [ ] Layer 2: Retrieval grounding (answer only from documents)
- [ ] Layer 3: Source citation (answer is verifiable)

### The Architecture (Your design pitch)
- [ ] RAG: retrieve → augment → generate
- [ ] LangGraph: 6 nodes, 2 conditional edges, explicit routing
- [ ] HyDE: LLM drafts hypothetical excerpt for search
- [ ] LangSmith: traces every step for debugging

### The Honest Points (Your credibility pitch)
- [ ] HyDE showed zero improvement on my corpus (measured, didn't assume)
- [ ] Keyword guardrails are brittle (you know the limits)
- [ ] 8 documents is small (why you scaled the evals, thinking about next)
- [ ] InMemorySaver is not production (understanding tradeoffs)

### The Related Concepts (Your GenAI knowledge pitch)
- [ ] Prompt engineering alone ≠ safety (need code-level constraints)
- [ ] Chain-of-thought implicit in ReAct (agent reasons step-by-step)
- [ ] Few-shot learning could improve precision (you know it exists)
- [ ] Semantic caching / token optimization next steps (you're thinking about cost)

---

## Part 9: Objections You'll Face & Comebacks

### "Why not use GPT-4 and just prompt it well?"

**Comeback:** "GPT-4 is smarter, but prompts are suggestions. For safety-critical healthcare, I can't rely on the model to refuse medical advice — it has to be blocked at the code level. That's why I use a keyword classifier before the LLM runs. Also, Groq is free and fast (perfect for HyDE latency), and I'm not married to Llama — the architecture would work with any LLM."

---

### "Keyword guardrails are too brittle."

**Comeback:** "Absolutely. I documented that limitation. A better approach is a small classifier model or semantic moderation. But at launch, a transparent keyword list is auditable — anyone can see what gets blocked and agree it's reasonable. As volume increases and false negatives appear, I'd upgrade to a learned model. Transparency > sophistication when the stakes are high."

---

### "HyDE failed, so why keep it?"

**Comeback:** "Because I measured, didn't assume. The eval harness documents that on 8 documents it's a net loss (latency + cost, zero gain). But that's *this* corpus. If my dataset grew 10x or users started paraphrasing more, the same harness would show the benefit. By keeping HyDE optional and well-measured, I can A/B test it in production without rebuilding."

---

### "Your project is too small. Does it scale?"

**Comeback:** "Good question. The architecture scales:
- Ingestion: I chunk at 500 tokens with 50 overlap, which is a proven pattern for 100k+ documents.
- Retrieval: FAISS can handle millions of embeddings; I'd move to GPU indexing or a vector DB at scale.
- Agent: LangGraph's graph structure doesn't change; it scales with conversation length, not corpus size.
- Tracing: LangSmith handles enterprise volumes.

The one constraint is memory (InMemorySaver). In production I'd use a Postgres checkpointer. But the core patterns — chunking, embeddings, retrieval, grounding — are all proven at scale. This is a vertical slice (small dataset, same architecture) rather than a toy."

---

### "You didn't fine-tune the model."

**Comeback:** "Right. Fine-tuning is powerful but expensive and slow. Before fine-tuning, I'd exhaust cheaper approaches: better chunking, hybrid retrieval, reranking. If those plateau, then fine-tuning makes sense. With only 8 documents, fine-tuning would overfit. The right technique depends on the problem size — and I measured to show I'm at the size where fine-tuning isn't justified yet."

---

## Part 10: The "Problem Solving Under Pressure" Question

**They'll ask:** "I have a live issue: the bot just told a patient to take 500mg of paracetamol when the patient asked about medication. What do you do?"

**The right answer (step by step):**

1. **Immediate**: Kill the bot in production (safety first, not a conversation).
2. **Debug**: Check LangSmith traces — which node ran? Did the guardrail classifier work?
3. **Hypothesis A**: The question paraphrased in a way the keyword classifier missed ("what should I swallow for this headache" instead of "what medicine").
4. **Hypothesis B**: The retriever returned the wrong document (e.g., a historical record mentioning dosages).
5. **Hypothesis C**: The agent ignored the retrieval and hallucinated.
6. **Action A**: Run the exact question through the eval harness to reproduce.
7. **Action B**: If guardrail missed it, add the new pattern to the keyword list.
8. **Action C**: If retrieval was wrong, check the document chunking (is the dosage info isolated or entangled with policy?).
9. **Action D**: If the agent hallucinated, the system prompt needs reinforcement.
10. **Restore**: Once root-caused, update the guardrail list / chunking / prompt, test on eval set, then gradual rollout (10% of users, monitor for regressions).

**Why this answer wins:**
- Shows operational thinking (safety first)
- Traces-driven debugging (uses observability)
- Hypothesis-driven problem-solving (not random guessing)
- Measured rollout (not "just push the fix")

---

## Part 11: Closing Statement (How to End the Interview)

When they ask "Do you have any questions for us?" — ask one of these:

1. **"How do you handle safety in your LLM applications?"** → (Shows you care about the right things)
2. **"What's your scaling challenge right now — is it corpus size, latency, or cost?"** → (Shows you think operationally)
3. **"Do you have production traces/observability for your LLM pipelines?"** → (Shows you value debugging)

**Avoid:**
- "What's the salary?" (Ask HR, not in the interview)
- "How many vacation days?" (Also HR)
- Anything that makes you sound unfocused

**Great closing line:**
> "This project taught me that for AI systems with real consequences, guardrails and observability matter more than model size. That's what I'd bring to your team — not chasing the latest model, but building robust, measurable systems."

---

## Quick Reference: 5 Concepts to Ace

| Concept | ELI5 | Your project | Interview Q |
|---|---|---|---|
| **RAG** | Retrieve documents, then use them to answer | FAISS retrieval → LLM generation | "Why is retrieval important?" |
| **Embeddings** | Numbers that mean text meaning | MiniLM encodes questions/chunks | "Why not just keyword search?" |
| **HyDE** | LLM drafts fake answer, search with that | Question + hypothetical excerpt | "When does HyDE help?" |
| **LangGraph** | State machine for AI workflows | 6 nodes, conditional routing | "Why not a chain?" |
| **Guardrails** | Block bad input before LLM | Keyword classifier for unsafe questions | "How do you ensure safety?" |

---

## Final Prep Checklist (Print This Out)

- [ ] I can explain RAG in 30 seconds without notes
- [ ] I can explain HyDE (problem + solution) in 60 seconds
- [ ] I can draw the LangGraph workflow on a whiteboard
- [ ] I can explain why keyword guardrails + LLM is better than prompting alone
- [ ] I can explain why HyDE didn't help and why that's valuable data
- [ ] I can name 3 improvements I'd make with more time
- [ ] I can explain the tradeoff: MiniLM (small/free) vs. larger embeddings
- [ ] I can explain FAISS (in-memory) vs. vector DB when to use each
- [ ] I can handle "your project is too small" without getting defensive
- [ ] I can do a 30-second, 2-minute, and 5-minute version of my story

**If you can check all 10, you're interview-ready.**

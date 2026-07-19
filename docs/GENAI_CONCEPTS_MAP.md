# GenAI Concepts: What Your Project Covers

This doc maps concepts from a typical GenAI course to your project, so you can confidently say "I implemented X" in interviews.

---

## Core GenAI Concepts

### ✅ You Have This

#### 1. **LLM Fundamentals**
- **Transformers & Attention** → You use Llama 3.3 70B from Groq
- **Prompt Engineering** → System prompt for the ReAct agent; HyDE generation prompt
- **Temperature & Sampling** → You set `temperature=0` for deterministic answers
- **Context Windows** → You manage message history per thread (InMemorySaver)
- **Token Limits** → Groq API respects token limits; you could count tokens per LangSmith trace

**Interview angle:** "I understand that LLMs are probability engines, not deterministic reasoners. That's why I layer guardrails at the code level rather than trusting prompts."

---

#### 2. **Embeddings**
- **Dense Vectors** → `all-MiniLM-L6-v2` (384-dim)
- **Semantic Similarity** → FAISS nearest-neighbor search
- **Normalized Embeddings** → Inner-product search = cosine similarity
- **Embedding Models** → You chose a lightweight model (speed/cost tradeoff)

**Interview angle:** "I understand embeddings are a learned representation of meaning. That's why HyDE works — it puts questions and documents in the same embedding space."

---

#### 3. **Retrieval-Augmented Generation (RAG)**
- **Document Loading** → DirectoryLoader, TextLoader
- **Chunking** → RecursiveCharacterTextSplitter (500/50)
- **Indexing** → FAISS.from_documents
- **Retrieval** → Similarity search with `search_kwargs={"k": 3}`
- **Grounding** → Answers come only from retrieved chunks
- **Source Attribution** → Source file cited in every answer

**Interview angle:** "RAG is the difference between hallucination and grounding. Without it, the LLM invents facts. With it, I control what the model can say."

---

#### 4. **Tool Use / Function Calling**
- **Agent Definition** → `clinic_policy_search` tool
- **Tool Binding** → `create_react_agent(tools=[retriever_tool])`
- **Tool Calling** → LLM decides when/how to call the tool
- **Tool Output** → Retrieved chunks fed back to agent

**Interview angle:** "Tool use makes the agent extensible. If I add a booking system, the agent learns to call it without retraining."

---

#### 5. **Agentic Workflows**
- **ReAct (Reason-Act-Observe)** → Agent thinks → calls tool → observes result → thinks again
- **Loops** → Agent can iterate (though typically 1 retrieval per question in my system)
- **Tool Calling** → Agent decides which tool to use

**Interview angle:** "ReAct is step-by-step reasoning visible in traces. It's more robust than end-to-end generation because I can debug each step."

---

#### 6. **State Management & Memory**
- **Conversation History** → Stored per `thread_id`
- **Checkpointing** → InMemorySaver persists state between turns
- **State Machines** → LangGraph enforces state flow

**Interview angle:** "Thread-based memory is how follow-ups like 'can I drink water during that time?' work — the assistant resolves 'that time' by looking back."

---

#### 7. **Observability & Tracing**
- **LangSmith Integration** → Traces graph, agent, tool calls, token usage
- **Step-Level Debugging** → See exact inputs/outputs at each node
- **Cost Tracking** → Token counts per call

**Interview angle:** "Observability > guessing. When a query fails, LangSmith shows the exact reasoning path."

---

#### 8. **Safety & Guardrails**
- **Keyword Classification** → Deterministic safety layer
- **Pre-LLM Filtering** → Block bad inputs before model
- **Fallback Handling** → Honest "I don't know" vs. hallucination

**Interview angle:** "Prompting can't guarantee safety. You need constraints at the code level."

---

#### 9. **Evaluation & Metrics**
- **Retrieval Metrics** → hit@k, MRR
- **Measurement Discipline** → Eval harness shows HyDE didn't help
- **Negative Results** → Honest about what didn't work

**Interview angle:** "I measure, don't assume. That's why I know HyDE didn't improve my corpus."

---

## Advanced GenAI Concepts

### ⚠️ You Could Add These (For Follow-ups)

#### 10. **Query Expansion**
Generate multiple versions of a question and retrieve for all of them, then deduplicate.
```python
# Before retrieval:
queries = [original_question, paraphrase_1, paraphrase_2]
all_results = [retriever.invoke(q) for q in queries]
unique_results = deduplicate(all_results)
```
**Why mention it:** "To improve recall on complex queries. I haven't needed it yet, but it's next on the roadmap."

---

#### 11. **Reranking (Cross-Encoders)**
Retrieve 10 chunks, use a cross-encoder model to score each, return top-3.
```python
retrieved = vector_store.similarity_search(query, k=10)
scores = reranker.score([(query, doc) for doc in retrieved])
top_3 = sorted(zip(scores, retrieved))[:3]
```
**Why mention it:** "Improves precision without much latency. BERT-based cross-encoders are cheap to run."

---

#### 12. **Hybrid Retrieval (BM25 + Dense)**
Combine keyword search (BM25) with dense search, fuse results with reciprocal rank fusion.
```python
bm25_results = bm25_retriever.invoke(query)
dense_results = vector_store.similarity_search(query)
fused = reciprocal_rank_fusion(bm25_results, dense_results)
```
**Why mention it:** "Keyword search catches things dense search misses (e.g., specific dates, names). BM25 + dense is a proven pattern."

---

#### 13. **Few-Shot Learning**
Include examples in the prompt to teach the model the expected behavior.
```python
system_prompt = """
...
Example 1:
  Q: "How do I book an appointment?"
  A: Based on appointment_policy.txt, you can call...

Example 2: ...
"""
```
**Why mention it:** "Shows the model the output format, reducing hallucination. I skipped it because the base prompt was clear."

---

#### 14. **Semantic Caching**
Cache LLM responses by semantic similarity of input.
```python
if query_embedding is close to previous_query_embedding:
    return cached_answer
else:
    answer = llm(query)
    cache[query_embedding] = answer
    return answer
```
**Why mention it:** "Saves cost + latency. LangSmith + LangChain support this now."

---

#### 15. **Fine-Tuning**
Train an embedding model or LLM on your domain data.
```python
# Fine-tune MiniLM on clinic-specific Q&A pairs
embeddings = HuggingFaceEmbeddings(model_name="my-finetuned-minilm")
```
**Why mention it:** "Overkill at 8 documents, but would help if I had 100k+ domain-specific Q&A pairs. Current approach saturates first."

---

#### 16. **RAG Evaluation (RAGAS)**
Measure answer quality with metrics like faithfulness, relevance, contextuality.
```python
from ragas.metrics import faithfulness, relevance
score = (faithfulness + relevance) / 2  # per answer
```
**Why mention it:** "Hit@k only measures retrieval. RAGAS measures answer quality. Missing from my eval but planned."

---

#### 17. **LLM-as-Judge**
Use another LLM to score your answers.
```python
judge_prompt = "Is this answer faithful to the document and relevant to the question?"
grade = judge_llm(judge_prompt, question=q, answer=a, context=doc)
```
**Why mention it:** "Faster than human annotation, scalable. LLM-as-judge has known biases, but good for relative scoring."

---

#### 18. **Semantic Chunking**
Chunk documents not by character count, but by semantic boundaries.
```python
from langchain.document_loaders import SemanticChunker
chunker = SemanticChunker(embeddings_fn=embed_fn)
chunks = chunker.split_documents(docs)  # chunks at semantic breaks
```
**Why mention it:** "Better than fixed-size chunking at preserving meaning. Good for dense documents."

---

#### 19. **Graph-Based Retrieval**
Build a graph of document chunks where related chunks link to each other.
```
appointment_policy.txt -> clinic_timings.txt (how long should I arrive early?)
medicine_refill.txt -> doctor_schedule.txt (when can I refill during hours?)
```
**Why mention it:** "For multi-hop reasoning ('how do I schedule a refill?'). Overkill at 8 documents but powerful at scale."

---

#### 20. **Active Learning**
Use real user queries where the bot failed to improve the system.
```python
# Log queries with low confidence or wrong retrieval
user_feedback = {"query": q, "retrieved": wrong_doc, "correct_doc": right_doc}
# Use these to fine-tune chunking, guardrails, or embeddings
```
**Why mention it:** "Data flywheel: real failures improve the system. Future state."

---

## How to Mention These in Interviews

### If they ask "What would you improve?"
> "Immediate: hybrid retrieval (BM25 + dense), cross-encoder reranking, larger eval set. Medium-term: semantic chunking, few-shot examples. Advanced: fine-tuning on domain data if volume justifies it."

### If they ask "What don't you know?"
> "Graph-based retrieval for multi-hop reasoning — haven't needed it at 8 documents, but it's interesting for larger, interconnected corpora. Also active learning — using real user failures to improve the system, but I'd need production scale first."

### If they ask "How would you scale this?"
> "The architecture scales: FAISS → Weaviate/Qdrant, InMemorySaver → Postgres, keyword classifier → learned model. The bottleneck is data: more documents means I need better chunking (semantic chunking), evaluation (RAGAS + LLM-as-judge), and retrieval (hybrid + reranking). That's 2-3 weeks of work per 10x scale."

---

## The Core Concepts Ranking (By Importance)

### Tier 1 (Must know cold)
1. RAG (retrieval + grounding)
2. Embeddings (dense vectors)
3. Prompt engineering (it's limited)
4. Tool use / function calling (extensibility)
5. Memory / state management (threading)

### Tier 2 (Should understand)
6. Agentic workflows (ReAct)
7. Observability (tracing)
8. Guardrails / safety (code-level constraints)
9. Evaluation (metrics, not just vibes)
10. Hybrid retrieval (keywords + dense)

### Tier 3 (Nice to know)
11. Reranking (improve precision)
12. Few-shot learning (teach by example)
13. Query expansion (improve recall)
14. Semantic caching (cost optimization)
15. RAGAS (answer-level metrics)

### Tier 4 (Research-level)
16. Fine-tuning (expensive, usually unnecessary)
17. Semantic chunking (for dense docs)
18. Graph-based retrieval (multi-hop)
19. Active learning (data flywheel)
20. LLM-as-judge (evaluation at scale)

---

## Your GenAI Course Coverage Checklist

- [x] LLMs and transformers
- [x] Prompt engineering
- [x] Embeddings
- [x] RAG
- [x] Tool use / agents
- [x] State management
- [x] Observability
- [x] Safety (guardrails)
- [x] Evaluation
- [ ] Fine-tuning (not yet)
- [ ] Multi-agent systems (not in this project)
- [ ] Vision models (not in this project)

**You cover ~80% of a typical GenAI course. That's strong.**

---

## Interview "I Know GenAI" Proof Points

**You can say these with confidence:**

1. "I understand embeddings are learned representations of meaning, which is why dense retrieval works."
2. "I know prompting alone can't guarantee safety — you need constraints at the code level."
3. "I've implemented ReAct (reasoning + tool calling), which is more interpretable than end-to-end generation."
4. "I measure with metrics (hit@k, MRR) instead of just claiming things work."
5. "I understand the retrieval + grounding principle that makes RAG useful."
6. "I can explain why my small corpus saturates (baseline vs. HyDE both 100%)."
7. "I know the next improvements: hybrid retrieval, reranking, larger eval set."
8. "I understand token counting and cost optimization matter at scale."

---

## If They Ask "What's Your Favorite Paper?"

Pick one and know it cold:

**Option A (Safe choice):**
> "Gao et al., 'Precise Zero-Shot Dense Retrieval without Relevance Labels' (HyDE). It solves the problem of questions and documents living in different semantic spaces. I implemented it and measured it."

**Option B (Shows you read around):**
> "Lewis et al., 'Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.' It's the foundation of RAG — the insight that retrieval-then-generation is better than end-to-end generation for grounding."

**Option C (Trendy but risky):**
> "Touvron et al., 'Llama 2: Open Foundation and Fine-Tuned Chat Models.' Shows how you can build a good model without massive closed-source resources. I use Llama 3.3 from Groq."

**Do not say:** "I haven't read papers" (sounds lazy). Always pick one and be able to discuss it for 2 minutes.

---

## Final Checklist: GenAI Knowledge

Before the interview, make sure you can explain:

- [ ] Why embeddings work (dense vectors capture meaning)
- [ ] Why RAG reduces hallucination (grounding to documents)
- [ ] Why ReAct is better than end-to-end (step-by-step reasoning)
- [ ] Why prompt engineering alone isn't enough for safety (needs code-level constraints)
- [ ] What HyDE does (LLM drafts hypothetical for search)
- [ ] Why my eval showed zero improvement (corpus too small)
- [ ] What metrics matter (hit@k, MRR, faithfulness, relevance)
- [ ] Why hybrid retrieval helps (keywords + dense)
- [ ] Why observability matters (debugging at scale)
- [ ] What I'd improve next (reranking, larger eval set, semantic chunking)

**If you can explain all 10, you're GenAI-literate enough to interview.**

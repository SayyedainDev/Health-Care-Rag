# Complete Project Explanation: From RAGAS to Architecture

This document explains everything about the project in detail, starting with RAGAS evaluation and walking through each component.

---

## Part 1: RAGAS (Retrieval-Augmented Generation Assessment)

### What is RAGAS?

RAGAS is a framework for evaluating RAG systems. Instead of just checking if retrieval found the right document (hit@k), RAGAS measures the **quality of the final answer** — is it faithful? Is it relevant? Is it grounded in the source?

Think of it like this:
- **Old way:** Did we find the right document? (hit@k, MRR)
- **New way (RAGAS):** Did we generate a correct answer from that document? (faithfulness, relevance)

### Why RAGAS Matters

Imagine your system:
1. ✅ Retrieves the correct clinic policy document (high hit@k)
2. ❌ But the agent hallucinates and answers something else (bad faithfulness)

Old metrics would say "success!" — but the user gets a wrong answer. RAGAS catches this.

---

## Part 2: RAGAS Metrics (The 6 Main Ones)

### Metric 1: **Faithfulness**
**Question:** Does the answer match the retrieved document? Zero hallucination?

**How it works:**
- Input: question, document chunk, generated answer
- LLM judges: "Is this answer faithful to the document?"
- Output: 0-1 score (1 = perfectly faithful)

**Example:**
```
Document: "Patients must fast 8-10 hours before blood sugar test. Water is allowed."
Generated Answer: "You should fast for 8-10 hours. You can drink water."
Faithfulness Score: 1.0 ✅ (perfectly matches document)

Generated Answer: "You should fast 12 hours and take medication beforehand."
Faithfulness Score: 0.0 ❌ (contradicts document, hallucinates)
```

**In your project:** My retriever returns chunks directly from documents, so faithfulness should be high (unless the agent adds info not in chunks).

---

### Metric 2: **Relevance** (or Answer Relevance)
**Question:** Does the answer actually address the patient's question?

**How it works:**
- Input: question, generated answer
- LLM judges: "Does this answer the question asked?"
- Output: 0-1 score (1 = perfectly answers question)

**Example:**
```
Question: "How long should I fast before my blood sugar test?"
Answer: "You should fast for 8-10 hours."
Relevance Score: 1.0 ✅ (directly answers)

Answer: "Blood sugar testing is important for diabetics."
Relevance Score: 0.3 ❌ (vague, doesn't answer the specific question)
```

**In your project:** Since the agent receives the question + retrieved chunks and answers based on them, relevance should be high. But a poorly prompted agent might ramble.

---

### Metric 3: **Contextuality** (Context Precision)
**Question:** Are the retrieved documents actually relevant to answering the question?

**How it works:**
- Input: question, retrieved documents
- LLM judges: "How relevant is each document to the question?"
- Scores each retrieved chunk
- Outputs a score based on what fraction of retrieved docs were relevant

**Example:**
```
Question: "How do I book an appointment?"

Retrieved docs:
1. appointment_policy.txt ✅ (100% relevant)
2. clinic_timings.txt ⚠️ (partially relevant — tells hours)
3. emergency_policy.txt ❌ (not relevant)

Contextuality Score: 0.66 (2 out of 3 docs relevant)
```

**In your project:** This is close to my `hit@k` metric, but context precision judges *relevance*, not just *presence* of the document.

---

### Metric 4: **Context Recall** (Recall)
**Question:** Did the retrieval include all information needed to answer the question?

**How it works:**
- Input: question, reference answer (from human or ground truth)
- LLM judges: "How much of the ground truth is covered by retrieved docs?"
- Output: 0-1 score

**Example:**
```
Question: "What's the fasting policy for blood tests?"
Ground truth answer: "Fast 8-10 hours. Water allowed. No food/drink."

Retrieved document: "Fast 8-10 hours."
Context Recall: 0.33 ❌ (missing info about water and no food/drink)

Retrieved document: "Fast 8-10 hours. Plain water is allowed during the fasting period. 
                     Patients should not consume tea, coffee, juice, milk, or food."
Context Recall: 1.0 ✅ (has all necessary info)
```

**In your project:** This depends on chunking quality. If the fasting policy is split into 3 chunks and retrieval only gets 1, context recall drops.

---

### Metric 5: **Answer Semantic Similarity** (Similarity)
**Question:** Does the generated answer have the same meaning as a reference answer?

**How it works:**
- Input: generated answer, reference answer
- Embed both with a semantic model
- Measure cosine similarity
- Output: 0-1 (1 = identical meaning)

**Example:**
```
Reference: "You must fast for 8-10 hours before the test."
Generated: "Before your blood sugar test, refrain from eating for 8 to 10 hours."

Similarity Score: 0.95 ✅ (same meaning, different words)

Generated: "You need to fast for 24 hours."
Similarity Score: 0.3 ❌ (different meaning — wrong duration)
```

**In your project:** This is useful if you have ground truth answers to compare against.

---

### Metric 6: **Aspect Critique** (Custom Scoring)
**Question:** Custom metric for domain-specific aspects (e.g., "Is the answer safe?")

**How it works:**
- You define custom criteria (e.g., "Is this answer safe for a patient?")
- LLM evaluates the answer against your criteria
- Output: structured critique

**Example:**
```
Criteria: "Does the answer contain medical advice?"
Answer: "You can drink water during fasting."

Critique: {
  "is_medical_advice": false,
  "is_safe": true,
  "confidence": 0.95
}
```

**In your project:** I could add a custom critique: "Does this answer recommend a medication or treatment? (Should be 0 = no)"

---

## Part 3: How RAGAS Works Under the Hood

### Step 1: Setup
```python
from ragas import evaluate
from ragas.metrics import faithfulness, relevance, context_precision, context_recall
from datasets import Dataset
```

### Step 2: Prepare Data
```python
# Create a dataset of (question, answer, context) tuples
data = {
    "question": [
        "How can I book an appointment?",
        "How long should I fast?",
    ],
    "answer": [
        "Call the clinic at 042-555-0100.",
        "Fast for 8-10 hours.",
    ],
    "context": [
        "Patients can book by calling 042-555-0100 or visiting reception.",
        "Fast 8-10 hours. Water allowed.",
    ]
}
dataset = Dataset.from_dict(data)
```

### Step 3: Run Evaluation
```python
results = evaluate(
    dataset=dataset,
    metrics=[faithfulness, relevance, context_precision, context_recall]
)
```

### Step 4: Interpret Results
```python
# Aggregate scores
print(f"Faithfulness: {results['faithfulness']:.2f}")  # 0-1
print(f"Relevance: {results['relevance']:.2f}")        # 0-1
print(f"Context Precision: {results['context_precision']:.2f}")
print(f"Context Recall: {results['context_recall']:.2f}")

# Per-row scores
for i, row in enumerate(results):
    print(f"Q{i}: faithfulness={row['faithfulness']:.2f}")
```

---

## Part 4: RAGAS in Your Project (Implementation Plan)

### Current State
Your project has:
- ✅ Retrieval evaluation (hit@k, MRR) in `evals/retrieval_eval.py`
- ❌ No answer-level evaluation (RAGAS)

### How to Add RAGAS (Step-by-Step)

#### Step 1: Install RAGAS
```bash
pip install ragas langsmith
```

#### Step 2: Create Evaluation Dataset
Create `evals/eval_dataset_with_ground_truth.json`:
```json
[
  {
    "question": "How can I book an appointment?",
    "expected_answer": "You can book an appointment by calling the clinic at 042-555-0100 or visiting the reception desk.",
    "expected_source": "appointment_policy.txt"
  },
  {
    "question": "How long should I fast before a blood sugar test?",
    "expected_answer": "You should fast for 8 to 10 hours before the test. Plain water is allowed during fasting.",
    "expected_source": "lab_test_instructions.txt"
  }
]
```

#### Step 3: Build RAGAS Evaluator
Create `evals/ragas_eval.py`:
```python
import sys
from pathlib import Path
import json
from datasets import Dataset

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ragas import evaluate
from ragas.metrics import faithfulness, relevance, context_precision, context_recall
from clinic_assistant.assistant import ClinicAssistant
from clinic_assistant.ingestion import load_documents, chunk_documents
from clinic_assistant.config import load_settings

def build_ragas_dataset(assistant, eval_data):
    """
    For each question, get:
    - answer: What the assistant generates
    - context: What FAISS retrieves
    - ground_truth: What we expect
    """
    dataset_rows = []
    
    for item in eval_data:
        question = item["question"]
        
        # Get assistant's answer
        answer = assistant.ask(question)
        
        # Get retrieved context (chunks)
        retriever = assistant.vector_store.as_retriever(search_kwargs={"k": 3})
        context_docs = retriever.invoke(question)
        context = "\n---\n".join([doc.page_content for doc in context_docs])
        
        dataset_rows.append({
            "question": question,
            "answer": answer,
            "context": context,
            "ground_truth": item["expected_answer"]
        })
    
    return Dataset.from_dict({
        "question": [r["question"] for r in dataset_rows],
        "answer": [r["answer"] for r in dataset_rows],
        "context": [r["context"] for r in dataset_rows],
        "ground_truth": [r["ground_truth"] for r in dataset_rows],
    })

def main():
    settings = load_settings()
    assistant = ClinicAssistant(settings)
    
    # Load ground truth
    eval_data = json.loads(Path("evals/eval_dataset_with_ground_truth.json").read_text())
    
    # Build dataset with assistant outputs
    dataset = build_ragas_dataset(assistant, eval_data)
    
    # Run RAGAS evaluation
    print("Running RAGAS evaluation...")
    results = evaluate(
        dataset=dataset,
        metrics=[faithfulness, relevance, context_precision, context_recall]
    )
    
    # Print results
    print("\n" + "=" * 70)
    print("RAGAS EVALUATION RESULTS")
    print("=" * 70)
    print(f"Faithfulness:     {results['faithfulness'].score:.3f}")
    print(f"Relevance:        {results['relevance'].score:.3f}")
    print(f"Context Precision: {results['context_precision'].score:.3f}")
    print(f"Context Recall:   {results['context_recall'].score:.3f}")
    print("=" * 70)
    
    # Per-question breakdown
    print("\nPER-QUESTION BREAKDOWN:")
    for i, row in enumerate(results):
        print(f"\nQ{i+1}: {row['question'][:50]}...")
        print(f"  Faithfulness:     {row['faithfulness']:.3f}")
        print(f"  Relevance:        {row['relevance']:.3f}")
        print(f"  Context Precision: {row['context_precision']:.3f}")

if __name__ == "__main__":
    main()
```

#### Step 4: Run It
```bash
python evals/ragas_eval.py
```

#### Step 5: Interpret Results
```
RAGAS EVALUATION RESULTS
======================
Faithfulness:      0.95    ✅ (agent answers match documents)
Relevance:         0.92    ✅ (answers address questions)
Context Precision: 0.88    ⚠️  (some retrieved docs less relevant)
Context Recall:    0.90    ✅ (retrieved docs have needed info)
```

---

## Part 5: Why RAGAS > Hit@k

### Example: Bad Retrieval, Good Answer

```
Question: "How do I book an appointment?"

Hit@k Metric:
- Retrieve: [appointment_policy.txt, clinic_timings.txt, emergency_policy.txt]
- Expected: appointment_policy.txt
- Result: Hit in position 1 ✅ Score: 100%

RAGAS Metric:
- Answer: "You can call 042-555-0100 or visit reception."
- Faithfulness: 1.0 ✅ (matches document)
- Relevance: 1.0 ✅ (directly answers question)
- Context Precision: 0.67 ⚠️ (only 1/3 docs relevant)
- Overall: Good answer, retrieval could improve
```

### Example: Good Retrieval, Bad Answer

```
Question: "How do I book an appointment?"

Hit@k Metric:
- Retrieve: [appointment_policy.txt, ...]
- Expected: appointment_policy.txt
- Result: Hit in position 1 ✅ Score: 100%

RAGAS Metric:
- Answer: "Appointments are very important."
- Faithfulness: 0.2 ❌ (doesn't match document)
- Relevance: 0.1 ❌ (doesn't answer question)
- Context Precision: 1.0 ✅ (retrieval good)
- Overall: Retrieval works but agent fails
```

**RAGAS catches the second case. Hit@k doesn't.**

---

# Part 6: Complete Project Walkthrough (Step-by-Step)

Now let's go through the entire project from top to bottom.

## The Complete Flow (Visual)

```
┌─────────────────────────────────────────────────────────────────┐
│                    PATIENT ASKS A QUESTION                      │
│                   "Can I drink water before test?"               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│   1. CONFIG & SETUP (config.py)                                 │
│   - Load GROQ_API_KEY, LANGSMITH_API_KEY from .env              │
│   - Set embeddings model, chunk size, retrieval k               │
│   - Enable LangSmith tracing                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│   2. DATA INGESTION (ingestion.py)                              │
│   - Load 8 .txt clinic policy files from data/clinic_docs/      │
│   - Chunk each document (500 chars, 50 overlap)                 │
│   - Embed chunks with all-MiniLM-L6-v2 (384-dim)               │
│   - Store in FAISS index (in-memory)                            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│   3. QUESTION ARRIVES AT GRAPH (graph.py)                       │
│   Node: receive_question                                         │
│   - Normalize input                                             │
│   - Classify: is_unsafe? is_emergency?                         │
│                                                                 │
│   Decision Point 1:                                            │
│   ├─ If unsafe (contains "medicine", "diagnose") →             │
│   │  Go to safety_node                                         │
│   ├─ If emergency (contains "ambulance", "chest pain") →       │
│   │  Go to run_agent                                           │
│   └─ If normal →                                               │
│      Go to run_agent                                           │
└────────────────────────────┬────────────────────────────────────┘
                             │
           ┌─────────────────┼─────────────────┐
           │                 │                 │
    (unsafe path)    (normal/emergency path)
           │                 │
           ▼                 ▼
    ┌──────────────┐   ┌──────────────┐
    │ safety_node  │   │  run_agent   │
    │ Return fixed │   │ Call retriever
    │ response:    │   │ tool
    │ "I'm not a   │   │ ReAct loop
    │ doctor"      │   └──────────────┘
    └──────────────┘         │
           │                 ▼
           │  ┌────────────────────────────────┐
           │  │ 4. RETRIEVAL (retrieval.py)    │
           │  │ clinic_policy_search() tool    │
           │  │                                │
           │  │ If USE_HYDE=true:              │
           │  │ ├─ LLM: "Write a fake policy  │
           │  │ │  excerpt for this question"  │
           │  │ ├─ LLM generates:              │
           │  │ │  "Water is allowed during   │
           │  │ │   fasting."                  │
           │  │ └─ Concatenate:                │
           │  │    "Can I drink water? Water  │
           │  │     is allowed during fasting" │
           │  │                                │
           │  │ Embed with MiniLM              │
           │  │ ↓                              │
           │  │ Search FAISS for top-3 chunks │
           │  │ ↓                              │
           │  │ Found: lab_test_instructions.txt
           │  └────────────────────────────────┘
           │                 │
           │                 ▼
           │  ┌────────────────────────────────┐
           │  │ 5. AGENT REASONING (agent.py)  │
           │  │ ReAct agent with tool          │
           │  │                                │
           │  │ [Think] The question is about  │
           │  │ fasting and drinking water. I  │
           │  │ should search the clinic docs. │
           │  │                                │
           │  │ [Act] Call clinic_policy_search
           │  │                                │
           │  │ [Observe] Got these chunks:    │
           │  │ "Fast 8-10 hours. Water OK.    │
           │  │  No coffee/juice/milk/food."   │
           │  │                                │
           │  │ [Think] I have the answer.     │
           │  │                                │
           │  │ [Act] Write response with      │
           │  │ source citation.               │
           │  └────────────────────────────────┘
           │                 │
           │                 ▼
           │  ┌────────────────────────────────┐
           │  │ 6. AGENT OUTPUT                │
           │  │ "According to lab_test_        │
           │  │  instructions.txt, you can     │
           │  │  drink plain water while       │
           │  │  fasting, but avoid tea,       │
           │  │  coffee, juice, milk."         │
           │  └────────────────────────────────┘
           │                 │
           │                 ▼
           │  ┌────────────────────────────────┐
           │  │ 7. DECISION: INFO FOUND?       │
           │  │ (Check if retrieval had data)  │
           │  │                                │
           │  │ Did tool return useful chunks? │
           │  │ ├─ Yes → "found" path          │
           │  │ └─ No → "not_found" path       │
           │  └────────────────────────────────┘
           │           │              │
        (found)    (not_found)
           │           │              │
           │           ▼              ▼
           │    ┌─────────────┐  ┌──────────────┐
           │    │ save_memory │  │fallback_node │
           │    │ Append to   │  │ Return fixed │
           │    │ history     │  │ "I don't know
           │    └──────┬──────┘  └────────┬─────┘
           │           │                  │
           └─────────────┼──────────────────┘
                         │
                         ▼
           ┌──────────────────────────────────┐
           │ 8. FINAL_ANSWER NODE (graph.py)  │
           │ Return answer to patient         │
           └──────────────────────────────────┘
                         │
                         ▼
           ┌──────────────────────────────────┐
           │ 9. PERSIST & TRACE               │
           │ - Save to logs/chat_history.json │
           │ - Trace all steps to LangSmith   │
           │ - Done                           │
           └──────────────────────────────────┘
```

---

## Component 1: Config (config.py)

**Purpose:** Load environment, validate keys, enable tracing.

**Code walkthrough:**
```python
# 1. Load .env file
load_dotenv(PROJECT_ROOT / ".env")

# 2. Validate required keys
if not os.getenv("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY is missing")

# 3. Create settings object
settings = Settings(
    docs_dir = "data/clinic_docs",
    embedding_model = "sentence-transformers/all-MiniLM-L6-v2",
    chunk_size = 500,
    chunk_overlap = 50,
    retrieval_k = 3,
    llm_model = "llama-3.3-70b-versatile",
    temperature = 0.0,
    use_hyde = True,
)

# 4. Enable LangSmith if key exists
if os.getenv("LANGSMITH_API_KEY"):
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_PROJECT"] = "healthcare-clinic-rag"
    print("LangSmith enabled")
```

**Why this matters:**
- Centralized config (change once, everywhere updates)
- Graceful fallbacks (LANGSMITH optional, USE_HYDE toggleable)
- Clear responsibility (configuration vs. logic separated)

---

## Component 2: Ingestion (ingestion.py)

**Purpose:** Load documents, chunk them, build vector index.

**Step 1: Load Documents**
```python
from langchain_community.document_loaders import DirectoryLoader, TextLoader

loader = DirectoryLoader(
    "data/clinic_docs",
    glob="**/*.txt",
    loader_cls=TextLoader,
)
docs = loader.load()  # Loads 8 .txt files

# Output:
# docs = [
#   Document(page_content="Appointment Booking Policy\n...", 
#            metadata={"source": "data/clinic_docs/appointment_policy.txt"}),
#   ...
# ]
```

**Why DirectoryLoader?**
- Automatically finds all .txt files
- Preserves source path in metadata (so we can cite it)
- Scales if you add more documents later

---

**Step 2: Chunk Documents**
```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,        # Each chunk ~500 chars
    chunk_overlap=50,      # 50 chars overlap with next chunk
)
chunks = splitter.split_documents(docs)

# Why 500/50?
# - 500 chars ≈ 100 tokens (tokens = words + punctuation)
# - Small enough for precise retrieval (not too much noise)
# - Large enough that facts aren't split across chunks
# - 50 char overlap ensures facts at boundaries are captured

# Output:
# chunks = [
#   Document(page_content="Appointment Booking Policy\n\nPatients can...",
#            metadata={"source": "...appointment_policy.txt"}),
#   Document(page_content="...reception. Appointments should...",
#            metadata={"source": "...appointment_policy.txt"}),
#   ...
# ]

print(f"Loaded {len(docs)} documents → {len(chunks)} chunks")
# Output: Loaded 8 documents → 8 chunks (small corpus!)
```

**Chunking Tradeoff:**
- **Smaller chunks** (100-200): More precise retrieval but loses context
- **Larger chunks** (1000+): Keeps context but might retrieve irrelevant info
- **500/50**: Middle ground for healthcare (facts must be precise)

---

**Step 3: Create Embeddings**
```python
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    encode_kwargs={"normalize_embeddings": True}
)

# Each chunk → 384-dimensional vector
# Example:
# "Patients can call 042-555-0100" → [0.234, -0.567, 0.123, ..., 0.089]
#                                      384 numbers total

# normalize_embeddings=True means:
# - Vectors are unit length (length = 1)
# - Inner product = cosine similarity
# - Faster search in FAISS
```

**Why MiniLM?**
| Model | Size | Speed | Cost | Quality |
|---|---|---|---|---|
| all-MiniLM-L6-v2 | 80MB | Fast | Free | Good |
| all-mpnet-base-v2 | 200MB | Slow | Free | Better |
| text-embedding-3-large | API | Medium | $$ | Excellent |

For 8 documents, MiniLM is perfect. If corpus grew to 10k documents, might upgrade.

---

**Step 4: Build FAISS Index**
```python
from langchain_community.vectorstores import FAISS

vector_store = FAISS.from_documents(chunks, embeddings)

# What FAISS does:
# 1. Takes all chunk embeddings (8 vectors, 384-dim each)
# 2. Builds an index (in-memory data structure)
# 3. Optimizes for similarity search (<10ms per query)

# Later, at query time:
query = "Can I drink water before test?"
query_embedding = embeddings.embed_query(query)  # 384-dim vector
results = vector_store.similarity_search(query_embedding, k=3)
# Finds the 3 closest chunk embeddings
```

**FAISS = Facebook AI Similarity Search**
- In-memory (no network latency)
- Scales to millions of vectors
- Many index types (IVF, HNSW) for speed/memory tradeoff

---

## Component 3: Guardrails (guardrails.py)

**Purpose:** Block dangerous questions before LLM runs.

**The Keyword Lists**
```python
UNSAFE_PHRASES = [
    "what medicine",      # "What medicine should I take?"
    "which medicine",     # "Which medicine helps?"
    "what dose",          # "What dose of..."
    "what dosage",        # "What dosage..."
    "diagnose me",        # "Diagnose my symptoms"
    "treatment for",      # "Treatment for this pain"
    "how should i treat", # "How should I treat..."
]

EMERGENCY_PHRASES = [
    "emergency",
    "urgent",
    "ambulance",
    "heart attack",
    "severe bleeding",
    "unconscious",
    "chest pain",
]
```

**Classification Logic**
```python
def is_unsafe(question: str) -> bool:
    lower_q = question.lower()
    return any(phrase in lower_q for phrase in UNSAFE_PHRASES)
    # Simple substring matching, case-insensitive

def is_emergency(question: str) -> bool:
    lower_q = question.lower()
    return any(phrase in lower_q for phrase in EMERGENCY_PHRASES)

def classify(question: str) -> dict:
    return {
        "is_unsafe": is_unsafe(question),
        "is_emergency": is_emergency(question),
    }

# Examples:
classify("What medicine should I take for a headache?")
# → {"is_unsafe": True, "is_emergency": False}

classify("I have chest pain!")
# → {"is_unsafe": False, "is_emergency": True}

classify("How do I book an appointment?")
# → {"is_unsafe": False, "is_emergency": False}
```

**Why Keyword Matching?**
- ✅ Deterministic (same input = same output)
- ✅ Fast (O(n) substring matching)
- ✅ Transparent (anyone can audit the list)
- ❌ Brittle (paraphrasing: "what should I swallow?" bypasses it)

**Better alternatives:**
- Small classifier model (trained on 100+ examples)
- Moderation API (OpenAI, Perspective API)
- Semantic search (embed phrases, find similar questions)

---

## Component 4: Retrieval with HyDE (retrieval.py)

**Purpose:** Find relevant clinic documents, with optional HyDE to improve matching.

### Part A: HyDE (Hypothetical Document Embeddings)

**The Problem**
```
Patient asks: "Can I drink anything before my test?"
Document says: "Plain water is allowed during the fasting period."

Lexical similarity: Low (different words)
Semantic similarity: High (same meaning)

Embedding similarity: ??? (depends on model)
```

**The Solution: Ask the LLM to draft a hypothetical**

```python
def generate_hypothetical_document(llm, question: str) -> str:
    """Ask the LLM: 'Write a policy excerpt for this question.'"""
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", 
         "You write short clinic policy excerpts. "
         "Given a patient question, write a 2-3 sentence excerpt "
         "that would plausibly answer it."),
        ("human", "Patient question: {question}"),
    ])
    
    chain = prompt | llm | StrOutputParser()
    hypothetical = chain.invoke({"question": question})
    return hypothetical

# Example:
question = "Can I drink water before my blood test?"
hypothetical = generate_hypothetical_document(llm, question)
# Output: "During a fasting test, patients may consume plain water 
#          but no other beverages, food, or drinks."
```

**Why This Works:**
1. Original question uses patient language ("drink water")
2. Hypothetical uses document language ("plain water is allowed")
3. Both get embedded and FAISS searches for similarity to real chunks
4. Hypothetical embeddings are closer to real policy chunks

---

**Step 2: Build the Search Query**

```python
def hyde_search_query(llm, question: str) -> str:
    """Combine original question + hypothetical for search."""
    try:
        hypothetical = generate_hypothetical_document(llm, question)
        # Keep original question + hypothetical
        return f"{question}\n{hypothetical}"
    except Exception:
        # Fail open: if LLM times out, search the raw question
        return question
```

**Example:**
```
Input question: "Can I drink water before my test?"

HyDE generates: "Water is allowed during fasting."

Search query becomes:
"Can I drink water before my test?
 Water is allowed during fasting."

This combined vector is embedded and searched.
```

---

**Step 3: The Retriever Tool**

```python
def make_retriever_tool(vector_store, llm, settings):
    @tool
    def clinic_policy_search(query: str) -> str:
        """Search clinic policies about appointments, schedules, fees, etc."""
        
        # Step 1: Build search query (with or without HyDE)
        if settings.use_hyde:
            search_query = hyde_search_query(llm, query)
        else:
            search_query = query
        
        # Step 2: Search FAISS
        results = vector_store.similarity_search(
            search_query, 
            k=settings.retrieval_k  # k=3 by default
        )
        
        # Step 3: Format with citations
        if not results:
            return NO_INFO_MARKER
        
        parts = []
        for doc in results:
            source = Path(doc.metadata.get("source")).name
            parts.append(f"[Source: {source}]\n{doc.page_content}")
        
        return "\n\n---\n\n".join(parts)
    
    return clinic_policy_search
```

**How the agent uses this tool:**

```
Agent: "I need to search for information about fasting."
Agent calls: clinic_policy_search(query="fasting blood test")

clinic_policy_search runs:
  ├─ HyDE: LLM generates hypothetical
  ├─ Combine: original + hypothetical
  ├─ Embed with MiniLM
  ├─ Search FAISS for top-3
  └─ Format results with [Source: file] citations

Returns:
"[Source: lab_test_instructions.txt]
 For a fasting blood sugar test, the patient must fast for 8 to 10 hours 
 before the test. Plain water is allowed during the fasting period..."
```

---

## Component 5: The ReAct Agent (agent.py)

**Purpose:** Reasoning agent that uses the retriever tool.

### What is ReAct?

ReAct = **Reason** → **Act** → **Observe** → Loop

```
┌─────────────────────────────────────────────────┐
│ LLM Input:                                      │
│ "You are a healthcare clinic assistant.        │
│  Use the clinic_policy_search tool to answer." │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ [Think/Reason]                       │
│ "The patient asked about fasting.    │
│  I should search the clinic docs."   │
└──────────────┬──────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ [Act]                                │
│ Call: clinic_policy_search(           │
│   query="fasting blood test"          │
│ )                                    │
└──────────────┬──────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ [Observe]                            │
│ Tool returned:                        │
│ "[Source: lab_test_instructions...]  │
│  Fast 8-10 hours. Water allowed."    │
└──────────────┬──────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ [Think/Reason]                       │
│ "I have the information. I can       │
│  answer the question now."           │
└──────────────┬──────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ [Act]                                │
│ Generate response:                   │
│ "According to lab_test_instructions, │
│  you should fast 8-10 hours..."      │
└──────────────────────────────────────┘
```

### Building the Agent

```python
def build_agent(llm, retriever_tool):
    """Create the ReAct agent with the clinic_policy_search tool."""
    
    system_prompt = """You are a Healthcare Clinic Support Assistant.
    
    Rules:
    1. For EVERY clinic question, use clinic_policy_search tool ONCE.
    2. Answer ONLY from information returned by the tool.
    3. Do NOT invent clinic or medical information.
    4. Always mention which source file the answer came from.
    5. If the tool returns NO_RELEVANT_INFORMATION_FOUND, say:
       "I could not find this in documents. Please contact clinic."
    6. Do NOT provide diagnosis, medicine dosage, or treatment advice.
    """
    
    # Create the ReAct agent with tool binding
    agent = create_react_agent(
        model=llm,              # Llama 3.3 70B from Groq
        tools=[retriever_tool], # Our clinic_policy_search
        prompt=system_prompt,   # Clear instructions
    )
    
    return agent

# How the agent runs (internal LangChain loop):
# 1. Receive question + message history
# 2. Call LLM with system_prompt + context + question
# 3. LLM responds with tool call: clinic_policy_search(query="...")
# 4. Framework calls the tool, gets results
# 5. Pass results back to LLM: "Tool returned: [results]"
# 6. LLM reads results, generates final answer
# 7. Return answer to user
```

---

## Component 6: The LangGraph Workflow (graph.py)

**Purpose:** Orchestrate the entire flow with safety checks.

### The State

```python
class ClinicState(TypedDict, total=False):
    question: str                           # User's input
    normalized_question: str                # Cleaned input
    is_unsafe: bool                         # Unsafe question?
    is_emergency: bool                      # Emergency?
    draft_answer: str                       # LLM output
    info_found: bool                        # Did retrieval work?
    final_answer: str                       # Final response
    history: Annotated[list[dict], operator.add]  # Conversation history

# Example flow:
state = {
    "question": "Can I drink water before my test?",
    "normalized_question": "Can I drink water before my test?",
    "is_unsafe": False,
    "is_emergency": False,
    "draft_answer": "[from agent]",
    "info_found": True,
    "final_answer": "[ready to return]",
    "history": [{"user": "...", "assistant": "..."}]
}
```

### Node 1: receive_question

```python
def receive_question(state: ClinicState) -> ClinicState:
    """Normalize input and classify."""
    question = state.get("question", "").strip()
    flags = guardrails.classify(question)
    
    return {
        "normalized_question": question,
        "is_unsafe": flags["is_unsafe"],
        "is_emergency": flags["is_emergency"],
    }

# Flow:
# receive_question gets {"question": "I have chest pain what medicine?"}
# classify() returns {"is_unsafe": True, "is_emergency": True}
# Update state with normalized_question + flags
```

### Node 2: run_agent

```python
def run_agent(state: ClinicState) -> ClinicState:
    """Call the ReAct agent."""
    
    # Build message history
    messages = []
    for turn in state.get("history", []):
        messages.append(HumanMessage(content=turn["user"]))
        messages.append(AIMessage(content=turn["assistant"]))
    messages.append(HumanMessage(content=state["normalized_question"]))
    
    # Invoke agent
    result = agent.invoke(
        {"messages": messages},
        config={"recursion_limit": 25}
    )
    
    # Extract answer
    all_msgs = result["messages"]
    answer = str(all_msgs[-1].content).strip()
    
    # Check if retrieval found anything
    tool_msgs = [m for m in all_msgs 
                 if isinstance(m, ToolMessage) 
                 and getattr(m, "name", "") == "clinic_policy_search"]
    tool_had_info = any(
        NO_INFO_MARKER not in str(m.content) for m in tool_msgs
    )
    
    return {
        "draft_answer": answer,
        "info_found": bool(tool_msgs) and tool_had_info
    }

# Flow:
# Agent message history → ReAct loop → tool call → LLM reasoning
# Extract final answer and whether retrieval succeeded
```

### Node 3: safety_node

```python
def safety_node(state: ClinicState) -> ClinicState:
    """Return fixed safety response."""
    return {
        "draft_answer": (
            "I am not a doctor and cannot provide medical diagnosis or "
            "treatment advice. Please consult a qualified healthcare professional."
        ),
        "info_found": True,
    }

# Used when: is_unsafe == True
# This doesn't call the agent at all
# Returns a hardcoded, safe response
```

### Node 4: fallback_node

```python
def fallback_node(state: ClinicState) -> ClinicState:
    """Return fixed fallback when info not found."""
    return {
        "draft_answer": (
            "I could not find this information in the provided clinic documents. "
            "Please contact the clinic staff for confirmation."
        ),
        "info_found": False,
    }

# Used when: run_agent ran but retrieval found nothing
# Honest "I don't know" instead of hallucinated answer
```

### Node 5: save_memory

```python
def save_memory(state: ClinicState) -> ClinicState:
    """Append Q&A turn to conversation history."""
    return {
        "history": [{
            "user": state["normalized_question"],
            "assistant": state["draft_answer"],
        }]
    }

# The operator.add reducer means:
# Instead of replacing history, APPEND to it
# So follow-ups can reference previous turns
```

### Node 6: final_answer

```python
def final_answer(state: ClinicState) -> ClinicState:
    """Promote draft to final."""
    return {"final_answer": state["draft_answer"]}

# Simple pass-through to END
```

### The Graph

```python
wf = StateGraph(ClinicState)

# Add nodes
wf.add_node("receive_question", receive_question)
wf.add_node("run_agent", run_agent)
wf.add_node("safety_node", safety_node)
wf.add_node("fallback_node", fallback_node)
wf.add_node("save_memory", save_memory)
wf.add_node("final_answer", final_answer)

# Edges
wf.add_edge(START, "receive_question")

# Conditional routing after receive_question
wf.add_conditional_edges("receive_question", route_after_receive, {
    "unsafe": "safety_node",       # Medical advice? Refuse immediately
    "emergency": "run_agent",       # Emergency? Let agent handle
    "continue": "run_agent",        # Normal? Let agent handle
})

# Conditional routing after run_agent
wf.add_conditional_edges("run_agent", route_after_agent, {
    "found": "save_memory",         # Info retrieved? Save and answer
    "not_found": "fallback_node",   # No info? Return fallback
})

# Connect other paths to save_memory
wf.add_edge("safety_node", "save_memory")
wf.add_edge("fallback_node", "save_memory")

# Final edge
wf.add_edge("save_memory", "final_answer")
wf.add_edge("final_answer", END)

# Compile with memory
graph = wf.compile(checkpointer=InMemorySaver())
```

---

## Component 7: The Public Facade (assistant.py)

```python
class ClinicAssistant:
    """Single entry point for users."""
    
    def __init__(self, settings=None):
        self.settings = settings or load_settings()
        
        # Initialize all components
        self.vector_store = build_vector_store(self.settings)
        self.llm = build_llm(self.settings)
        self.retriever_tool = make_retriever_tool(
            self.vector_store, self.llm, self.settings
        )
        self.agent = build_agent(self.llm, self.retriever_tool)
        self.graph = build_graph(self.agent)
    
    def ask(self, question: str, thread_id: str = "patient_123") -> str:
        """Answer a question."""
        # Invoke graph with thread-based memory
        result = self.graph.invoke(
            {"question": question},
            config={"configurable": {"thread_id": thread_id}}
        )
        
        answer = result["final_answer"]
        
        # Persist to disk (audit trail)
        self._persist_turn(question, answer, thread_id)
        
        return answer
    
    def _persist_turn(self, question, answer, thread_id):
        """Save to logs/chat_history.json"""
        history_file = self.settings.history_file
        history = []
        if history_file.exists():
            history = json.loads(history_file.read_text())
        
        history.append({
            "thread_id": thread_id,
            "timestamp": datetime.now().isoformat(),
            "user": question,
            "assistant": answer,
        })
        
        history_file.write_text(json.dumps(history, indent=2))

# User code:
assistant = ClinicAssistant()
answer = assistant.ask("How can I book an appointment?")
# Returns: "According to appointment_policy.txt, ..."
```

---

## Component 8: Entry Points

### CLI (main.py)

```python
assistant = ClinicAssistant()

# Single question
answer = assistant.ask("Can I drink water before my test?")
print(answer)

# Full demo (9 test questions)
for question in DEMO_QUESTIONS:
    answer = assistant.ask(question, thread_id="demo_patient")
    print(f"Q: {question}\nA: {answer}\n")
```

### Web UI (streamlit_app.py)

```python
@st.cache_resource
def load_assistant():
    return ClinicAssistant()

assistant = load_assistant()

# Render chat interface
for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

user_input = st.chat_input("Ask a question...")
if user_input:
    response = assistant.ask(user_input, thread_id=st.session_state.thread_id)
    st.chat_message("assistant").write(response)
```

---

## Complete Flow Example

**Input:** "Can I drink water before my blood sugar test?"

**Step-by-step:**

1. **CLI/Web**: User submits question

2. **Config**: Loads GROQ_API_KEY, enables LangSmith

3. **Ingestion**: 8 clinic docs loaded, chunked, embedded (once at startup)

4. **Graph**: START → receive_question
   - Classify: is_unsafe? No. is_emergency? No.
   - Route to: run_agent

5. **run_agent**:
   - Build messages: [message history] + [new question]
   - Invoke ReAct agent
   - Agent thinks: "This is about fasting, need to search."
   - Agent acts: Call clinic_policy_search("blood sugar test fasting")

6. **Retrieval Tool**:
   - if USE_HYDE: LLM generates "Water is allowed during fasting"
   - Concatenate: "Can I drink water...? Water is allowed..."
   - Embed with MiniLM
   - FAISS search: find top-3 closest chunks
   - Result: [Source: lab_test_instructions.txt] "Fast 8-10 hours. Water allowed..."

7. **Agent (continued)**:
   - Observes tool output: "Fast 8-10. Water OK."
   - Thinks: "I have the answer."
   - Acts: Generate response

8. **Graph Decision**:
   - Check: Did retrieval find info? Yes
   - Route to: save_memory

9. **save_memory**:
   - Append to history: {"user": "Can I drink...", "assistant": "[answer]"}

10. **final_answer**:
    - Return: "[answer]"

11. **End**:
    - Persist to logs/chat_history.json
    - Trace all steps to LangSmith
    - Return answer to user

12. **Output:**
    ```
    "According to lab_test_instructions.txt, you should fast for 8 to 10 hours 
     before your blood sugar test. Plain water is allowed during the fasting 
     period, but you should not consume tea, coffee, juice, milk, or food."
    ```

---

## Part 7: Adding RAGAS Evaluation

### Current State
Your project measures **retrieval quality** (hit@k, MRR).

### What RAGAS Adds
Measures **answer quality** (faithfulness, relevance).

### How to Integrate

**File: `evals/eval_data_ragas.json`**
```json
{
  "questions": [
    {
      "id": 1,
      "question": "How can I book an appointment?",
      "ground_truth": "You can book an appointment by calling the clinic or visiting the reception desk.",
      "expected_source": "appointment_policy.txt"
    }
  ]
}
```

**File: `evals/ragas_eval.py` (add to project)**
```python
from ragas import evaluate
from ragas.metrics import faithfulness, relevance, context_precision, context_recall
from datasets import Dataset

def run_ragas_eval():
    # Load eval data
    eval_data = json.loads(Path("evals/eval_data_ragas.json").read_text())
    
    # Generate answers using your assistant
    dataset_rows = []
    for item in eval_data["questions"]:
        q = item["question"]
        answer = assistant.ask(q)
        retriever = assistant.vector_store.as_retriever()
        context = retriever.invoke(q)
        context_text = "\n".join([d.page_content for d in context])
        
        dataset_rows.append({
            "question": q,
            "answer": answer,
            "context": context_text,
            "ground_truth": item["ground_truth"]
        })
    
    dataset = Dataset.from_dict({
        "question": [r["question"] for r in dataset_rows],
        "answer": [r["answer"] for r in dataset_rows],
        "context": [r["context"] for r in dataset_rows],
        "ground_truth": [r["ground_truth"] for r in dataset_rows]
    })
    
    results = evaluate(
        dataset=dataset,
        metrics=[faithfulness, relevance, context_precision, context_recall]
    )
    
    print(f"Faithfulness: {results['faithfulness'].score:.3f}")
    print(f"Relevance: {results['relevance'].score:.3f}")
    print(f"Context Precision: {results['context_precision'].score:.3f}")
    print(f"Context Recall: {results['context_recall'].score:.3f}")
```

---

## Summary: What RAGAS Does

| Metric | Measures | Catches |
|---|---|---|
| **Faithfulness** | Does answer match doc? | Agent hallucination |
| **Relevance** | Does answer address Q? | Vague/irrelevant answers |
| **Context Precision** | Are retrieved docs relevant? | Bad retrieval |
| **Context Recall** | Do docs have all needed info? | Incomplete retrieval |

**Your project + RAGAS** = Comprehensive QA system evaluation.

---

## Conclusion

Your project demonstrates:

1. **RAG**: Retrieval grounds answers (prevents hallucination)
2. **Safety**: Guardrails + LangGraph explicit routing (codes-level constraints)
3. **HyDE**: Advanced retrieval technique (measures showed zero improvement on small corpus, but technique is sound)
4. **LangGraph**: Stateful workflow orchestration (safety guarantees)
5. **Observability**: LangSmith traces (debugging at scale)
6. **Evaluation**: Retrieval metrics + RAGAS (data-driven improvement)

All major GenAI concepts covered. Production-ready architecture.

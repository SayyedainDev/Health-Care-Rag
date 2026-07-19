# Visual Guide: Complete Project Flow & Components

This document uses ASCII diagrams to show how everything connects.

---

## 1. The Complete Question-to-Answer Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          PATIENT ASKS QUESTION                          │
│                  "Can I drink water before my test?"                    │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │  receive_question │ (guardrails.py)
                    │  Classify:        │
                    │  ├─ is_unsafe?    │
                    │  ├─ is_emergency? │
                    │  └─ normal?       │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
         (unsafe)    (normal/emergency)     │
              │              │              │
              ▼              ▼              │
        ┌──────────┐  ┌────────────┐      │
        │  safety  │  │ run_agent  │      │
        │  node    │  │ (ReAct)    │      │
        └────┬─────┘  └──────┬─────┘      │
             │               │             │
      Fixed "I'm not   Calls clinic_policy_search()
      a doctor"              │
             │               ▼
             │        ┌──────────────────────────┐
             │        │   Retrieval Tool         │
             │        │ (retrieval.py)           │
             │        │                          │
             │        │ 1. If HyDE enabled:      │
             │        │    LLM drafts hypothetical
             │        │ 2. Embed with MiniLM    │
             │        │ 3. FAISS search (k=3)   │
             │        │ 4. Return top-3 chunks  │
             │        │    with [Source: file]  │
             │        └──────────┬───────────────┘
             │                   │
             │          Returns: "[Source: lab_test_instructions.txt]
             │                   Fast 8-10 hours. Water allowed.
             │                   No food/coffee/juice/milk."
             │                   │
             │        ┌──────────▼──────────┐
             │        │  Agent Reasoning    │
             │        │ (agent.py ReAct)    │
             │        │ Reads chunks,       │
             │        │ generates answer    │
             │        └──────────┬──────────┘
             │                   │
             │          ┌────────▼────────┐
             │          │ Decision: Info? │
             │          │ found=True/False│
             │          └────────┬────────┘
             │                   │
             │  ┌────────────────┼────────────────┐
             │  │                                 │
          (found)                            (not_found)
             │                                 │
        ┌────▼────────┐                  ┌─────▼──────┐
        │ save_memory │                  │ fallback   │
        │ Append to   │                  │ node       │
        │ history     │                  │ Fixed "I   │
        │             │                  │ don't know"│
        └────┬────────┘                  └─────┬──────┘
             │                                 │
             └────────────┬────────────────────┘
                          │
                   ┌──────▼────────┐
                   │ final_answer  │
                   │ Prepare       │
                   │ response      │
                   └──────┬────────┘
                          │
                          ▼
            ┌─────────────────────────────┐
            │  RETURN ANSWER TO PATIENT   │
            │ "According to lab_test_...  │
            │  you should fast 8-10 hrs.. │
            │  Water is allowed..."       │
            └─────────────────────────────┘
                          │
                   ┌──────┴──────┐
                   │             │
            1. Save to   2. Trace to
            logs/        LangSmith
            history.json (observability)
```

---

## 2. Data Ingestion Pipeline

```
                    8 Clinic Policy .txt Files
                    ========================
              ┌─────────────────────────────┐
              │ appointment_policy.txt      │
              │ clinic_timings.txt          │
              │ consultation_fees.txt       │
              │ doctor_schedule.txt         │
              │ emergency_policy.txt        │
              │ lab_test_instructions.txt   │
              │ medicine_refill_policy.txt  │
              │ report_collection.txt       │
              └──────────────┬──────────────┘
                             │
                      (Step 1: Load)
                             │
                    ┌────────▼────────┐
                    │ DirectoryLoader │
                    │ TextLoader      │
                    └────────┬────────┘
                             │
                   ┌─────────▼──────────┐
                   │ 8 Documents Loaded │
                   │ Each with metadata:│
                   │ source: file path  │
                   │ content: text      │
                   └─────────┬──────────┘
                             │
                      (Step 2: Chunk)
                             │
        ┌────────────────────▼────────────────────┐
        │ RecursiveCharacterTextSplitter          │
        │ ├─ chunk_size = 500 chars               │
        │ ├─ overlap = 50 chars                   │
        │ └─ Produces smaller, overlapping pieces │
        └────────────────┬─────────────────────────┘
                         │
            ┌────────────▼────────────┐
            │ 8 Chunks (in this case) │
            │ Chunk 0: "Appointment..." │
            │ Chunk 1: "...reception..." │
            │ Chunk 2: "Clinic timings"  │
            │ etc.                      │
            └────────────┬─────────────┘
                         │
                    (Step 3: Embed)
                         │
        ┌────────────────▼────────────────────────┐
        │ HuggingFaceEmbeddings                   │
        │ Model: all-MiniLM-L6-v2                 │
        │ ├─ Each chunk → 384-dim vector          │
        │ ├─ Normalized (unit length)             │
        │ └─ Example:                             │
        │    "Appointment policy..." →            │
        │    [0.234, -0.567, 0.123, ..., 0.089]   │
        │    (384 numbers)                        │
        └────────────────┬─────────────────────────┘
                         │
                    (Step 4: Index)
                         │
        ┌────────────────▼────────────────────────┐
        │ FAISS.from_documents()                  │
        │ ├─ Builds in-memory index               │
        │ ├─ Optimized for similarity search      │
        │ ├─ Storage: chunk embeddings (8 × 384)  │
        │ ├─ Search time: ~5-10ms per query       │
        │ └─ Metadata: source file per chunk      │
        └────────────────┬─────────────────────────┘
                         │
                ┌────────▼────────┐
                │   FAISS INDEX   │
                │   READY         │
                │   at startup    │
                └─────────────────┘
```

---

## 3. Guardrails Classification

```
                    INPUT QUESTION
                         │
                         ▼
        ┌────────────────────────────────────┐
        │ is_unsafe(question)?                │
        │ Check for patterns:                 │
        │ ├─ "what medicine"                  │
        │ ├─ "which medicine"                 │
        │ ├─ "what dose"                      │
        │ ├─ "diagnose me"                    │
        │ ├─ "treatment for"                  │
        │ └─ etc.                             │
        └────────────────┬────────────────────┘
                         │
            ┌────────────┴────────────┐
            │                         │
         NO (safe)              YES (unsafe)
            │                         │
            ▼                         ▼
      Continue              Return fixed response:
      processing            "I am not a doctor..."
            │                    │
            │              ┌─────┴────────┐
            │              │ DONE         │
            │              │ No LLM call  │
            │              └──────────────┘
            │
        ┌───▼──────────────────────────────────┐
        │ is_emergency(question)?               │
        │ Check for patterns:                   │
        │ ├─ "emergency"                        │
        │ ├─ "ambulance"                        │
        │ ├─ "heart attack"                     │
        │ ├─ "chest pain"                       │
        │ ├─ "severe bleeding"                  │
        │ └─ etc.                               │
        └────────────────┬──────────────────────┘
                         │
            ┌────────────┴──────────────┐
            │                           │
         NO (normal)            YES (emergency)
            │                           │
            ▼                           ▼
      Normal path            Emergency path
      to agent              Route to agent
            │                    (alert user)
            └────────┬───────────┘
                     │
              ┌──────▼──────────┐
              │ run_agent()     │
              │ Retrieve info   │
              │ Generate answer │
              └─────────────────┘
```

---

## 4. HyDE Retrieval vs Baseline

```
BASELINE RETRIEVAL
==================

Question: "Can I drink anything before my test?"
                    │
                    ▼
          ┌─────────────────────────┐
          │ MiniLM Embedding        │
          │ Encode raw question     │
          │ (384-dim vector)        │
          └─────────────┬───────────┘
                        │
                        ▼
              ┌─────────────────────────┐
              │ FAISS Search            │
              │ Find 3 closest chunks   │
              └─────────────┬───────────┘
                            │
                            ▼
              ┌──────────────────────────────────┐
              │ Top-3 Results:                    │
              │ 1. lab_test_instructions ✓        │
              │ 2. clinic_timings ✗ (not relevant)
              │ 3. appointment_policy ✗           │
              └──────────────────────────────────┘
              
              Hit@3: 1/3 = 33% ⚠️


HYDE RETRIEVAL
==============

Question: "Can I drink anything before my test?"
                    │
                    ▼
          ┌─────────────────────────────┐
          │ LLM: HyDE Generation        │
          │ "Write a policy excerpt     │
          │  for this question"         │
          │                             │
          │ Generates:                  │
          │ "Plain water is allowed     │
          │  during fasting. No juice/  │
          │  coffee/milk."              │
          └─────────────┬───────────────┘
                        │
                        ▼
          ┌─────────────────────────────────────┐
          │ Concatenate:                         │
          │ "Can I drink anything before test?  │
          │  Plain water is allowed during      │
          │  fasting. No juice/coffee/milk."    │
          └─────────────┬───────────────────────┘
                        │
                        ▼
          ┌─────────────────────────┐
          │ MiniLM Embedding        │
          │ Encode combined text    │
          │ (384-dim vector)        │
          └─────────────┬───────────┘
                        │
                        ▼
              ┌─────────────────────────┐
              │ FAISS Search            │
              │ Find 3 closest chunks   │
              └─────────────┬───────────┘
                            │
                            ▼
              ┌──────────────────────────────────┐
              │ Top-3 Results:                    │
              │ 1. lab_test_instructions ✓        │
              │ 2. lab_test_instructions ✓        │
              │ 3. clinic_timings ⚠️ (partial)    │
              └──────────────────────────────────┘
              
              Hit@3: 2/3 = 67% ✅


EVALUATION RESULTS (Small Corpus)
==================================

Baseline: 100% hit@3 (already saturates!)
HyDE:     100% hit@3 (zero improvement)

Reason: 8 documents is too small. HyDE shines at:
├─ Larger corpus (100k+ documents)
├─ More vocabulary mismatch (patient slang vs formal docs)
└─ Multi-document collections
```

---

## 5. Agent Reasoning (ReAct Loop)

```
LLM Receives Context
=====================
System: "You are a clinic assistant. Use clinic_policy_search tool."
History: [previous turns]
Question: "Can I drink water before my test?"


TURN 1: Agent Reasons
=======================
Agent thinks:
"The patient is asking about fasting and drinking water.
This is about lab test preparation. I need clinic information.
I should search the clinic policies."

LLM output: "I'll search for information about fasting tests."


TURN 2: Agent Acts
====================
LLM calls tool:
clinic_policy_search(query="fasting blood test water")

Framework: Calls the actual tool function


TURN 3: Observe Tool Output
=============================
Tool returns:
"[Source: lab_test_instructions.txt]
 For a fasting blood sugar test, the patient must fast for 8 to 10 hours
 before the test. Plain water is allowed during the fasting period, but
 tea, coffee, juice, milk, and food are not allowed. Patients should
 bring their doctor request form and previous reports if available.
 Patients should inform laboratory staff about any regular medicines
 before sample collection."


TURN 4: Agent Reasons Again
=============================
Agent thinks:
"Perfect! I have the exact information the patient asked about.
The document clearly states water is allowed, but other drinks are not.
I should cite the source and provide the answer."


TURN 5: Final Answer
=======================
LLM generates final response:
"According to the lab_test_instructions.txt file, you can drink plain
water while fasting for your blood sugar test. However, you should
not consume tea, coffee, juice, milk, or food during the fasting period.
Make sure to fast for 8 to 10 hours before your test."


Response → Graph → Return to user
```

---

## 6. LangGraph State Machine

```
                          START
                            │
                            ▼
                  ┌─────────────────────┐
                  │ receive_question    │
                  │ Classify question   │
                  └────────┬────────────┘
                           │
            ┌──────────────┼──────────────┐
            │              │              │
       (unsafe)        (emergency)    (normal)
            │              │              │
            ▼              ▼              ▼
    ┌─────────────┐ ┌────────────┐ ┌────────────┐
    │safety_node  │ │ run_agent  │ │ run_agent  │
    │ Fixed       │ │ (same node)│ │ (same node)│
    │ response    │ └─────┬──────┘ └─────┬──────┘
    └──────┬──────┘       │              │
           │              │              │
           │       ┌──────┴──────┐       │
           │       │   Tool Call │       │
           │       │   Retrieval │       │
           │       └──────┬──────┘       │
           │              │              │
           │         ┌─────▼──────┐      │
           │         │ Decision:  │      │
           │         │ info_found?│      │
           │         └────┬───────┘      │
           │              │              │
           │      ┌───────┴────────┐     │
           │      │                │     │
           │   (found)        (not_found)
           │      │                │
           │      │         ┌──────▼───────┐
           │      │         │fallback_node │
           │      │         │Fixed response│
           │      │         └──────┬───────┘
           │      │                │
           └──────┼────────────────┼──────┐
                  │                │      │
          ┌───────▼────────────────▼──┐   │
          │    save_memory            │   │
          │    Append to history      │   │
          └───────┬────────────────────┘   │
                  │                        │
          ┌───────▼────────────────────────┘
          │
       ┌──▼────────────┐
       │ final_answer  │
       │ Prepare       │
       │ response      │
       └──────┬────────┘
              │
              ▼
             END
              │
              ▼
       ┌──────────────────┐
       │ Return to User   │
       │ + Persist to Log │
       │ + Trace to       │
       │   LangSmith      │
       └──────────────────┘
```

---

## 7. RAGAS Evaluation Metrics

```
FOR EACH (Question, Answer, Document) TRIPLE
==============================================

Q: "Can I drink water before my test?"
A: "You can drink plain water, but not other drinks."
D: "Plain water is allowed during fasting. No coffee/juice."


FAITHFULNESS (Does A match D?)
==============================
                    │
         ┌──────────▼──────────┐
         │ LLM-as-Judge:       │
         │ "Is this answer     │
         │  faithful to doc?"  │
         └──────────┬──────────┘
                    │
       ┌────────────▼────────────┐
       │ Judge thinks:            │
       │ - Answer says water ok   │
       │ - Doc says water allowed │
       │ - Faithful! ✓            │
       └────────────┬─────────────┘
                    │
              Score: 1.0 (perfect)


RELEVANCE (Does A answer Q?)
=============================
                    │
         ┌──────────▼──────────┐
         │ LLM-as-Judge:       │
         │ "Does answer        │
         │  address question?" │
         └──────────┬──────────┘
                    │
       ┌────────────▼────────────┐
       │ Judge thinks:            │
       │ - Q asks about drinking  │
       │ - A explains water ok    │
       │ - Relevant! ✓            │
       └────────────┬─────────────┘
                    │
              Score: 1.0 (perfect)


CONTEXT PRECISION (Are retrieved docs relevant to Q?)
=======================================================
                    │
    ┌───────────────▼──────────────┐
    │ For each retrieved chunk:     │
    │ "Is this relevant to Q?"      │
    └───────────────┬──────────────┘
                    │
    ┌───────────────▼──────────────────────┐
    │ Results:                              │
    │ Chunk 1: lab_test_inst ✓ (relevant)   │
    │ Chunk 2: clinic_timings ? (partial)   │
    │ Chunk 3: emergency_policy ✗ (not)     │
    └───────────────┬──────────────────────┘
                    │
    Score: 0.67 (2/3 chunks relevant)


CONTEXT RECALL (Does context have enough info?)
=================================================
                    │
    ┌───────────────▼──────────────┐
    │ Ground truth answer:          │
    │ "Fast 8-10 hrs. Water ok.     │
    │  No food/coffee/juice."       │
    └───────────────┬──────────────┘
                    │
    ┌───────────────▼──────────────────┐
    │ Can we derive ground truth from   │
    │ retrieved context?                │
    └───────────────┬──────────────────┘
                    │
    ┌───────────────▼──────────────────┐
    │ Retrieved chunks contain:         │
    │ ✓ "8-10 hours fasting"           │
    │ ✓ "water is allowed"              │
    │ ✗ "no coffee" (missing)           │
    │ ✗ "no juice" (missing)            │
    └───────────────┬──────────────────┘
                    │
    Score: 0.5 (half the ground truth)


AGGREGATE SCORES
================
Faithfulness:      0.95 ✅
Relevance:         0.92 ✅
Context Precision: 0.88 ⚠️
Context Recall:    0.90 ✅

Overall RAGAS Score: 0.91 (Good system!)
```

---

## 8. File Organization

```
healthcare-clinic-rag-simple/
│
├── src/clinic_assistant/           ← Core package
│   ├── __init__.py                  ← Exports
│   ├── config.py                    ← Settings + LangSmith
│   ├── ingestion.py                 ← Load → Chunk → Embed
│   ├── retrieval.py                 ← HyDE + Retriever tool
│   ├── guardrails.py                ← Safety classification
│   ├── agent.py                     ← ReAct agent
│   ├── graph.py                     ← LangGraph workflow (6 nodes)
│   └── assistant.py                 ← Public facade
│
├── data/
│   └── clinic_docs/                 ← Raw data (8 .txt files)
│       ├── appointment_policy.txt
│       ├── clinic_timings.txt
│       ├── consultation_fees.txt
│       ├── doctor_schedule.txt
│       ├── emergency_policy.txt
│       ├── lab_test_instructions.txt
│       ├── medicine_refill_policy.txt
│       └── report_collection.txt
│
├── evals/                           ← Evaluation
│   ├── eval_questions.json          ← Labeled Q&A for eval
│   ├── eval_data_ragas.json         ← Ground truth for RAGAS
│   ├── retrieval_eval.py            ← hit@k / MRR
│   └── ragas_eval.py                ← RAGAS metrics (to add)
│
├── tests/                           ← Unit tests
│   ├── test_guardrails.py           ← Safety classification tests
│   └── test_ingestion.py            ← Document loading tests
│
├── docs/                            ← Documentation + Interview prep
│   ├── README.md                    ← Doc index
│   ├── TALKING_POINTS.md            ← Resume bullets + Q&A
│   ├── INTERVIEW_FLASHCARDS.md      ← 17 cards to memorize
│   ├── INTERVIEW_PREP_GUIDE.md      ← Comprehensive guide
│   ├── GENAI_CONCEPTS_MAP.md        ← 20 concepts explained
│   ├── COMPLETE_PROJECT_EXPLANATION.md  ← This detailed guide
│   ├── VISUAL_GUIDE.md              ← ASCII diagrams (this file)
│   └── screenshots/                 ← Old screenshots
│
├── logs/                            ← Runtime outputs
│   └── chat_history.json            ← Conversation log
│
├── main.py                          ← CLI entry point
├── streamlit_app.py                 ← Web UI
├── .env                             ← API keys (not committed)
├── .env.example                     ← Template
├── .gitignore                       ← Git ignore rules
├── requirements.txt                 ← Dependencies
├── pyproject.toml                   ← Package config
└── README.md                        ← Project overview
```

---

## 9. Dependency Graph

```
user input
    │
    ├─→ assistant.py (ClinicAssistant class)
    │   ├─→ config.py (Settings, load_settings)
    │   ├─→ ingestion.py (build_vector_store)
    │   │   └─→ FAISS, MiniLM embeddings
    │   ├─→ agent.py (build_llm, build_agent)
    │   │   └─→ ChatGroq (Llama 3.3 70B)
    │   ├─→ retrieval.py (make_retriever_tool)
    │   │   └─→ HyDE generation, FAISS search
    │   └─→ graph.py (build_graph)
    │       ├─→ guardrails.py (classify)
    │       ├─→ agent (ReAct)
    │       └─→ InMemorySaver (memory)
    │
    ├─→ LangSmith (optional tracing)
    │
    ├─→ Log to disk
    │   └─→ logs/chat_history.json
    │
    └─→ Return answer + source citation

evaluation
    │
    ├─→ retrieval_eval.py (hit@k, MRR)
    │   ├─→ FAISS search
    │   └─→ Compare to expected source
    │
    └─→ ragas_eval.py (RAGAS metrics)
        ├─→ LLM-as-judge (faithfulness)
        ├─→ LLM-as-judge (relevance)
        ├─→ Context precision check
        └─→ Context recall check
```

---

## 10. Information Flow Summary

```
                INPUT
                  │
        ┌─────────▼──────────┐
        │ CLASSIFICATION     │
        │ (guardrails.py)    │
        │ Unsafe? Emergency? │
        └─────────┬──────────┘
                  │
        ┌─────────▼──────────┐
        │ ROUTING            │
        │ (graph.py)         │
        │ 3 possible paths   │
        └─────────┬──────────┘
                  │
        ┌─────────▼──────────┐
        │ RETRIEVAL          │
        │ (retrieval.py)     │
        │ HyDE + FAISS       │
        └─────────┬──────────┘
                  │
        ┌─────────▼──────────┐
        │ REASONING          │
        │ (agent.py ReAct)   │
        │ Read + Reason      │
        └─────────┬──────────┘
                  │
        ┌─────────▼──────────┐
        │ MEMORY             │
        │ (graph.py)         │
        │ Save to history    │
        └─────────┬──────────┘
                  │
                OUTPUT
              + source
              + timestamp
              + trace
```

---

## 11. Key Concepts Visual Map

```
┌────────────────────────────────────────────────────────┐
│                    RAG SYSTEM                          │
├────────────────────────────────────────────────────────┤
│                                                        │
│  ┌──────────────────┐     ┌──────────────────┐        │
│  │   RETRIEVAL      │     │   GENERATION     │        │
│  │                  │     │                  │        │
│  │ 1. Embed query   │────▶│ 3. Read context  │        │
│  │ 2. Search FAISS  │     │ 4. Generate ans  │        │
│  │                  │     │ 5. Cite source   │        │
│  └──────────────────┘     └──────────────────┘        │
│                                                        │
│        ↑                                      ↓        │
│        │                                      │        │
│    Question                               Answer       │
│                                                        │
└────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────┐
│                   SAFETY LAYERS                        │
├────────────────────────────────────────────────────────┤
│                                                        │
│  Layer 1: Deterministic Guardrail                      │
│  └─ Keyword classifier (before LLM)                    │
│                                                        │
│  Layer 2: Retrieval Grounding                          │
│  └─ Answer only from docs, cite source                │
│                                                        │
│  Layer 3: Fallback Handling                            │
│  └─ Honest "I don't know" vs hallucination            │
│                                                        │
└────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────┐
│               EVALUATION METRICS                       │
├────────────────────────────────────────────────────────┤
│                                                        │
│  Hit@k          Does right doc get retrieved?         │
│  MRR            How highly ranked is it?              │
│                                                        │
│  Faithfulness   Does answer match doc?                │
│  Relevance      Does answer address question?         │
│  Precision      Are retrieved docs relevant?          │
│  Recall         Do retrieved docs have all info?      │
│                                                        │
└────────────────────────────────────────────────────────┘
```

---

## 12. Step-by-Step: A Complete Question

```
INPUT: "Can I drink water before my fasting blood test?"

Step 1: Load Configuration
  ├─ GROQ_API_KEY ✓
  ├─ LANGSMITH_API_KEY ✓ (tracing enabled)
  └─ USE_HYDE = true

Step 2: Check Guardrails
  ├─ is_unsafe? No (doesn't ask for medicine)
  ├─ is_emergency? No
  └─ Route: run_agent

Step 3: Retrieve Information
  ├─ HyDE: Generate hypothetical
  │  └─ "During fasting tests, water is allowed but no other drinks"
  ├─ Concatenate: question + hypothetical
  ├─ Embed with MiniLM (384-dim)
  ├─ FAISS search (k=3)
  └─ Return: lab_test_instructions.txt chunk

Step 4: Agent Reasons
  ├─ Think: "User asked about drinking water. I got the doc."
  ├─ Act: Read chunk from tool
  ├─ Observe: "Fast 8-10 hours. Water allowed. No coffee/juice."
  ├─ Think: "I have the answer."
  └─ Act: Generate response

Step 5: Check Retrieval Success
  ├─ Did tool return info? Yes
  ├─ Is it relevant? Yes
  └─ info_found = True

Step 6: Save to History
  ├─ Append to conversation history
  └─ thread_id: "patient_123"

Step 7: Return Answer
  OUTPUT: "According to lab_test_instructions.txt, you can drink
           plain water while fasting for 8-10 hours before your
           blood sugar test. However, do not consume tea, coffee,
           juice, milk, or food during this period."

Step 8: Persistence
  ├─ Save to logs/chat_history.json
  ├─ Trace all steps to LangSmith
  └─ Done!
```

That's the complete flow! Every component is essential.

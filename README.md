# 🏥 Healthcare Clinic RAG Assistant

A production-style **RAG chatbot** for a private healthcare clinic in Pakistan. Patients ask about appointments, doctor schedules, lab tests, fees, and emergencies — the assistant answers **only from clinic policy documents**, with source citations, deterministic safety guardrails, and full observability.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-framework-1C3C3C)
![LangGraph](https://img.shields.io/badge/LangGraph-orchestration-FF6F61)
![FAISS](https://img.shields.io/badge/FAISS-vector%20search-0467DF)
![Groq](https://img.shields.io/badge/Groq-Llama%203.3%2070B-F55036)
![LangSmith](https://img.shields.io/badge/LangSmith-tracing-2D6A4F)

## ✨ Key Features

| Feature | What it does |
|---|---|
| **HyDE retrieval** | The LLM drafts a hypothetical policy excerpt for each query and searches with it — bridging the gap between patient phrasing and formal document language ([Gao et al., 2022](https://arxiv.org/abs/2212.10496)) |
| **Deterministic guardrails** | Medical-advice requests are blocked by a keyword classifier **before** any LLM call — safety never depends on model behaviour |
| **LangGraph orchestration** | 6-node stateful workflow with conditional routing (safety / emergency / fallback paths) and per-thread conversation memory |
| **Grounded answers only** | ReAct agent answers strictly from retrieved chunks, cites the source file, and falls back gracefully when documents have no answer |
| **LangSmith observability** | Every graph run, agent step, tool call, and HyDE generation traced end-to-end |
| **Retrieval evaluation** | Built-in harness measuring hit@k and MRR for baseline vs HyDE retrieval on labeled questions |
| **Unit tested** | Guardrails and ingestion covered by pytest — no API keys needed to run tests |

## 🏗️ Architecture

```mermaid
flowchart TD
    START([START]) --> RQ[receive_question<br/><i>guardrail classification</i>]
    RQ -- unsafe --> SN[safety_node<br/><i>fixed safety response</i>]
    RQ -- emergency --> RA
    RQ -- normal --> RA[run_agent<br/><i>ReAct agent + HyDE retrieval</i>]
    RA -- found --> SM[save_memory]
    RA -- not_found --> FB[fallback_node<br/><i>fixed fallback response</i>]
    SN --> SM
    FB --> SM
    SM --> FA[final_answer] --> E([END])

    subgraph Retrieval tool
        RA -.calls.-> T[clinic_policy_search]
        T --> H[HyDE: LLM drafts<br/>hypothetical excerpt]
        H --> V[(FAISS<br/>MiniLM embeddings)]
        V --> T
    end
```

### How a question flows

1. **Guardrails first** — `receive_question` classifies the query. Requests for diagnosis/medication are routed straight to a fixed safety response; the LLM is never consulted.
2. **HyDE retrieval** — the agent calls `clinic_policy_search`; the tool asks the LLM for a short hypothetical policy excerpt, embeds *question + excerpt*, and searches FAISS. The original question is kept in the query so HyDE can only add signal, never lose keywords.
3. **Grounded generation** — the ReAct agent answers only from retrieved chunks and cites the source file (e.g. `lab_test_instructions.txt`).
4. **Honest fallback** — if retrieval finds nothing relevant, a fixed fallback response is returned instead of a hallucinated answer.
5. **Memory** — each Q&A turn is checkpointed per `thread_id` (LangGraph `InMemorySaver`), so follow-ups like *"can I drink water during that time?"* resolve correctly.

## 📁 Project Structure

```
healthcare-clinic-rag/
├── src/clinic_assistant/       # Core package
│   ├── config.py               # Settings + LangSmith setup
│   ├── ingestion.py            # Load → chunk → embed → FAISS
│   ├── retrieval.py            # HyDE + retriever tool
│   ├── guardrails.py           # Safety/emergency classification
│   ├── agent.py                # ReAct agent (Groq Llama 3.3 70B)
│   ├── graph.py                # LangGraph workflow (6 nodes, 2 conditional edges)
│   └── assistant.py            # Public facade: ClinicAssistant.ask()
├── data/clinic_docs/           # 8 clinic policy documents (.txt)
├── evals/                      # Retrieval evaluation (baseline vs HyDE)
├── tests/                      # Unit tests (pytest, no API keys needed)
├── docs/                       # Screenshots + interview talking points
├── main.py                     # CLI entry point
├── streamlit_app.py            # Web chat UI
└── pyproject.toml
```

## 🚀 Quickstart

```bash
# 1. Clone and create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install
pip install -r requirements.txt

# 3. Configure keys
cp .env.example .env               # then add your GROQ_API_KEY
                                   # (optional) LANGSMITH_API_KEY for tracing

# 4. Run the demo suite (5 required questions + memory/fallback/safety tests)
python main.py

# Or ask a single question
python main.py -q "How long should I fast before a blood sugar test?"

# Or launch the web UI (has a live HyDE on/off toggle)
streamlit run streamlit_app.py
```

## 🔬 Evaluation

Compare baseline similarity search against HyDE on 10 labeled questions:

```bash
python evals/retrieval_eval.py
```

Reports **hit@3** (is the correct source document in the top 3 results?) and **MRR** (how highly is it ranked?) for both modes, per question and in aggregate.

An honest finding: on this 8-document corpus, baseline retrieval already saturates (100% hit@3, 0.95 MRR), so HyDE shows no measurable lift here — its value appears as the corpus grows and patient phrasing diverges further from document wording. The harness exists to *prove* that claim rather than assume it, and to catch regressions when documents or chunking change.

## 🧪 Tests

```bash
pytest
```

Guardrail classification and document ingestion are tested without any network or API keys.

## 🔭 Observability (LangSmith)

Add `LANGSMITH_API_KEY` to `.env` and every run is traced to the `healthcare-clinic-rag` project at [smith.langchain.com](https://smith.langchain.com) — full visibility into graph routing decisions, agent reasoning steps, HyDE generations, retrieved chunks, and token usage/latency per call.

## ⚙️ Configuration

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | — | **Required.** Free at [console.groq.com](https://console.groq.com) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Any Groq-hosted model |
| `LANGSMITH_API_KEY` | — | Optional. Enables tracing |
| `USE_HYDE` | `true` | Toggle HyDE retrieval |

Chunking (500/50), retrieval k (3), and the embedding model (`all-MiniLM-L6-v2`) are set in [src/clinic_assistant/config.py](src/clinic_assistant/config.py).

## ⚠️ Disclaimer

This assistant answers administrative questions from clinic documents only. It does **not** provide medical diagnosis, dosage, or treatment advice — such requests receive a fixed safety response.

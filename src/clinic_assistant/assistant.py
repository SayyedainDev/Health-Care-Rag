"""Public facade: wires ingestion, retrieval, agent, and graph together."""

import json
import warnings
from datetime import datetime

from clinic_assistant.agent import build_agent, build_llm
from clinic_assistant.config import Settings, load_settings
from clinic_assistant.graph import build_graph
from clinic_assistant.ingestion import build_vector_store
from clinic_assistant.retrieval import make_retriever_tool

# FAISS emits negative-score warnings for normalized embeddings; harmless.
warnings.filterwarnings("ignore", message="Relevance scores must be between")


class ClinicAssistant:
    """End-to-end clinic assistant.

    Usage:
        assistant = ClinicAssistant()
        answer = assistant.ask("How can I book an appointment?")
    """

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or load_settings()
        mode = "HyDE" if self.settings.use_hyde else "baseline"
        print(f"Retrieval mode: {mode}")

        self.vector_store = build_vector_store(self.settings)
        self.llm = build_llm(self.settings)
        self.retriever_tool = make_retriever_tool(
            self.vector_store, self.llm, self.settings
        )
        self.agent = build_agent(self.llm, self.retriever_tool)
        self.graph = build_graph(self.agent)

    def ask(self, question: str, thread_id: str = "patient_123") -> str:
        """Answer one question on a conversation thread (memory is per-thread)."""
        result = self.graph.invoke(
            {"question": question},
            config={"configurable": {"thread_id": thread_id}},
        )
        answer = result["final_answer"]
        self._persist_turn(question, answer, thread_id)
        return answer

    def _persist_turn(self, question: str, answer: str, thread_id: str) -> None:
        """Append the turn to the on-disk chat log (audit trail)."""
        history_file = self.settings.history_file
        history_file.parent.mkdir(parents=True, exist_ok=True)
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

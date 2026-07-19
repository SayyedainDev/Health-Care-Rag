"""Central configuration: environment loading, settings, LangSmith setup."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    """All tunable knobs for the assistant in one place."""

    docs_dir: Path = PROJECT_ROOT / "data" / "clinic_docs"
    history_file: Path = PROJECT_ROOT / "logs" / "chat_history.json"

    # RAG pipeline
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 500
    chunk_overlap: int = 50
    retrieval_k: int = 3

    # LLM
    llm_model: str = "llama-3.3-70b-versatile"
    temperature: float = 0.0

    # Advanced retrieval
    use_hyde: bool = True

    # Observability
    langsmith_project: str = "healthcare-clinic-rag"


def load_settings() -> Settings:
    """Load .env, validate required keys, and configure LangSmith tracing."""
    load_dotenv(PROJECT_ROOT / ".env")

    if not os.getenv("GROQ_API_KEY"):
        raise ValueError(
            "GROQ_API_KEY is missing. Copy .env.example to .env and add your key."
        )

    settings = Settings()
    settings.llm_model = os.getenv("GROQ_MODEL", settings.llm_model)
    settings.use_hyde = os.getenv("USE_HYDE", "true").lower() in ("1", "true", "yes")

    _configure_langsmith(settings)
    return settings


def _configure_langsmith(settings: Settings) -> None:
    """Enable LangSmith tracing when an API key is present.

    Supports both the new (LANGSMITH_*) and legacy (LANGCHAIN_*) variable
    names so either style of key works out of the box.
    """
    api_key = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY")
    if not api_key:
        print("LangSmith tracing: disabled (no LANGSMITH_API_KEY found)")
        return

    os.environ.setdefault("LANGSMITH_API_KEY", api_key)
    os.environ.setdefault("LANGCHAIN_API_KEY", api_key)
    os.environ.setdefault("LANGSMITH_TRACING", "true")
    os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
    os.environ.setdefault("LANGSMITH_PROJECT", settings.langsmith_project)
    os.environ.setdefault("LANGCHAIN_PROJECT", settings.langsmith_project)
    print(f"LangSmith tracing: enabled (project: {os.environ['LANGSMITH_PROJECT']})")

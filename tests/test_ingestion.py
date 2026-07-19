"""Unit tests for document loading and chunking (no API keys or network needed)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from clinic_assistant.config import Settings
from clinic_assistant.ingestion import chunk_documents, load_documents

SETTINGS = Settings()


def test_all_clinic_documents_load():
    docs = load_documents(SETTINGS.docs_dir)
    assert len(docs) == 8
    sources = {Path(d.metadata["source"]).name for d in docs}
    assert "appointment_policy.txt" in sources
    assert "lab_test_instructions.txt" in sources


def test_chunks_respect_size_limit():
    docs = load_documents(SETTINGS.docs_dir)
    chunks = chunk_documents(docs, SETTINGS)
    assert len(chunks) >= len(docs)
    assert all(len(c.page_content) <= SETTINGS.chunk_size for c in chunks)


def test_chunks_keep_source_metadata():
    docs = load_documents(SETTINGS.docs_dir)
    chunks = chunk_documents(docs, SETTINGS)
    assert all("source" in c.metadata for c in chunks)

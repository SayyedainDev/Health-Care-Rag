"""Healthcare Clinic RAG Assistant.

A guardrailed, HyDE-enhanced RAG chatbot for a private healthcare clinic,
built with LangChain, LangGraph, FAISS, and Groq.
"""

from clinic_assistant.assistant import ClinicAssistant
from clinic_assistant.config import Settings, load_settings

__version__ = "1.0.0"
__all__ = ["ClinicAssistant", "Settings", "load_settings"]

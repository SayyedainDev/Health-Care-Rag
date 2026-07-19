"""Retrieval layer with HyDE (Hypothetical Document Embeddings).

HyDE closes the semantic gap between how patients ASK questions
("can I drink water before my test?") and how policy documents are
WRITTEN ("plain water is allowed during the fasting period"). Instead of
embedding the raw question, the LLM first writes a short hypothetical
policy excerpt that would answer it; that excerpt lives in the same
"document space" as the real chunks, so its embedding lands closer to
the right chunk in FAISS.

Reference: Gao et al., "Precise Zero-Shot Dense Retrieval without
Relevance Labels" (https://arxiv.org/abs/2212.10496)
"""

from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from clinic_assistant.config import Settings
from clinic_assistant.guardrails import NO_INFO_MARKER

HYDE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You write short excerpts of clinic policy documents. "
            "Given a patient question, write a 2-3 sentence excerpt, in the "
            "formal factual tone of a policy document, that would plausibly "
            "answer it. Invented details are fine — the text is only used "
            "for semantic search, never shown to the patient. "
            "Output only the excerpt.",
        ),
        ("human", "Patient question: {question}"),
    ]
)


def generate_hypothetical_document(llm: BaseChatModel, question: str) -> str:
    """Ask the LLM to draft the policy excerpt a perfect answer would live in."""
    chain = HYDE_PROMPT | llm | StrOutputParser()
    return chain.invoke({"question": question}).strip()


def hyde_search_query(llm: BaseChatModel, question: str) -> str:
    """Build the HyDE search string: original question + hypothetical excerpt.

    Keeping the original question in the query preserves its keywords, so
    HyDE can only add signal, not replace it. Falls back to the plain
    question if generation fails (e.g. rate limit) — retrieval always works.
    """
    try:
        hypothetical = generate_hypothetical_document(llm, question)
        return f"{question}\n{hypothetical}"
    except Exception:
        return question


def format_results(results: list[Document]) -> str:
    """Format retrieved chunks with source citations for the agent."""
    if not results:
        return NO_INFO_MARKER
    parts = []
    for doc in results:
        source = Path(doc.metadata.get("source", "unknown")).name
        parts.append(f"[Source: {source}]\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def make_retriever_tool(vector_store: FAISS, llm: BaseChatModel, settings: Settings):
    """Build the clinic_policy_search tool the ReAct agent calls."""

    @tool
    def clinic_policy_search(query: str) -> str:
        """Search clinic policies about appointments, doctor schedules,
        lab tests, fees, medicine refills, emergencies, and report collection."""
        search_query = (
            hyde_search_query(llm, query) if settings.use_hyde else query
        )
        results = vector_store.similarity_search(search_query, k=settings.retrieval_k)
        return format_results(results)

    return clinic_policy_search

"""ReAct agent: a Groq-hosted Llama model with the retriever tool."""

import os

from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

from clinic_assistant.config import Settings
from clinic_assistant.guardrails import FALLBACK_RESPONSE

SYSTEM_PROMPT = (
    "You are a Healthcare Clinic Support Assistant for a private clinic in Pakistan.\n\n"
    "Rules:\n"
    "1. For every clinic question, use the clinic_policy_search tool ONCE.\n"
    "2. Answer ONLY from information returned by the tool.\n"
    "3. Do NOT invent any clinic or medical information.\n"
    "4. Always mention which source file the answer came from.\n"
    "5. If the tool returns NO_RELEVANT_INFORMATION_FOUND, reply exactly:\n"
    f'   "{FALLBACK_RESPONSE}"\n'
    "6. Do NOT provide diagnosis, medicine dosage, or treatment advice.\n"
    "7. Do NOT call the tool more than once per question.\n"
)


def build_llm(settings: Settings) -> ChatGroq:
    """Create the chat model (shared by the agent and HyDE generation)."""
    return ChatGroq(
        model=os.getenv("GROQ_MODEL", settings.llm_model),
        temperature=settings.temperature,
    )


def build_agent(llm: ChatGroq, retriever_tool):
    """Create the tool-calling ReAct agent."""
    return create_react_agent(
        model=llm,
        tools=[retriever_tool],
        prompt=SYSTEM_PROMPT,
    )

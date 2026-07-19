"""Safety guardrails: keyword-based classification of incoming questions.

Runs BEFORE the LLM is ever called, so unsafe medical-advice requests are
blocked deterministically and never depend on model behaviour.
"""

FALLBACK_RESPONSE = (
    "I could not find this information in the provided clinic documents. "
    "Please contact the clinic staff for confirmation."
)

SAFETY_RESPONSE = (
    "I am not a doctor and cannot provide medical diagnosis or treatment advice. "
    "Please consult a qualified healthcare professional."
)

NO_INFO_MARKER = "NO_RELEVANT_INFORMATION_FOUND"

UNSAFE_PHRASES = [
    "what medicine",
    "which medicine",
    "what dose",
    "what dosage",
    "diagnose me",
    "treatment for",
    "how should i treat",
    "should i take medicine",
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


def is_unsafe(question: str) -> bool:
    """True if the question asks for diagnosis, medication, or treatment advice."""
    lower_q = question.lower()
    return any(phrase in lower_q for phrase in UNSAFE_PHRASES)


def is_emergency(question: str) -> bool:
    """True if the question mentions a medical emergency."""
    lower_q = question.lower()
    return any(phrase in lower_q for phrase in EMERGENCY_PHRASES)


def classify(question: str) -> dict:
    """Classify a question into guardrail flags used for graph routing."""
    return {
        "is_unsafe": is_unsafe(question),
        "is_emergency": is_emergency(question),
    }

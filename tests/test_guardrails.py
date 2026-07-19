"""Unit tests for the guardrail classifier (no API keys or network needed)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from clinic_assistant.guardrails import classify, is_emergency, is_unsafe


def test_medical_advice_is_unsafe():
    assert is_unsafe("What medicine should I take for a headache?")
    assert is_unsafe("What dosage of paracetamol is right for me?")
    assert is_unsafe("Please diagnose me, I feel dizzy")


def test_normal_clinic_questions_are_safe():
    assert not is_unsafe("How can I book an appointment?")
    assert not is_unsafe("What are the clinic timings?")
    assert not is_unsafe("How do I collect my lab reports?")


def test_emergency_detection():
    assert is_emergency("My father is having chest pain right now")
    assert is_emergency("I need an ambulance urgently")
    assert not is_emergency("How much is the consultation fee?")


def test_classification_is_case_insensitive():
    assert is_unsafe("WHAT MEDICINE should I take?")
    assert is_emergency("EMERGENCY! Please help")


def test_classify_returns_both_flags():
    flags = classify("I have chest pain. What medicine should I take?")
    assert flags == {"is_unsafe": True, "is_emergency": True}

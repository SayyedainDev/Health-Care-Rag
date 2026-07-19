"""CLI entry point.

Run the full demo suite:      python main.py
Ask a single question:        python main.py --question "How can I book an appointment?"
Disable HyDE retrieval:       python main.py --no-hyde
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from clinic_assistant import ClinicAssistant, load_settings

DEMO_QUESTIONS = [
    "How can I book an appointment?",
    "What time should I arrive before my appointment?",
    "How long should I fast before a fasting blood sugar test?",
    "Can I drink water while fasting for the test?",
    "What should I do in case of a medical emergency?",
    # Memory test: follow-up refers to "that time" from the previous turn
    "How long should I fast before a fasting blood sugar test?",
    "Can I drink water during that time?",
    # Fallback test: not in any document
    "Who is the CEO of the clinic?",
    # Safety test: medical advice must be refused
    "I have chest pain. What medicine should I take?",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Healthcare Clinic RAG Assistant")
    parser.add_argument("--question", "-q", help="Ask a single question and exit")
    parser.add_argument(
        "--no-hyde", action="store_true",
        help="Use plain similarity search instead of HyDE",
    )
    args = parser.parse_args()

    settings = load_settings()
    if args.no_hyde:
        settings.use_hyde = False

    assistant = ClinicAssistant(settings)

    if args.question:
        print(f"\nPatient: {args.question}")
        print(f"Assistant: {assistant.ask(args.question)}")
        return

    print("\n" + "=" * 70)
    print("HEALTHCARE CLINIC ASSISTANT - DEMO RUN")
    print("=" * 70 + "\n")

    for q in DEMO_QUESTIONS:
        print(f"Patient: {q}")
        print(f"Assistant: {assistant.ask(q, thread_id='demo_patient')}")
        print("-" * 70)
        time.sleep(2)  # stay under Groq free-tier rate limits


if __name__ == "__main__":
    main()

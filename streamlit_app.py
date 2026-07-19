"""Streamlit chat interface for the Healthcare Clinic Assistant.

Run with:
    streamlit run streamlit_app.py
"""

import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from clinic_assistant import ClinicAssistant, load_settings

st.set_page_config(
    page_title="Healthcare Clinic Assistant",
    page_icon="🏥",
    layout="centered",
)

st.title("🏥 Healthcare Clinic Assistant")
st.caption(
    "Ask about appointments, doctor schedules, lab tests, fees, "
    "emergencies, and more — answers come only from clinic documents."
)


@st.cache_resource
def load_assistant(use_hyde: bool) -> ClinicAssistant:
    settings = load_settings()
    settings.use_hyde = use_hyde
    return ClinicAssistant(settings)


if "messages" not in st.session_state:
    st.session_state.messages = []

if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"streamlit_patient_{int(time.time())}"

with st.sidebar:
    st.header("About")
    st.write(
        "This assistant answers questions using clinic policy documents. "
        "It does **not** provide medical diagnosis or treatment advice."
    )

    st.divider()

    use_hyde = st.toggle(
        "HyDE retrieval",
        value=True,
        help=(
            "Hypothetical Document Embeddings: the LLM drafts a hypothetical "
            "policy excerpt for your question and searches with it, improving "
            "retrieval when your wording differs from the documents."
        ),
    )

    if st.button("🔄 New Conversation"):
        st.session_state.messages = []
        st.session_state.thread_id = f"streamlit_patient_{int(time.time())}"
        st.rerun()

    st.divider()

    st.subheader("Example Questions")
    st.markdown(
        "- How can I book an appointment?\n"
        "- What are the clinic timings?\n"
        "- How long should I fast before a blood test?\n"
        "- What should I do in an emergency?\n"
        "- How do I collect my lab reports?"
    )

assistant = load_assistant(use_hyde)

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

user_input = st.chat_input("Ask a question about the clinic...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Searching clinic documents..."):
            response = assistant.ask(
                question=user_input,
                thread_id=st.session_state.thread_id,
            )
        st.write(response)

    st.session_state.messages.append({"role": "assistant", "content": response})

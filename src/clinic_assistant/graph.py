"""LangGraph workflow: 6 nodes, 2 conditional edges, in-memory checkpointing.

    START -> receive_question -+-> (unsafe)    safety_node ----+
                               +-> (emergency) run_agent       |
                               +-> (normal)    run_agent       |
                                                   |           |
                              (found) save_memory <+           |
                          (not_found) fallback_node -> save_memory
                                                   |
                                       final_answer -> END
"""

import operator
from typing import Annotated

from typing_extensions import TypedDict

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from clinic_assistant import guardrails
from clinic_assistant.guardrails import FALLBACK_RESPONSE, NO_INFO_MARKER, SAFETY_RESPONSE


class ClinicState(TypedDict, total=False):
    question: str
    normalized_question: str
    is_unsafe: bool
    is_emergency: bool
    draft_answer: str
    info_found: bool
    final_answer: str
    history: Annotated[list[dict[str, str]], operator.add]


def build_graph(agent):
    """Compile the clinic workflow around a ready-made ReAct agent."""

    # NODE 1: normalize the question and run guardrail classification
    def receive_question(state: ClinicState) -> ClinicState:
        question = state.get("question", "").strip()
        flags = guardrails.classify(question)
        return {"normalized_question": question, **flags}

    # NODE 2: run the ReAct agent with conversation history
    def run_agent(state: ClinicState) -> ClinicState:
        messages = []
        for turn in state.get("history", []):
            messages.append(HumanMessage(content=turn["user"]))
            messages.append(AIMessage(content=turn["assistant"]))
        messages.append(HumanMessage(content=state["normalized_question"]))

        try:
            result = agent.invoke(
                {"messages": messages},
                config={"recursion_limit": 25},
            )
            all_msgs = result["messages"]
            answer = str(all_msgs[-1].content).strip()

            tool_msgs = [
                m for m in all_msgs
                if isinstance(m, ToolMessage)
                and getattr(m, "name", "") == "clinic_policy_search"
            ]
            tool_had_info = any(
                NO_INFO_MARKER not in str(m.content) for m in tool_msgs
            )
            info_found = (
                bool(tool_msgs)
                and tool_had_info
                and FALLBACK_RESPONSE.lower() not in answer.lower()
            )
            return {"draft_answer": answer, "info_found": info_found}

        except Exception as e:
            error_msg = str(e).lower()
            if "rate_limit" in error_msg or "429" in error_msg:
                return {
                    "draft_answer": "Rate limit reached. Please wait a moment and try again.",
                    "info_found": True,
                }
            return {"draft_answer": FALLBACK_RESPONSE, "info_found": False}

    # NODE 3: fixed response for medical-advice requests
    def safety_node(state: ClinicState) -> ClinicState:
        return {"draft_answer": SAFETY_RESPONSE, "info_found": True}

    # NODE 4: fixed response when documents have no answer
    def fallback_node(state: ClinicState) -> ClinicState:
        return {"draft_answer": FALLBACK_RESPONSE, "info_found": False}

    # NODE 5: append this turn to conversation history
    def save_memory(state: ClinicState) -> ClinicState:
        return {
            "history": [{
                "user": state["normalized_question"],
                "assistant": state["draft_answer"],
            }]
        }

    # NODE 6: promote the draft to the final answer
    def final_answer(state: ClinicState) -> ClinicState:
        return {"final_answer": state["draft_answer"]}

    def route_after_receive(state: ClinicState) -> str:
        if state.get("is_unsafe"):
            return "unsafe"
        if state.get("is_emergency"):
            return "emergency"
        return "continue"

    def route_after_agent(state: ClinicState) -> str:
        return "found" if state.get("info_found") else "not_found"

    wf = StateGraph(ClinicState)

    wf.add_node("receive_question", receive_question)
    wf.add_node("run_agent", run_agent)
    wf.add_node("safety_node", safety_node)
    wf.add_node("fallback_node", fallback_node)
    wf.add_node("save_memory", save_memory)
    wf.add_node("final_answer", final_answer)

    wf.add_edge(START, "receive_question")
    wf.add_conditional_edges("receive_question", route_after_receive, {
        "unsafe": "safety_node",
        "emergency": "run_agent",
        "continue": "run_agent",
    })
    wf.add_conditional_edges("run_agent", route_after_agent, {
        "found": "save_memory",
        "not_found": "fallback_node",
    })
    wf.add_edge("safety_node", "save_memory")
    wf.add_edge("fallback_node", "save_memory")
    wf.add_edge("save_memory", "final_answer")
    wf.add_edge("final_answer", END)

    return wf.compile(checkpointer=InMemorySaver())

"""LangGraph assembly: three agents, RAG, conditional routing, and human handoff."""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.calling_agent import calling_agent, route_after_calling
from app.agents.detail_agent import detail_agent, route_after_detail
from app.agents.rag_agent import rag_agent, route_after_rag
from app.agents.decision_agent import decision_agent, route_after_decision
from app.agents.state import AgentState


def human_handoff(state: AgentState) -> dict[str, Any]:
    reason = state.get("human_reason") or state.get("reason") or "Human review required."
    return {
        "human_review": True,
        "messages": list(state.get("messages", [])) + ["Human handoff: " + reason],
    }


def finalize(state: AgentState) -> dict[str, Any]:
    return {"messages": list(state.get("messages", [])) + ["Run complete."]}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("calling_agent", calling_agent)
    graph.add_node("detail_agent", detail_agent)
    graph.add_node("rag_agent", rag_agent)
    graph.add_node("decision_agent", decision_agent)
    graph.add_node("human_handoff", human_handoff)
    graph.add_node("finalize", finalize)

    graph.add_edge(START, "calling_agent")
    graph.add_conditional_edges(
        "calling_agent",
        route_after_calling,
        {
            "detail_agent": "detail_agent",
            "rag_agent": "rag_agent",
            "decision_agent": "decision_agent",
        },
    )
    graph.add_conditional_edges("detail_agent", route_after_detail, {"decision_agent": "decision_agent"})
    graph.add_conditional_edges("rag_agent", route_after_rag, {"decision_agent": "decision_agent"})
    graph.add_conditional_edges(
        "decision_agent",
        route_after_decision,
        {"human_handoff": "human_handoff", "finalize": "finalize"},
    )
    graph.add_edge("human_handoff", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile()

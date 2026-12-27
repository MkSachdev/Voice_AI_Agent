"""RAG agent: retrieve a self-written FAQ/price list and answer only from it."""
from __future__ import annotations

from typing import Any

from app.agents.models import get_faq_chain
from app.agents.state import AgentState
from app.rag.faq import format_faq_context, retrieve_faq


def rag_agent(state: AgentState) -> dict[str, Any]:
    question = "\n".join(
        str(event.get("value", "")) for event in state.get("call_events", []) if event.get("type") == "text"
    )
    documents = retrieve_faq(question)
    context = format_faq_context(documents)
    try:
        answer = get_faq_chain().invoke({"context": context, "question": question})
    except Exception as exc:
        answer = "I don't have that information in our FAQ or price list. I'll pass this to a human."
        answer += f" ({type(exc).__name__})"
    return {
        "rag_answer": answer,
        "rag_found": bool(documents),
        "messages": list(state.get("messages", [])) + [answer],
    }


def route_after_rag(state: AgentState) -> str:
    return "decision_agent"

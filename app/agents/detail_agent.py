"""Detail agent: LangChain structured extraction from free-text/speech replies."""
from __future__ import annotations

from typing import Any

from app.agents.models import get_extraction_chain
from app.agents.state import AgentState
from app.extraction import extract_details


def detail_agent(state: AgentState) -> dict[str, Any]:
    reply = "\n".join(
        str(event.get("value", "")) for event in state.get("call_events", []) if event.get("type") == "text"
    )
    try:
        extracted = get_extraction_chain().invoke({"reply": reply}).model_dump()
    except Exception as exc:  # keep the offline demo usable if a live model is misconfigured
        extracted = extract_details(reply)
        extracted["notes"] = (extracted.get("notes") or "") + f" Extraction fallback: {type(exc).__name__}."

    # Calling-agent safety flags must survive structured extraction.
    for flag in ("urgent", "cancel_requested", "reschedule_requested", "do_not_call"):
        extracted[flag] = bool(extracted.get(flag) or state.get(flag))

    missing = [
        label
        for label, key in (
            ("appliance problem", "appliance_problem"),
            ("address landmark", "landmark"),
            ("preferred time slot", "preferred_time_slot"),
        )
        if not extracted.get(key)
    ]
    messages = list(state.get("messages", []))
    if missing and not extracted.get("cancel_requested") and not extracted.get("urgent") and not extracted.get("do_not_call"):
        messages.append("Please share the missing details: " + ", ".join(missing) + ".")

    return {"extracted": extracted, "messages": messages}


def route_after_detail(state: AgentState) -> str:
    # The decision agent owns all scheduling, cancellation, conflict and handoff logic.
    return "decision_agent"

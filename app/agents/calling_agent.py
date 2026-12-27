"""Calling agent: IVR-style key handling and customer reply classification."""
from __future__ import annotations

from typing import Any

from app.extraction import is_cancel_request, is_do_not_call, is_faq_question, is_reschedule_request, is_urgent
from app.agents.state import AgentState


CALL_PROMPT = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."


def calling_agent(state: AgentState) -> dict[str, Any]:
    events = list(state.get("call_events", []))
    messages = list(state.get("messages", []))
    if not events:
        events.append({"type": "agent_prompt", "value": CALL_PROMPT})
        messages.append(CALL_PROMPT)

    needs_details = bool(state.get("needs_details", False))
    needs_decision = bool(state.get("needs_decision", False))
    faq_question = bool(state.get("faq_question", False))
    urgent = bool(state.get("urgent", False))
    cancel_requested = bool(state.get("cancel_requested", False))
    reschedule_requested = bool(state.get("reschedule_requested", False))
    invalid_key = bool(state.get("invalid_key", False))
    no_answer = bool(state.get("no_answer", False))
    do_not_call = bool(state.get("do_not_call", False))

    for item in state.get("inputs", []):
        kind = item.get("type")
        value = item.get("value")
        if kind == "no_answer":
            events.append({"type": "no_answer", "value": "No answer"})
            messages.append("No answer. The attempt has been saved; we will retry later.")
            no_answer = True
            needs_decision = True
            continue

        if kind == "key":
            key = str(value)
            events.append({"type": "key", "value": key})
            if key == "1":
                messages.append("Visit confirmed. Please share the appliance problem, address landmark, and preferred time slot.")
                needs_details = True
            elif key == "2":
                messages.append("Visit cancelled. The technician slot has been freed.")
                cancel_requested = True
                needs_decision = True
            elif key == "3":
                messages.append("Reschedule requested. Please share the appliance problem, address landmark, and preferred time slot.")
                reschedule_requested = True
                needs_details = True
            else:
                messages.append("That key is not valid. " + CALL_PROMPT)
                invalid_key = True
                needs_decision = True
            continue

        if kind == "text":
            text = str(value)
            events.append({"type": "text", "value": text})
            messages.append("Customer reply saved: " + text)
            urgent = urgent or is_urgent(text)
            do_not_call = do_not_call or is_do_not_call(text)
            cancel_requested = cancel_requested or is_cancel_request(text)
            reschedule_requested = reschedule_requested or is_reschedule_request(text)
            faq_question = faq_question or is_faq_question(text)
            if is_do_not_call(text):
                messages.append("Understood. We will not call you again.")
            if is_cancel_request(text):
                messages.append("Visit cancelled. The technician slot has been freed.")
            if is_urgent(text):
                messages.append("Please stop using the appliance and keep people away. I am requesting urgent human assistance.")
            # Ordinary free text is routed to the detail agent. Special intents
            # take precedence in the router below.
            if not (is_urgent(text) or is_do_not_call(text) or is_cancel_request(text) or is_faq_question(text)):
                needs_details = True
            continue

        events.append({"type": "unknown", "value": str(item)})
        invalid_key = True
        needs_decision = True

    # Safety and explicit customer requests override a previous confirmation.
    if urgent or do_not_call or cancel_requested or no_answer or invalid_key:
        needs_details = False
        faq_question = False
    if urgent or do_not_call or cancel_requested or no_answer or invalid_key:
        needs_decision = True

    return {
        "call_events": events,
        "messages": messages,
        "needs_details": needs_details,
        "needs_decision": needs_decision,
        "faq_question": faq_question,
        "urgent": urgent,
        "cancel_requested": cancel_requested,
        "reschedule_requested": reschedule_requested,
        "invalid_key": invalid_key,
        "no_answer": no_answer,
        "do_not_call": do_not_call,
    }


def route_after_calling(state: AgentState) -> str:
    if state.get("urgent") or state.get("do_not_call") or state.get("cancel_requested") or state.get("no_answer") or state.get("invalid_key"):
        return "decision_agent"
    if state.get("faq_question"):
        return "rag_agent"
    if state.get("needs_details"):
        return "detail_agent"
    return "decision_agent"

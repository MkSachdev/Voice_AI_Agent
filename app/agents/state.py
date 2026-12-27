"""Shared state for the LangGraph workflow."""
from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    case_id: str
    customer_id: str
    visit_id: str | None
    inputs: list[dict[str, Any]]
    call_events: list[dict[str, Any]]
    messages: list[str]
    extracted: dict[str, Any]
    rag_answer: str | None
    rag_found: bool
    decision: str
    reason: str
    human_review: bool
    schedule_updates: list[dict[str, Any]]
    final_schedule: list[dict[str, Any]]
    waiting_list: list[dict[str, Any]]
    technicians: list[dict[str, Any]]
    do_not_call: bool
    needs_details: bool
    needs_decision: bool
    faq_question: bool
    urgent: bool
    cancel_requested: bool
    reschedule_requested: bool
    invalid_key: bool
    no_answer: bool
    human_reason: str

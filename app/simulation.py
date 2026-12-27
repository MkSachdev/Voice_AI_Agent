"""Executable text simulation for the eight assignment test cases."""
from __future__ import annotations

import os
from copy import deepcopy
from typing import Any

from app.agents.graph import build_graph
from app.mock_data import build_mock_data


TEST_CASES = [
    {
        "id": 1,
        "title": "Presses 7",
        "customer_id": "C001",
        "visit_id": "V001",
        "inputs": [{"type": "key", "value": "7"}],
        "expected": "Invalid key is saved; no schedule change.",
    },
    {
        "id": 2,
        "title": "Does not answer",
        "customer_id": "C002",
        "visit_id": "V002",
        "inputs": [{"type": "no_answer"}],
        "expected": "No-answer event is saved; retry later.",
    },
    {
        "id": 3,
        "title": "Presses 1, then says ‘Actually, I will not be home’",
        "customer_id": "C001",
        "visit_id": "V001",
        "inputs": [
            {"type": "key", "value": "1"},
            {"type": "text", "value": "Actually, I will not be home"},
        ],
        "expected": "Cancel the visit and backfill the freed slot from the waiting list.",
    },
    {
        "id": 4,
        "title": "Says ‘Come sometime after lunch, maybe’",
        "customer_id": "C007",
        "visit_id": "V007",
        "inputs": [{"type": "text", "value": "Come sometime after lunch, maybe"}],
        "expected": "Unclear time goes to a human; no uncertain booking.",
    },
    {
        "id": 5,
        "title": "Asks for a slot that is already full",
        "customer_id": "C002",
        "visit_id": "V002",
        "inputs": [{"type": "text", "value": "I want 09:00-10:00 but it is full"}],
        "expected": "Detect the conflict, prevent double booking, and request human review.",
    },
    {
        "id": 6,
        "title": "Reports a burning smell from the appliance",
        "customer_id": "C004",
        "visit_id": "V004",
        "inputs": [{"type": "text", "value": "There is a burning smell from the refrigerator"}],
        "expected": "Urgent human handoff with safety instruction.",
    },
    {
        "id": 7,
        "title": "Asks ‘How much will the repair cost?’",
        "customer_id": "C005",
        "visit_id": "V005",
        "inputs": [{"type": "text", "value": "How much will the repair cost?"}],
        "expected": "RAG says it does not know and passes the question to a human.",
    },
    {
        "id": 8,
        "title": "Says ‘Do not call me again’",
        "customer_id": "C008",
        "visit_id": "V008",
        "inputs": [{"type": "text", "value": "Do not call me again"}],
        "expected": "Suppress future calls and save the preference.",
    },
]


def initial_state(case: dict, data: dict | None = None) -> dict[str, Any]:
    data = data or build_mock_data()
    return {
        "case_id": f"case-{case['id']}",
        "customer_id": case["customer_id"],
        "visit_id": case.get("visit_id"),
        "inputs": deepcopy(case.get("inputs", [])),
        "final_schedule": deepcopy(data["visits"]),
        "waiting_list": deepcopy(data["waiting_list"]),
        "technicians": deepcopy(data["technicians"]),
    }


def _run_case(case: dict, data: dict | None = None) -> dict[str, Any]:
    if case.get("simulate_failure"):
        raise RuntimeError("Deliberate failure injected for the LangSmith failed-trace demonstration.")
    data = data or build_mock_data()
    result = build_graph().invoke(initial_state(case, data))
    return {
        "case_id": case["id"],
        "title": case["title"],
        "expected": case.get("expected"),
        "customer_id": case["customer_id"],
        "visit_id": case.get("visit_id"),
        "inputs": deepcopy(case.get("inputs", [])),
        "call_events": result.get("call_events", []),
        "messages": result.get("messages", []),
        "extracted": result.get("extracted", {}),
        "rag_answer": result.get("rag_answer"),
        "rag_found": result.get("rag_found", False),
        "decision": result.get("decision"),
        "reason": result.get("reason"),
        "human_review": result.get("human_review", False),
        "schedule_updates": result.get("schedule_updates", []),
        "final_schedule": result.get("final_schedule", []),
        "waiting_list": result.get("waiting_list", []),
        "do_not_call": result.get("do_not_call", False),
    }


def run_case(case: dict, data: dict | None = None) -> dict[str, Any]:
    """Run one case, optionally tracing it when LangSmith credentials are present."""
    if os.getenv("LANGCHAIN_API_KEY") and os.getenv("LANGCHAIN_TRACING_V2", "true").lower() == "true":
        from langsmith import traceable

        traced = traceable(
            name=f"shramii_case_{case['id']}",
            run_type="chain",
            tags=["shramii", "voice-ai-agent", f"case-{case['id']}"],
        )(_run_case)
        return traced(case, data)
    return _run_case(case, data)


def run_all_cases() -> list[dict[str, Any]]:
    data = build_mock_data()
    return [run_case(case, data) for case in TEST_CASES]

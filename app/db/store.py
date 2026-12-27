"""In-memory persistence used by the no-credential demo.

The PostgreSQL and MongoDB adapters are in postgres.py and mongodb.py. This store makes
it easy to inspect every call event and decision without installing database servers.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class DemoStore:
    def __init__(self) -> None:
        self.call_responses: list[dict[str, Any]] = []
        self.transcripts: list[dict[str, Any]] = []
        self.decision_logs: list[dict[str, Any]] = []

    def save_run(self, result: dict[str, Any]) -> None:
        call_id = f"case-{result['case_id']}"
        for event in result.get("call_events", []):
            self.call_responses.append({
                "call_id": call_id,
                "visit_id": result.get("visit_id"),
                "customer_id": result.get("customer_id"),
                **event,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        transcript = {
            "call_id": call_id,
            "visit_id": result.get("visit_id"),
            "customer_id": result.get("customer_id"),
            "events": result.get("call_events", []),
            "extracted_json": result.get("extracted", {}),
            "rag_answer": result.get("rag_answer"),
            "decision": result.get("decision"),
            "reason": result.get("reason"),
            "human_review": result.get("human_review", False),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.transcripts.append(transcript)
        self.decision_logs.append({
            "call_id": call_id,
            "visit_id": result.get("visit_id"),
            "decision": result.get("decision"),
            "reason": result.get("reason"),
            "human_review": result.get("human_review", False),
            "schedule_updates": result.get("schedule_updates", []),
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    def human_cases(self) -> list[dict[str, Any]]:
        return [doc for doc in self.transcripts if doc.get("human_review")]

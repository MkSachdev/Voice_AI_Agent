"""MongoDB adapter for transcripts, extracted JSON, and agent decision logs."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

try:
    from pymongo import MongoClient
except ImportError:  # pragma: no cover
    MongoClient = None


class MongoRepository:
    def __init__(self, uri: str | None = None, database: str = "voice_ai_agent") -> None:
        self.uri = uri or os.getenv("MONGO_URL")
        self.client = None
        self.db = None
        if self.uri and MongoClient is not None:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=1500)
            self.client.admin.command("ping")
            self.db = self.client[database]

    @property
    def available(self) -> bool:
        return self.db is not None

    def save_run(self, result: dict[str, Any]) -> bool:
        if not self.available:
            return False
        now = datetime.now(timezone.utc)
        call_id = f"case-{result['case_id']}"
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
            "created_at": now,
        }
        self.db.call_transcripts.insert_one(transcript)
        self.db.extracted_json.insert_one({
            "call_id": call_id,
            "visit_id": result.get("visit_id"),
            "customer_id": result.get("customer_id"),
            "extracted_json": result.get("extracted", {}),
            "created_at": now,
        })
        self.db.agent_decision_logs.insert_one({
            "call_id": call_id,
            "visit_id": result.get("visit_id"),
            "decision": result.get("decision"),
            "reason": result.get("reason"),
            "human_review": result.get("human_review", False),
            "schedule_updates": result.get("schedule_updates", []),
            "created_at": now,
        })
        return True

    def human_cases(self) -> list[dict[str, Any]]:
        if not self.available:
            return []
        return list(self.db.call_transcripts.find({"human_review": True}).sort("created_at", -1))

    def close(self) -> None:
        if self.client is not None:
            self.client.close()

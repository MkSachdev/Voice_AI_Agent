#!/usr/bin/env python3
"""Run all eight cases and export demo artifacts.

Usage: python scripts/run_demo.py
Optional: set DATABASE_URL and/or MONGO_URL to persist to PostgreSQL/MongoDB.
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from app.db.store import DemoStore
from app.mock_data import build_mock_data
from app.simulation import TEST_CASES, run_case


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def main() -> None:
    data = build_mock_data()
    write_json(ROOT / "data" / "mock_data.json", data)
    store = DemoStore()
    results = []
    for case in TEST_CASES:
        result = run_case(case, data)
        results.append(result)
        store.save_run(result)
        print(f"Case {case['id']}: {result['decision']} | human_review={result['human_review']}")
        print(f"  {result['reason']}")

    write_json(ROOT / "data" / "demo_results.json", results)
    write_json(ROOT / "data" / "demo_store.json", {
        "call_responses": store.call_responses,
        "transcripts": store.transcripts,
        "decision_logs": store.decision_logs,
    })
    saved = next(doc for doc in store.transcripts if doc["call_id"] == "case-6")
    write_json(ROOT / "data" / "mongo_saved_document.json", saved)

    # Show the schedule produced by the cancellation/backfill scenario.
    case3 = next(result for result in results if result["case_id"] == 3)
    grouped = defaultdict(list)
    for row in case3["final_schedule"]:
        grouped[row["technician_id"]].append({
            "slot": row["slot"], "visit_id": row["visit_id"], "customer_id": row["customer_id"]
        })
    write_json(ROOT / "data" / "demo_schedule_by_technician.json", dict(grouped))

    lines = [
        "# Test-case results",
        "",
        f"Mock service date: **{data['service_date']}** (tomorrow in Asia/Kolkata). All phone numbers and customers are mock data.",
        "",
        "The offline demo uses a deterministic LangChain mock model. With `OPENAI_API_KEY`, the same LangChain prompts and parsers can use a live chat model.",
        "",
        "| Case | Customer behaviour | Agent decision | One-line reason | Human review |",
        "|---|---|---|---|---|",
    ]
    for result in results:
        behaviour = "; ".join(
            f"{event['type']}: {event.get('value', '')}" for event in result["inputs"]
        ) or result["title"]
        lines.append(
            f"| {result['case_id']} | {behaviour} | **{result['decision']}** | {result['reason']} | {'Yes' if result['human_review'] else 'No'} |"
        )
    lines += ["", "## Call events and messages", ""]
    for result in results:
        lines += [
            f"### Case {result['case_id']} — {result['title']}",
            "",
            "**Saved events:**",
            "",
        ]
        for event in result["call_events"]:
            lines.append(f"- `{event['type']}`: {event.get('value', '')}")
        lines += ["", "**Agent messages:**", ""]
        lines += [f"- {message}" for message in result["messages"]]
        if result.get("extracted"):
            lines += ["", "**Extracted JSON:**", "", "```json", json.dumps(result["extracted"], indent=2, ensure_ascii=False), "```"]
        if result.get("rag_answer"):
            lines += ["", f"**RAG answer:** {result['rag_answer']}"]
        if result["schedule_updates"]:
            lines += ["", "**Schedule updates:**", "", "```json", json.dumps(result["schedule_updates"], indent=2, ensure_ascii=False), "```"]
        lines.append("")
    (ROOT / "docs" / "test_case_results.md").write_text("\n".join(lines), encoding="utf-8")

    # Optional real database persistence. The no-credential demo remains usable.
    if os.getenv("DATABASE_URL"):
        try:
            from app.db.postgres import PostgresRepository

            pg = PostgresRepository()
            if pg.available:
                for result in results:
                    pg.save_run(result)
                write_json(ROOT / "data" / "postgres_tomorrow_schedule.json", pg.tomorrow_schedule())
                print("PostgreSQL persistence: saved")
            pg.close()
        except Exception as exc:
            print(f"PostgreSQL persistence skipped/failed: {type(exc).__name__}: {exc}")
    if os.getenv("MONGO_URL"):
        try:
            from app.db.mongodb import MongoRepository

            mongo = MongoRepository()
            if mongo.available:
                for result in results:
                    mongo.save_run(result)
                write_json(ROOT / "data" / "mongo_human_cases.json", mongo.human_cases(), )
                print("MongoDB persistence: saved")
            mongo.close()
        except Exception as exc:
            print(f"MongoDB persistence skipped/failed: {type(exc).__name__}: {exc}")

    print(f"\nWrote {len(results)} results to data/demo_results.json and docs/test_case_results.md")


if __name__ == "__main__":
    main()

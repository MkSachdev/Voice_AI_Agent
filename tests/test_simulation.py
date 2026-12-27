import json
import unittest
from pathlib import Path

from app.mock_data import build_mock_data
from app.rag.faq import format_faq_context, retrieve_faq
from app.simulation import TEST_CASES, run_case


ROOT = Path(__file__).resolve().parents[1]


class SimulationTests(unittest.TestCase):
    def test_required_decisions(self):
        expected = [
            "invalid_key", "retry_later", "cancelled_slot_filled", "unclear_details",
            "slot_conflict", "urgent_human_handoff", "human_review", "do_not_call",
        ]
        results = [run_case(case, build_mock_data()) for case in TEST_CASES]
        self.assertEqual([r["decision"] for r in results], expected)
        self.assertTrue(all(r["call_events"] for r in results))

    def test_backfill_does_not_duplicate_technician_slot(self):
        result = run_case(TEST_CASES[2], build_mock_data())
        rows = result["final_schedule"]
        keys = [(r["technician_id"], r["scheduled_date"], r["slot"]) for r in rows]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(result["schedule_updates"][0]["action"], "cancel")
        self.assertEqual(result["schedule_updates"][1]["action"], "backfill")

    def test_rag_known_and_unknown(self):
        known = retrieve_faq("What is the visit fee?")
        unknown = retrieve_faq("How much will the repair cost?")
        self.assertTrue(known)
        self.assertFalse(unknown)
        self.assertIn("No relevant", format_faq_context(unknown))

    def test_jsonl_examples(self):
        rows = [json.loads(line) for line in (ROOT / "data" / "fine_tuning.jsonl").read_text().splitlines()]
        self.assertEqual(len(rows), 10)
        self.assertTrue(all("input" in row and "output" in row for row in rows))

    def test_normal_confirmation_is_not_a_slot_conflict(self):
        case = {
            "id": 99,
            "title": "normal confirmation",
            "customer_id": "C001",
            "visit_id": "V001",
            "inputs": [
                {"type": "key", "value": "1"},
                {"type": "text", "value": "AC is not cooling, near main gate, 09:00-10:00"},
            ],
        }
        result = run_case(case, build_mock_data())
        self.assertEqual(result["decision"], "confirmed")
        self.assertEqual(result["schedule_updates"][0]["action"], "confirm")


if __name__ == "__main__":
    unittest.main()

"""PostgreSQL adapter for structured booking and call-response data."""
from __future__ import annotations

import json
import os
from typing import Any

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:  # pragma: no cover - only used when optional dependencies are absent
    psycopg2 = None
    RealDictCursor = None


class PostgresRepository:
    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn or os.getenv("DATABASE_URL")
        self.conn = None
        if self.dsn and psycopg2 is not None:
            self.conn = psycopg2.connect(self.dsn)

    @property
    def available(self) -> bool:
        return self.conn is not None

    def save_run(self, result: dict[str, Any]) -> bool:
        """Persist events and apply schedule updates in one transaction.

        The unique indexes in postgres_schema.sql are the final guard against two
        active bookings for the same technician/date/slot. A violation rolls back
        the whole transaction instead of silently double-booking.
        """
        if not self.available:
            return False
        call_id = f"case-{result['case_id']}"
        try:
            with self.conn.cursor() as cur:
                for event in result.get("call_events", []):
                    cur.execute(
                        """INSERT INTO call_responses
                           (call_id, visit_id, customer_id, event_type, response_text)
                           VALUES (%s, %s, %s, %s, %s)""",
                        (
                            call_id,
                            result.get("visit_id"),
                            result.get("customer_id"),
                            event.get("type"),
                            json.dumps(event.get("value"), ensure_ascii=False) if isinstance(event.get("value"), (dict, list)) else str(event.get("value", "")),
                        ),
                    )
                for update in result.get("schedule_updates", []):
                    action = update.get("action")
                    if action == "cancel":
                        cur.execute("UPDATE visits SET status = 'cancelled' WHERE visit_id = %s", (update["visit_id"],))
                        cur.execute("DELETE FROM final_schedule WHERE visit_id = %s", (update["visit_id"],))
                    elif action == "backfill":
                        cur.execute(
                            """INSERT INTO visits
                               (visit_id, customer_id, technician_id, scheduled_date, slot, appliance, status, source_waitlist_id)
                               VALUES (%s, %s, %s, %s, %s, %s, 'booked', %s)
                               ON CONFLICT (visit_id) DO NOTHING""",
                            (
                                update["visit_id"], update["customer_id"], update["technician_id"],
                                update["scheduled_date"], update["slot"], update.get("appliance"),
                                update["waitlist_id"],
                            ),
                        )
                        cur.execute(
                            "UPDATE waiting_list SET status = 'scheduled', assigned_visit_id = %s WHERE waitlist_id = %s",
                            (update["visit_id"], update["waitlist_id"]),
                        )
                        cur.execute(
                            """INSERT INTO final_schedule
                               (visit_id, customer_id, technician_id, scheduled_date, slot, status, reason)
                               VALUES (%s, %s, %s, %s, %s, 'booked', %s)""",
                            (
                                update["visit_id"], update["customer_id"], update["technician_id"],
                                update["scheduled_date"], update["slot"],
                                f"Backfilled from {update['waitlist_id']}",
                            ),
                        )
                    elif action == "confirm":
                        cur.execute(
                            "UPDATE visits SET status = 'confirmed' WHERE visit_id = %s",
                            (update["visit_id"],),
                        )
                        cur.execute(
                            "UPDATE final_schedule SET status = 'confirmed' WHERE visit_id = %s",
                            (update["visit_id"],),
                        )
                    elif action == "reschedule":
                        cur.execute(
                            "UPDATE visits SET slot = %s, status = 'rescheduled' WHERE visit_id = %s",
                            (update["slot"], update["visit_id"]),
                        )
                        cur.execute(
                            "UPDATE final_schedule SET slot = %s, status = 'rescheduled' WHERE visit_id = %s",
                            (update["slot"], update["visit_id"]),
                        )
                if result.get("do_not_call"):
                    cur.execute("UPDATE customers SET do_not_call = TRUE WHERE customer_id = %s", (result.get("customer_id"),))
            self.conn.commit()
            return True
        except Exception:
            self.conn.rollback()
            raise

    def tomorrow_schedule(self) -> list[dict[str, Any]]:
        if not self.available:
            return []
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """SELECT t.technician_id, t.name AS technician, f.scheduled_date, f.slot,
                          f.visit_id, c.name AS customer, f.status
                   FROM final_schedule f
                   JOIN technicians t ON t.technician_id = f.technician_id
                   JOIN customers c ON c.customer_id = f.customer_id
                   WHERE f.scheduled_date = CURRENT_DATE + 1
                   ORDER BY t.technician_id, f.slot"""
            )
            return [dict(row) for row in cur.fetchall()]

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()

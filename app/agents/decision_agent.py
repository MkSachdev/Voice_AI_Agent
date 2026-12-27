"""Decision agent: schedule changes, waiting-list backfill, and human routing."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.agents.state import AgentState
from app.mock_data import SLOTS


class SlotConflictError(Exception):
    pass


def _active(row: dict) -> bool:
    return row.get("status") not in {"cancelled", "cancelled_by_customer"}


def _find_visit(schedule: list[dict], visit_id: str | None) -> dict | None:
    return next((row for row in schedule if row.get("visit_id") == visit_id), None)


def _slot_taken(schedule: list[dict], technician_id: str, date: str, slot: str, exclude_visit_id: str | None = None) -> bool:
    return any(
        _active(row)
        and row.get("technician_id") == technician_id
        and row.get("scheduled_date") == date
        and row.get("slot") == slot
        and row.get("visit_id") != exclude_visit_id
        for row in schedule
    )


def _next_visit_id(schedule: list[dict]) -> str:
    numbers = []
    for row in schedule:
        visit_id = str(row.get("visit_id", ""))
        if visit_id.startswith("V") and visit_id[1:].isdigit():
            numbers.append(int(visit_id[1:]))
    return f"V{max(numbers or [100]) + 1:03d}"


def _fill_freed_slot(
    schedule: list[dict], waiting_list: list[dict], freed: dict, updates: list[dict]
) -> dict | None:
    """Backfill a freed technician slot without ever creating a duplicate booking."""
    candidates = [
        item for item in waiting_list
        if item.get("status") == "waiting" and item.get("preferred_slot") == freed.get("slot")
    ]
    if not candidates:
        candidates = [item for item in waiting_list if item.get("status") == "waiting"]
    for item in candidates:
        if _slot_taken(schedule, freed["technician_id"], freed["scheduled_date"], freed["slot"]):
            return None
        new_visit = {
            "visit_id": _next_visit_id(schedule),
            "customer_id": item["customer_id"],
            "technician_id": freed["technician_id"],
            "scheduled_date": freed["scheduled_date"],
            "slot": freed["slot"],
            "appliance": item.get("appliance"),
            "status": "booked",
            "source_waitlist_id": item["waitlist_id"],
        }
        schedule.append(new_visit)
        item["status"] = "scheduled"
        item["assigned_visit_id"] = new_visit["visit_id"]
        updates.append({
            "action": "backfill",
            "waitlist_id": item["waitlist_id"],
            "customer_id": item["customer_id"],
            "visit_id": new_visit["visit_id"],
            "technician_id": freed["technician_id"],
            "scheduled_date": freed["scheduled_date"],
            "slot": freed["slot"],
            "appliance": new_visit.get("appliance"),
        })
        return new_visit
    return None


def decision_agent(state: AgentState) -> dict[str, Any]:
    schedule = deepcopy(state.get("final_schedule", []))
    waiting_list = deepcopy(state.get("waiting_list", []))
    updates: list[dict[str, Any]] = []
    extracted = state.get("extracted", {}) or {}
    human_review = False
    decision = "no_change"
    reason = "No scheduling change required."

    # A retrieved answer is allowed to finish without changing the schedule.
    if state.get("faq_question"):
        if state.get("rag_found") and state.get("rag_answer"):
            decision = "faq_answered"
            reason = "Answered from the retrieved FAQ/price list; no schedule change."
        else:
            human_review = True
            decision = "human_review"
            reason = "The question is not covered by the FAQ/price list; human follow-up required."
        return {
            "decision": decision,
            "reason": reason,
            "human_reason": reason if human_review else "",
            "human_review": human_review,
            "final_schedule": schedule,
            "waiting_list": waiting_list,
            "schedule_updates": updates,
        }

    if state.get("do_not_call") or extracted.get("do_not_call"):
        decision = "do_not_call"
        reason = "Customer asked not to be called again; future calls suppressed."
    elif state.get("urgent") or extracted.get("urgent"):
        human_review = True
        decision = "urgent_human_handoff"
        reason = "Burning smell or fire risk requires urgent human assistance; stop using the appliance."
    elif state.get("no_answer"):
        decision = "retry_later"
        reason = "No answer; the attempt was saved and a retry is recommended."
    elif state.get("invalid_key"):
        decision = "invalid_key"
        reason = "Invalid key saved; the customer was asked to choose 1, 2, or 3."
    elif state.get("cancel_requested") or extracted.get("cancel_requested"):
        visit = _find_visit(schedule, state.get("visit_id"))
        if visit is None:
            human_review = True
            decision = "human_review"
            reason = "Cancellation could not be matched to a visit; human review required."
        else:
            schedule = [row for row in schedule if row.get("visit_id") != visit["visit_id"]]
            updates.append({"action": "cancel", "visit_id": visit["visit_id"], "technician_id": visit["technician_id"], "slot": visit["slot"]})
            backfill = _fill_freed_slot(schedule, waiting_list, visit, updates)
            decision = "cancelled_slot_filled" if backfill else "cancelled_slot_open"
            if backfill:
                reason = f"Visit {visit['visit_id']} cancelled; {backfill['source_waitlist_id']} filled {visit['technician_id']} {visit['slot']}."
            else:
                reason = f"Visit {visit['visit_id']} cancelled; no matching waiting-list customer was available."
    else:
        visit = _find_visit(schedule, state.get("visit_id"))
        preferred_slot = extracted.get("preferred_time_slot")
        is_reschedule = bool(
            visit and (
                state.get("reschedule_requested")
                or extracted.get("reschedule_requested")
                or (preferred_slot in SLOTS and preferred_slot != visit.get("slot"))
            )
        )
        requested_slot = extracted.get("requested_slot")
        # A time mentioned while confirming is not automatically a request for
        # another slot. Explicit 'full' notes or reschedule intent are conflicts.
        explicit_slot_request = bool(extracted.get("notes") or is_reschedule)
        if requested_slot and explicit_slot_request and any(_active(row) and row.get("slot") == requested_slot for row in schedule):
            human_review = True
            decision = "slot_conflict"
            reason = f"Requested slot {requested_slot} is already full; no double booking, human review required."
        elif extracted.get("unclear"):
            human_review = True
            decision = "unclear_details"
            reason = "Preferred time or details are unclear; human confirmation required."
        else:
            missing = [
                label for label, key in (
                    ("appliance problem", "appliance_problem"),
                    ("address landmark", "landmark"),
                    ("preferred time slot", "preferred_time_slot"),
                ) if not extracted.get(key)
            ]
            if is_reschedule and preferred_slot and preferred_slot not in SLOTS:
                human_review = True
                decision = "unclear_details"
                reason = f"Preferred slot {preferred_slot} is not a valid bookable slot; human review required."
            elif missing:
                decision = "details_requested"
                reason = "Missing " + ", ".join(missing) + "; follow-up question sent."
            elif is_reschedule:
                if _slot_taken(schedule, visit["technician_id"], visit["scheduled_date"], preferred_slot, visit["visit_id"]):
                    human_review = True
                    decision = "slot_conflict"
                    reason = f"Requested reschedule slot {preferred_slot} is full; no double booking."
                else:
                    for row in schedule:
                        if row.get("visit_id") == visit["visit_id"]:
                            row["slot"] = preferred_slot
                            row["status"] = "rescheduled"
                    updates.append({"action": "reschedule", "visit_id": visit["visit_id"], "technician_id": visit["technician_id"], "slot": preferred_slot})
                    decision = "rescheduled"
                    reason = f"Visit {visit['visit_id']} moved to {preferred_slot}; slot availability checked."
            elif visit is None:
                human_review = True
                decision = "human_review"
                reason = "The visit could not be matched; human review required."
            else:
                for row in schedule:
                    if row.get("visit_id") == visit["visit_id"]:
                        row["status"] = "confirmed"
                updates.append({"action": "confirm", "visit_id": visit["visit_id"], "technician_id": visit["technician_id"], "slot": visit["slot"]})
                decision = "confirmed"
                reason = f"Details collected; visit {visit['visit_id']} confirmed for {visit['slot']}."

    return {
        "decision": decision,
        "reason": reason,
        "human_reason": reason if human_review else "",
        "human_review": human_review,
        "final_schedule": schedule,
        "waiting_list": waiting_list,
        "schedule_updates": updates,
        "do_not_call": bool(state.get("do_not_call") or extracted.get("do_not_call")),
    }


def route_after_decision(state: AgentState) -> str:
    return "human_handoff" if state.get("human_review") else "finalize"

# Integration design — one page

## Goal
Plug the voice agent into an existing booking platform without giving the agent direct write access to production schedules. The agent proposes an action; the booking service validates it, writes it transactionally, and emits webhooks.

```mermaid
flowchart LR
  Telephony[Voice / IVR] --> Agent[LangGraph agent]
  Agent --> Booking[Booking platform API]
  Booking --> PG[(PostgreSQL<br/>bookings + schedule)]
  Agent --> Mongo[(MongoDB<br/>transcripts + decisions)]
  Booking -->|webhooks| Ops[Operations / human queue]
  Agent -->|urgent or unknown| Ops
```

## APIs and webhooks

| Platform capability | Contract |
|---|---|
| `GET /technicians/availability?date=...` | Return free technician/date/slot combinations. |
| `POST /visits/{id}/confirm` | Validate details and mark a visit confirmed. |
| `POST /visits/{id}/cancel` | Cancel atomically and release the slot. |
| `POST /visits/{id}/reschedule` | Validate the requested slot before updating. |
| `POST /waiting-list/backfill` | Fill a released slot; return the new visit or `no_match`. |
| `POST /human-review` | Create an auditable review task with the one-line reason. |

Emit signed webhooks `visit.confirmed`, `visit.cancelled`, `visit.rescheduled`, `schedule.updated`, `call.completed`, and `human.review_required`. Include an `event_id` for idempotency, retry with exponential backoff, and require a signature check at the receiver.

## Data placement

- **PostgreSQL:** `customers`, `visits`, `technicians`, `waiting_list`, `call_responses`, and `final_schedule` because they are relational booking records with foreign keys and transactions.
- **MongoDB:** `call_transcripts`, `extracted_json`, and `agent_decision_logs` because they are variable-shaped, append-only audit documents.
- A unique active `(technician_id, scheduled_date, slot)` constraint plus a transaction prevents double booking. A cancellation releases the slot before backfill.

## Failure handling

| Failure | Handling |
|---|---|
| No answer / wrong key | Save the event; retry later or repeat the IVR prompt. |
| Telephony timeout | Retry idempotently; never repeat a confirmed booking. |
| Model timeout / malformed JSON | Use validated fallback or send to human review. |
| RAG miss | Say the answer is unavailable and create a human task; never guess a price. |
| Database unique violation | Roll back the whole update and report a slot conflict. |
| Webhook failure | Retry with the same event ID; operations reconciles failed events. |
| Burning smell / fire risk | Immediate human handoff and safety instruction; do not dispatch automatically. |
| Do-not-call request | Persist suppression and exclude the number from future calls. |

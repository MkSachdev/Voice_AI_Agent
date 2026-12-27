# Voice AI Agent

A voice-agent simulation for a home-appliance repair service. It confirms tomorrow's visits, collects appliance, address-landmark, and preferred-time details in English or Hindi, answers questions from a small FAQ/price list, and decides the next scheduling action.

The demo uses mock customers and phone numbers. It is a text simulation and does not place real calls.

## Features

- **LangGraph workflow:** calling, detail extraction, RAG, decision-making, and human handoff.
- **LangChain + Pydantic:** prompts, model calls, and structured JSON output.
- **RAG:** retrieval from a self-written FAQ and price list, with a safe fallback when information is unavailable.
- **Scheduling logic:** cancellation, rescheduling, waiting-list backfill, and double-booking prevention.
- **PostgreSQL + MongoDB:** relational scheduling data plus transcripts, extracted JSON, and decision logs.
- **Scenario testing:** eight customer scenarios with saved events, decisions, and reasons.
- **Bilingual examples:** ten English/Hindi-to-JSON examples in `data/fine_tuning.jsonl`.
- **Optional observability:** LangSmith tracing helpers for successful and intentionally failed runs.

## Architecture

```text
Customer key / text / speech
              |
              v
       Calling agent
              |
      +-------+--------+---------------------------+
      |                |                           |
      v                v                           v
 Detail agent       RAG agent                  Decision agent
 (structured JSON)  (FAQ retrieval)            (schedule / route)
      |                |                           |
      +-------+--------+-----------+---------------+
              |                         |
              v                         v
      Final schedule + audit logs   Human handoff
```

The calling prompt is:

> Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.

Every key press, text reply, no-answer event, and invalid key is saved in `call_events`. The detail agent converts free text into a JSON object with fields for the appliance problem, landmark, preferred slot, cancellation/rescheduling flags, urgency, and do-not-call preference.

The decision agent provides a one-line reason for every choice. Unclear details, slot conflicts, unknown FAQ answers, and urgent safety cases route to a human handoff.

## Quick start

Run these commands from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run_demo.py
python -m unittest discover -v
```

The demo writes results to:

- `data/demo_results.json`
- `data/demo_store.json`
- `data/demo_schedule_by_technician.json`
- `data/mongo_saved_document.json`
- `docs/test_case_results.md`

### Offline model

The included deterministic mock chat model lets the project run without API keys. Set `OPENAI_API_KEY` to use a live LangChain chat model with the same prompts and structured-output parser. No model training is performed.

## Databases

| Data | Database | Why |
|---|---|---|
| Customers, technicians, visits | PostgreSQL | Relational records, foreign keys, and transactional updates |
| Waiting list and final schedule | PostgreSQL | Atomic scheduling changes and uniqueness constraints |
| Call responses | PostgreSQL | Queryable operational events linked to visits and customers |
| Transcripts and extracted JSON | MongoDB | Nested, variable-shaped documents |
| Agent decision logs | MongoDB | Append-only audit records with reasons and updates |

Double-booking protection uses three layers:

1. Availability checks in the decision agent.
2. A partial unique index for active technician/date/slot combinations in `visits`.
3. A unique constraint on `final_schedule`, with updates performed in a transaction.

The schema, seed data, and example queries are in `sql/`. MongoDB audit queries are in `mongo/`.

For optional live database persistence, start the containers with `docker compose up -d`, configure `DATABASE_URL` and `MONGO_URL`, apply the SQL files, and rerun the demo.

## Scenario tests

| Scenario | Behavior | Decision |
|---|---|---|
| Invalid key `7` | Save the key and reprompt | `invalid_key` |
| No answer | Save the attempt and retry later | `retry_later` |
| Confirm, then “I will not be home” | Cancel and backfill the freed slot | `cancelled_slot_filled` |
| “Come sometime after lunch, maybe” | Route unclear timing to a human | `unclear_details` |
| Requested slot is full | Prevent double booking and request review | `slot_conflict` |
| Burning smell | Urgent safety handoff | `urgent_human_handoff` |
| Unknown repair-cost question | RAG says it does not know and requests review | `human_review` |
| “Do not call me again” | Suppress future calls | `do_not_call` |

The generated report is available at [`docs/test_case_results.md`](docs/test_case_results.md).

## Documentation

- [Flow diagram](docs/flow_diagram.svg)
- [Integration design](docs/integration_design.md)
- [Scenario test results](docs/test_case_results.md)
- [Bilingual JSON examples](data/fine_tuning.jsonl)

## Project structure

```text
app/agents/    LangGraph nodes, state, prompts, and model adapters
app/rag/       FAQ/price-list retriever
app/db/        In-memory, PostgreSQL, and MongoDB persistence
app/simulation.py  Scenario runner and tracing support
data/          JSONL examples and generated demo artifacts
docs/          Diagrams, test report, and integration design
sql/           PostgreSQL schema, seed data, and queries
mongo/         MongoDB audit queries
scripts/       Demo and tracing helpers
tests/         Automated tests
```

## Limitations

This is a text simulation with mock data, not a production telephony integration. The integration design describes the APIs, webhooks, and failure handling needed for a production deployment.

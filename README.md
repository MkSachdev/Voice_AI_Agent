# Voice AI Agent

A voice-agent simulation for a home-appliance repair service. It confirms tomorrow's visits, collects appliance problem, address-landmark, and preferred-time-slot details in English or Hindi, answers questions from a small FAQ/price list, and decides the next scheduling action.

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
  +-------+--------+----------------------+
  |               |                      |
  v               v                      v
Detail agent     RAG agent           Decision agent
(structured JSON)(FAQ retrieval)      (schedule / route)
  |               |                      |
  +-------+-------+-----------+----------+
          |                       |
          v                       v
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

For optional database or LangSmith configuration, create `.env` from `.env.example` and edit it locally. Do not commit `.env`.

The demo writes results to:

- `data/mock_data.json`
- `data/demo_results.json`
- `data/demo_store.json`
- `data/demo_schedule_by_technician.json`
- `data/mongo_saved_document.json`
- `docs/test_case_results.md`

With live database persistence enabled, it also writes:

- `data/postgres_tomorrow_schedule.json`
- `data/mongo_human_cases.json`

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

### Optional live database demo

Start the containers:

```bash
docker compose up -d
```

Create `.env` from `.env.example` if needed and set these local values:

```dotenv
DATABASE_URL=postgresql://voice_ai_agent:voice_ai_agent@localhost:5432/voice_ai_agent
MONGO_URL=mongodb://localhost:27017
```

On a fresh local database, load the schema and seed data:

```bash
docker compose exec -T postgres psql -U voice_ai_agent -d voice_ai_agent -f - < sql/postgres_schema.sql
docker compose exec -T postgres psql -U voice_ai_agent -d voice_ai_agent -f - < sql/postgres_seed.sql
python scripts/run_demo.py
```

Run the evidence queries:

```bash
docker compose exec -T postgres psql -U voice_ai_agent -d voice_ai_agent -f - < sql/queries.sql
docker compose exec -T mongo mongosh --quiet "mongodb://localhost:27017/voice_ai_agent" < mongo/mongodb_queries.js
```

Use a fresh local database when repeating the seed and demo from scratch.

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

The generated report is available at [Scenario test results](docs/test_case_results.md).

## LangSmith tracing

With LangSmith credentials configured in the local `.env`, run:

```bash
python scripts/trace_demo.py
```

The script creates:

- A successful trace for case 3.
- An intentional failed trace for the failure-handling demonstration.

Set any required LangSmith endpoint variables to match your account region. Do not commit your API keys.

## Verification evidence

- PostgreSQL schedule-by-technician query returned 10 rows.
- Duplicate active technician-slot audit returned 0 rows.
- MongoDB contains a saved case-6 transcript and case-4 extracted JSON.
- MongoDB human-review queries returned cases 4, 5, 6, and 7.

## Documentation

- [Flow diagram](docs/flow_diagram.svg)
- [Integration design](docs/integration_design.md)
- [Scenario test results](docs/test_case_results.md)
- [Bilingual JSON examples](data/fine_tuning.jsonl)
- [PostgreSQL query results](docs/postgres_query_results.txt)
- [MongoDB query results](docs/mongo_query_results.txt)
- [Successful LangSmith trace](docs/langsmith_successful_case_3.json)
- [Intentional failed LangSmith trace](docs/langsmith_intentional_failed_trace.json)

## Project structure

```text
app/agents/       LangGraph nodes, state, prompts, and model adapters
app/rag/          FAQ/price-list retriever
app/db/           In-memory, PostgreSQL, and MongoDB persistence
app/simulation.py Scenario runner and tracing support
data/             JSONL examples and generated demo artifacts
docs/             Diagrams, test report, query results, and trace evidence
sql/              PostgreSQL schema, seed data, and queries
mongo/            MongoDB audit queries
scripts/          Demo and tracing helpers
tests/            Automated tests
```

## Limitations

This is a text simulation with mock data, not a production telephony integration. No real calls are placed and no model training is performed. The integration design describes the APIs, webhooks, database tables, and failure handling needed for a production deployment.
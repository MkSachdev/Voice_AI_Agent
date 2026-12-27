# Voice AI Agent — flow diagram

```mermaid
flowchart TD
    A[Customer: key press, text, or speech] --> B[Calling agent]
    B -->|1 confirm / 3 reschedule / free text| C[Detail agent<br/>LangChain + Pydantic JSON]
    B -->|FAQ or price question| D[RAG agent<br/>FAQ + price-list retrieval]
    B -->|invalid key / no answer / cancel / urgent / do-not-call| E[Decision agent]
    C --> E
    D --> E
    E -->|clear schedule change| F[Update PostgreSQL<br/>visit + final_schedule]
    F --> G[Fill freed slot from waiting list<br/>unique technician-slot check]
    G --> H[Final schedule + MongoDB logs]
    E -->|unclear / conflict / unknown FAQ / urgent| I[Human handoff]
    I --> J[Human review queue + audit log]
    E -->|no answer / invalid key / do-not-call| K[Save response and suppression/retry state]
    K --> H
    B -. exact IVR prompt .-> L[Press 1 to confirm tomorrow's visit,<br/>2 to cancel, 3 to reschedule]
```

**State passed between nodes:** call events, extracted JSON, RAG answer, schedule updates, final schedule, decision, one-line reason, and `human_review` flag.

**Safety rules:** no slot is booked twice; urgent safety cases and unknown answers go to a human; do-not-call suppresses future calls; every response, including no answer and wrong keys, is saved.

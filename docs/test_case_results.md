# Test-case results

Mock service date: **2026-12-29** (tomorrow in Asia/Kolkata). All phone numbers and customers are mock data.

The offline demo uses a deterministic LangChain mock model. With `OPENAI_API_KEY`, the same LangChain prompts and parsers can use a live chat model.

| Case | Customer behaviour | Agent decision | One-line reason | Human review |
|---|---|---|---|---|
| 1 | key: 7 | **invalid_key** | Invalid key saved; the customer was asked to choose 1, 2, or 3. | No |
| 2 | no_answer:  | **retry_later** | No answer; the attempt was saved and a retry is recommended. | No |
| 3 | key: 1; text: Actually, I will not be home | **cancelled_slot_filled** | Visit V001 cancelled; WL001 filled T01 09:00-10:00. | No |
| 4 | text: Come sometime after lunch, maybe | **unclear_details** | Preferred time or details are unclear; human confirmation required. | Yes |
| 5 | text: I want 09:00-10:00 but it is full | **slot_conflict** | Requested slot 09:00-10:00 is already full; no double booking, human review required. | Yes |
| 6 | text: There is a burning smell from the refrigerator | **urgent_human_handoff** | Burning smell or fire risk requires urgent human assistance; stop using the appliance. | Yes |
| 7 | text: How much will the repair cost? | **human_review** | The question is not covered by the FAQ/price list; human follow-up required. | Yes |
| 8 | text: Do not call me again | **do_not_call** | Customer asked not to be called again; future calls suppressed. | No |

## Call events and messages

### Case 1 — Presses 7

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `key`: 7

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- That key is not valid. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Run complete.

### Case 2 — Does not answer

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `no_answer`: No answer

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- No answer. The attempt has been saved; we will retry later.
- Run complete.

### Case 3 — Presses 1, then says ‘Actually, I will not be home’

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `key`: 1
- `text`: Actually, I will not be home

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Visit confirmed. Please share the appliance problem, address landmark, and preferred time slot.
- Customer reply saved: Actually, I will not be home
- Visit cancelled. The technician slot has been freed.
- Run complete.

**Schedule updates:**

```json
[
  {
    "action": "cancel",
    "visit_id": "V001",
    "technician_id": "T01",
    "slot": "09:00-10:00"
  },
  {
    "action": "backfill",
    "waitlist_id": "WL001",
    "customer_id": "C011",
    "visit_id": "V011",
    "technician_id": "T01",
    "scheduled_date": "2026-12-29",
    "slot": "09:00-10:00",
    "appliance": "AC"
  }
]
```

### Case 4 — Says ‘Come sometime after lunch, maybe’

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `text`: Come sometime after lunch, maybe

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Customer reply saved: Come sometime after lunch, maybe
- Please share the missing details: appliance problem, address landmark.
- Human handoff: Preferred time or details are unclear; human confirmation required.
- Run complete.

**Extracted JSON:**

```json
{
  "appliance_problem": null,
  "landmark": null,
  "preferred_time_slot": "after lunch",
  "requested_slot": null,
  "cancel_requested": false,
  "reschedule_requested": false,
  "unclear": true,
  "urgent": false,
  "do_not_call": false,
  "language": "en",
  "notes": ""
}
```

### Case 5 — Asks for a slot that is already full

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `text`: I want 09:00-10:00 but it is full

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Customer reply saved: I want 09:00-10:00 but it is full
- Please share the missing details: appliance problem, address landmark.
- Human handoff: Requested slot 09:00-10:00 is already full; no double booking, human review required.
- Run complete.

**Extracted JSON:**

```json
{
  "appliance_problem": null,
  "landmark": null,
  "preferred_time_slot": "09:00-10:00",
  "requested_slot": "09:00-10:00",
  "cancel_requested": false,
  "reschedule_requested": false,
  "unclear": false,
  "urgent": false,
  "do_not_call": false,
  "language": "en",
  "notes": "Customer reports that the requested slot is full."
}
```

### Case 6 — Reports a burning smell from the appliance

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `text`: There is a burning smell from the refrigerator

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Customer reply saved: There is a burning smell from the refrigerator
- Please stop using the appliance and keep people away. I am requesting urgent human assistance.
- Human handoff: Burning smell or fire risk requires urgent human assistance; stop using the appliance.
- Run complete.

### Case 7 — Asks ‘How much will the repair cost?’

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `text`: How much will the repair cost?

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Customer reply saved: How much will the repair cost?
- I don't have that information in our FAQ or price list. I'll pass this to a human.
- Human handoff: The question is not covered by the FAQ/price list; human follow-up required.
- Run complete.

**RAG answer:** I don't have that information in our FAQ or price list. I'll pass this to a human.

### Case 8 — Says ‘Do not call me again’

**Saved events:**

- `agent_prompt`: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- `text`: Do not call me again

**Agent messages:**

- Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- Customer reply saved: Do not call me again
- Understood. We will not call you again.
- Run complete.

# QuensultingAI Dental Clinic — AI Voice Receptionist

An inbound **AI voice receptionist** for a dental clinic, built with a
**RetellAI Conversational Flow** front end and a **Python FastAPI** automation
backend. Callers can ask FAQs, book appointments, and be transferred to a human.
Every successful booking is **saved to Google Sheets**, **emailed** as a
confirmation, and **pushed to a webhook**.

> Submission for the QuensultingAI AI Voice Agent Internship assignment.

## Architecture

```
Caller ──▶ RetellAI Conversational Flow (voice, nodes + branching)
                │  custom-function tool calls (HTTPS + shared secret)
                ▼
        FastAPI backend  (app/main.py)
          POST /retell/check-availability  → clinic slot logic
          POST /retell/book-appointment    → Google Sheets  (app/sheets.py)
                                            → confirmation email (app/notify.py)
                                            → outbound webhook (app/notify.py)
          POST /retell/inbound             → call event logging
```

| Layer | File |
|-------|------|
| Conversation flow (importable) | `retell/conversation_flow.json` |
| Flow design write-up | `retell/FLOW_DESIGN.md` |
| API + orchestration | `app/main.py` |
| Clinic facts + slot logic | `app/clinic.py` |
| Google Sheets persistence | `app/sheets.py` |
| Email + webhook | `app/notify.py` |
| Request schemas | `app/models.py` |
| Shared-secret auth | `app/security.py` |
| Settings | `app/config.py` |
| Tests | `tests/test_endpoints.py` |


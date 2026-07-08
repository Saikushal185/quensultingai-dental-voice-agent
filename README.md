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

## Quick start (local, no credentials)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run with side effects disabled — Sheets/email/webhook are logged, not performed
ENABLE_SHEETS=false ENABLE_EMAIL=false ENABLE_WEBHOOK=false WEBHOOK_SECRET=test-secret \
  uvicorn app.main:app --reload

# In another terminal:
curl -s -X POST localhost:8000/retell/check-availability \
  -H 'X-Webhook-Secret: test-secret' -H 'Content-Type: application/json' \
  -d '{"args":{"service":"cleaning","preferred_datetime_iso":"2026-07-08T11:00"}}' | python3 -m json.tool
```

Run the tests:

```bash
pytest -q          # 11 tests, fully offline
```

## Full setup (live)

### 1. Google Sheets
1. Create a Google Cloud project → enable the **Google Sheets API**.
2. Create a **service account**, download its JSON key → save as `service_account.json`.
3. Create a Google Sheet, copy its **Sheet ID** (from the URL), and **share the
   sheet** with the service account's email (Editor). The `Appointments` tab and
   header row are auto-created on first write.

### 2. Email (Gmail example)
- Enable 2FA on the Gmail account, create an **App Password**, and use it as
  `SMTP_PASSWORD`. Host `smtp.gmail.com`, port `587`.

### 3. Webhook
- Use any endpoint — e.g. a free [webhook.site](https://webhook.site) URL,
  Zapier/Make catch-hook, or an n8n webhook — as `BOOKING_WEBHOOK_URL`.

### 4. Configure and run
```bash
cp .env.example .env      # fill in the values above
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
ngrok http 8000           # copy the https URL
```

### 5. Wire into RetellAI
1. RetellAI dashboard → **Conversational Flow** → create new → import /
   recreate `retell/conversation_flow.json`.
2. In both custom-function tools (`check_availability`, `book_appointment`)
   set the **URL** to `https://<your-ngrok>/retell/...` and the
   `X-Webhook-Secret` header to the same value as `WEBHOOK_SECRET` in `.env`.
3. Set the transfer number in `node_emergency`.
4. Attach a phone number to the agent, then place a test call (or use Retell's
   in-dashboard test call).

### 6. Verify end-to-end
- Book an appointment by voice → confirm a new row appears in the Google Sheet,
  a confirmation email arrives, and your webhook endpoint receives the payload.

## Design decisions
- **Backend owns availability**, so the LLM can never promise an impossible slot
  (Sunday / after-hours / double-booked are all rejected with alternatives).
- **Partial-failure handling**: the booking only hard-fails (and escalates to a
  human) if the *Sheet* write fails; email/webhook failures are logged and
  reported in `side_effects` but don't block the caller.
- **Shared-secret auth** on every Retell call via `X-Webhook-Secret`.
- **Side-effect toggles** (`ENABLE_*`) make the whole thing runnable and testable
  offline.

## Assumptions
- Consultation fee ₹500, 30-minute slots, placeholder Pune address — all editable
  in `app/clinic.py`.
- The Google Sheet is the source of truth for booked slots (no external calendar).
- Emergencies/human requests transfer to a configurable number; if the transfer
  can't complete, a callback message is taken.

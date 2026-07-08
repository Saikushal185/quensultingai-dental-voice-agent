# Loom Walkthrough Script (3–5 min)

Keep it tight. Suggested timing in brackets.

## 0:00 — Intro (20s)
"Hi, I'm <name>. This is my AI voice receptionist for QuensultingAI Dental
Clinic — a RetellAI conversational flow backed by a FastAPI service that books
appointments into Google Sheets, sends a confirmation email, and fires a
webhook."

## 0:20 — Live call demo (90s)  ← lead with this, it's the payoff
Place a test call in RetellAI and walk one happy path plus one edge case:
1. Ask an FAQ: "What are your timings?" → Maya answers.
2. "I'd like to book a teeth cleaning next Wednesday at 11." → she collects name,
   phone (reads it back), confirms, books.
3. Show the **Google Sheet row**, the **confirmation email**, and the
   **webhook.site** hit appearing live.
4. Quick edge case: ask for "Sunday at 10" → she declines and offers alternatives.

## 1:50 — Conversation flow (60s)
Open the RetellAI flow canvas / `conversation_flow.json`:
- Point out the nodes: Welcome → Intent router → FAQ / Collect details →
  Check availability (function) → Confirm → Book (function) → Success / Goodbye.
- Highlight the two **global edges**: "talk to a human" and the low-confidence
  **fallback**, reachable from anywhere.
- Mention interruption sensitivity for barge-in.

## 2:50 — Automation & integrations (60s)
Open `app/main.py`:
- Two custom-function endpoints. `book_appointment` orchestrates: validate →
  Google Sheets append → email → webhook, with **partial-failure handling**
  (only a failed Sheet write escalates to a human).
- `app/clinic.py`: availability logic lives in the backend, so the agent can't
  promise an impossible slot. Show the Sunday/after-hours/double-booking checks.
- `app/security.py`: shared-secret header on every call.

## 3:50 — Quality & wrap (40s)
- "11 pytest tests cover the availability logic and endpoints, all offline via
  side-effect toggles." Show `pytest -q` green.
- "Clean separation: clinic facts, persistence, notifications, and API are each
  their own module." Thank you.

## Reminders
- Make the Loom, GitHub/Drive links **public**.
- Email subject: `AI Voice Agent Internship Submission – <Your Name>` to
  hiring@quensultingai.com. Attach: resume PDF, this repo (zip/GitHub), the
  Retell JSON, and the Loom link.

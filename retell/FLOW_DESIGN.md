# Conversation Flow Design — QuensultingAI Dental Clinic

Agent persona: **Maya**, a warm, concise voice receptionist. The flow is a
**RetellAI Conversational Flow** (`conversation_flow.json`) — real nodes with
branching, not a single mega-prompt.

## Design principles
- **Grounded, not hallucinated.** Every clinic fact (hours, fee, address,
  services, payments) lives in the node instructions and the global prompt, and
  the backend `clinic.py` mirrors them. The agent is told to use *only* provided
  facts.
- **Graceful interruptions.** `interruption_sensitivity: 0.9` + backchannel let
  the caller barge in; the global prompt tells Maya to stop and listen.
- **Always an escape hatch.** Two global edges make "get me a human" and the
  low-confidence fallback reachable from *any* node.
- **Deterministic booking.** Availability and double-booking are decided by the
  backend, not the LLM, so the agent can't promise an impossible slot.

## Nodes

| Node | Type | Purpose | Key branches |
|------|------|---------|--------------|
| `node_welcome` | conversation | Greeting + intent capture | book / FAQ / emergency / bye |
| `node_faq` | conversation | Answers the 6 FAQs from structured facts, loops | book / more Qs / human / bye |
| `node_collect_details` | conversation | Gather service, name, phone (read-back), email, day/time | → availability / human |
| `node_check_availability` | function → `check_availability` | Backend decides if slot is open | available / not available |
| `node_offer_slots` | conversation | Reads suggested alternatives, re-checks | recheck / human / bye |
| `node_confirm_book` | conversation | Read-back summary, explicit yes | book / change / cancel |
| `node_book` | function → `book_appointment` | Writes Sheet + email + webhook | success / escalate on failure |
| `node_success` | conversation | States confirmation id, mentions email | more / bye |
| `node_emergency` | transfer_call | Transfers to staff number | → callback on transfer failure |
| `node_callback` | conversation | Takes message when no human available | → goodbye |
| `node_goodbye` | end | Warm close | — |

## Functional requirements → where they're handled
- **Handle inbound calls naturally** — `node_welcome`, warm persona, `en-IN` voice.
- **Book appointments** — collect → check → confirm → book chain.
- **Answer FAQs** — `node_faq`, grounded facts, loops back.
- **Handle interruptions** — flow-level interruption sensitivity + global prompt.
- **Fallback scenarios** — `global_fallback` edge → `node_callback`; unavailable
  slots handled by `node_offer_slots`.
- **Collect caller details** — `node_collect_details` with phone read-back.
- **Escalate/transfer to human** — `global_human` edge + `node_emergency`
  (`transfer_call`), with callback fallback if transfer fails.

## Edge cases covered
- Requested time on a **Sunday** / **outside 9–6** / **in the past** / **already
  booked** → backend returns `available:false` + suggested slots → `node_offer_slots`.
- **Booking side-effect failure**: if the Google Sheet write fails, the backend
  returns `success:false, escalate:true` and the flow routes to a human.
- **Transfer failure** → `node_callback` collects a message.
- **Repeated misunderstanding** → `global_fallback`.

## Import notes
Before importing, replace `https://YOUR-NGROK-OR-HOST` in the two tool URLs and
the `X-Webhook-Secret` header value, and set the transfer number in
`node_emergency`. See the root `README.md` for the full wiring steps.

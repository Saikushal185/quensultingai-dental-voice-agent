"""FastAPI backend for the QuensultingAI Dental Clinic Retell voice agent.

Exposes the custom-function endpoints Retell calls during a conversation, plus
an inbound event webhook for call logging. All booking side effects (Google
Sheets, email, webhook) are orchestrated here with partial-failure reporting.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime

from dateutil import parser as dtparser
from fastapi import Depends, FastAPI, Request

from . import clinic, notify, sheets
from .models import (
    BookAppointmentRequest,
    CheckAvailabilityRequest,
    ToolResponse,
)
from .security import verify_secret

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("clinic.main")

app = FastAPI(title="QuensultingAI Dental Clinic — Voice Agent Backend", version="1.0.0")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "clinic": clinic.CLINIC_NAME}


def _parse_dt(*candidates: str | None) -> datetime | None:
    for c in candidates:
        if not c:
            continue
        try:
            return dtparser.parse(c, fuzzy=True)
        except (ValueError, OverflowError):
            continue
    return None


@app.post("/retell/check-availability", response_model=ToolResponse)
async def check_availability(
    req: CheckAvailabilityRequest, _: None = Depends(verify_secret)
) -> ToolResponse:
    a = req.args
    requested = _parse_dt(a.preferred_datetime_iso, a.preferred_date and f"{a.preferred_date} {a.preferred_time or ''}")

    result = clinic.check_availability(requested, booked=sheets.booked_slot_starts())

    if result.available:
        return ToolResponse(
            success=True,
            message=f"Great news — {result.requested} is available. Shall I book it?",
            data={"available": True, "slot": result.requested},
        )

    reason_msgs = {
        "no_time_given": "I can check availability — what day and time works for you?",
        "closed_day": "We're closed on Sundays.",
        "outside_hours": "That's outside our hours (Mon–Sat, 9 AM to 6 PM).",
        "in_past": "That time has already passed.",
        "slot_taken": "That slot is already booked.",
    }
    prefix = reason_msgs.get(result.reason, "That time isn't available.")
    slots = result.suggested_slots
    if slots:
        offer = " The nearest openings are: " + "; ".join(slots) + ". Which works?"
    else:
        offer = " Could you suggest another day or time?"
    return ToolResponse(
        success=True,  # tool ran fine; availability is False in data
        message=prefix + offer,
        data={"available": False, "reason": result.reason, "suggested_slots": slots},
    )


@app.post("/retell/book-appointment", response_model=ToolResponse)
async def book_appointment(
    req: BookAppointmentRequest, _: None = Depends(verify_secret)
) -> ToolResponse:
    a = req.args
    call_id = req.call.call_id if req.call else None
    from_number = req.call.from_number if req.call else None

    service = clinic.normalize_service(a.service) or a.service
    dt = _parse_dt(a.appointment_datetime_iso)
    if dt is None:
        return ToolResponse(
            success=False,
            message="I couldn't understand that appointment time. Could you repeat the day and time?",
            data={},
        )

    # Re-validate against availability to avoid double-booking.
    avail = clinic.check_availability(dt, booked=sheets.booked_slot_starts())
    if not avail.available:
        slots = "; ".join(avail.suggested_slots) if avail.suggested_slots else "another time"
        return ToolResponse(
            success=False,
            message=f"Sorry, that slot just became unavailable. I can offer: {slots}.",
            data={"available": False, "suggested_slots": avail.suggested_slots},
        )

    appt_iso = dt.isoformat(timespec="minutes")
    phone = a.phone or from_number or ""
    confirmation_id = f"QAI-{uuid.uuid4().hex[:8].upper()}"

    side_effects = {"sheet": False, "email": False, "webhook": False}

    try:
        sheets.append_appointment(
            name=a.name,
            phone=phone,
            email=a.email,
            service=service,
            appointment_datetime=appt_iso,
            status="confirmed",
            call_id=call_id,
            notes=(a.notes or "") + f" | conf={confirmation_id}",
        )
        side_effects["sheet"] = True
    except Exception:
        logger.exception("Sheet append failed")

    side_effects["email"] = notify.send_confirmation_email(
        to_email=a.email,
        name=a.name,
        service=service,
        appointment_datetime=avail.requested or appt_iso,
        phone=phone,
    )
    side_effects["webhook"] = notify.fire_webhook(
        {
            "event": "appointment_booked",
            "confirmation_id": confirmation_id,
            "name": a.name,
            "phone": phone,
            "email": a.email,
            "service": service,
            "appointment_datetime": appt_iso,
            "call_id": call_id,
        }
    )

    if not side_effects["sheet"]:
        # Persistence is the one thing we must not silently drop.
        return ToolResponse(
            success=False,
            message="I'm having trouble saving your booking right now. Let me connect you to our staff.",
            data={"escalate": True, "side_effects": side_effects},
        )

    return ToolResponse(
        success=True,
        message=(
            f"You're all set, {a.name}! Your {service} appointment is confirmed for "
            f"{avail.requested}. Your confirmation number is {confirmation_id}. "
            "You'll receive a confirmation email shortly. Anything else?"
        ),
        data={"confirmation_id": confirmation_id, "side_effects": side_effects},
    )


@app.post("/retell/inbound")
async def inbound_event(request: Request) -> dict:
    """Log Retell call lifecycle events (call_started / call_ended / call_analyzed)."""
    body = await request.json()
    event = body.get("event", "unknown")
    call = body.get("call", {})
    logger.info("Retell event=%s call_id=%s from=%s", event, call.get("call_id"), call.get("from_number"))
    return {"received": True}

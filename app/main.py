"""FastAPI backend for the QuensultingAI Dental Clinic Retell voice agent.

Exposes the custom-function endpoints Retell calls during a conversation.
"""
from __future__ import annotations

import logging
from datetime import datetime

from dateutil import parser as dtparser
from fastapi import Depends, FastAPI

from . import clinic
from .models import CheckAvailabilityRequest, ToolResponse
from .security import verify_secret

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("clinic.main")

app = FastAPI(title="QuensultingAI Dental Clinic — Voice Agent Backend", version="0.1.0")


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

    result = clinic.check_availability(requested)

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

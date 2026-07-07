"""Clinic domain data and scheduling logic.

Single source of truth for everything the receptionist needs to know:
working hours, services, fees, FAQ answers, and slot-availability rules.
Kept free of I/O so it is trivially unit-testable.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

CLINIC_NAME = "QuensultingAI Dental Clinic"
CLINIC_ADDRESS = "2nd Floor, Baner Road, Baner, Pune, Maharashtra 411045"
CONSULTATION_FEE_INR = 500
SLOT_MINUTES = 30

# Monday=0 ... Sunday=6.  Open Mon-Sat, closed Sunday.
OPEN_WEEKDAYS = {0, 1, 2, 3, 4, 5}
OPEN_TIME = time(9, 0)
CLOSE_TIME = time(18, 0)

SERVICES = [
    "Dental Cleaning",
    "Root Canal Treatment",
    "Teeth Whitening",
    "Braces Consultation",
    "Tooth Extraction",
    "General Dental Consultation",
]

PAYMENT_METHODS = ["Cash", "UPI", "Credit/Debit Card", "Insurance (cashless at select providers)"]

# Structured FAQ knowledge. The Retell FAQ node references these facts so the
# agent stays grounded instead of hallucinating.
FAQ = {
    "timings": f"We are open Monday to Saturday, 9:00 AM to 6:00 PM. We are closed on Sundays.",
    "walk_ins": (
        "Yes, we do accept walk-in patients, but appointments are given priority. "
        "To avoid waiting, I'd recommend booking a slot."
    ),
    "consultation_fee": f"Our general consultation fee is Rs. {CONSULTATION_FEE_INR}.",
    "location": f"We are located at {CLINIC_ADDRESS}.",
    "emergency": (
        "Yes, we handle dental emergencies. During working hours I can prioritise your slot, "
        "and I can connect you to our staff right away if it's urgent."
    ),
    "payment_methods": "We accept " + ", ".join(PAYMENT_METHODS) + ".",
    "services": "We offer " + ", ".join(SERVICES) + ".",
}


def normalize_service(text: str) -> str | None:
    """Best-effort match of free-text speech to one of our services."""
    if not text:
        return None
    t = text.strip().lower()
    for svc in SERVICES:
        if svc.lower() in t or t in svc.lower():
            return svc
    keywords = {
        "clean": "Dental Cleaning",
        "scaling": "Dental Cleaning",
        "root canal": "Root Canal Treatment",
        "rct": "Root Canal Treatment",
        "whiten": "Teeth Whitening",
        "brace": "Braces Consultation",
        "align": "Braces Consultation",
        "extract": "Tooth Extraction",
        "remov": "Tooth Extraction",
        "pull": "Tooth Extraction",
        "consult": "General Dental Consultation",
        "check": "General Dental Consultation",
    }
    for kw, svc in keywords.items():
        if kw in t:
            return svc
    return None


def is_open_on(d: date) -> bool:
    return d.weekday() in OPEN_WEEKDAYS


@dataclass
class AvailabilityResult:
    available: bool
    reason: str
    requested: str | None
    suggested_slots: list[str]


def _day_slots(d: date) -> list[datetime]:
    slots: list[datetime] = []
    cur = datetime.combine(d, OPEN_TIME)
    end = datetime.combine(d, CLOSE_TIME)
    while cur + timedelta(minutes=SLOT_MINUTES) <= end:
        slots.append(cur)
        cur += timedelta(minutes=SLOT_MINUTES)
    return slots


def check_availability(
    requested_dt: datetime | None,
    booked: set[datetime] | None = None,
    now: datetime | None = None,
) -> AvailabilityResult:
    """Decide whether a requested datetime is bookable and suggest alternatives.

    `booked` is the set of already-taken slot start times (Sheet is the source
    of truth in this MVP). `now` is injectable for deterministic tests.
    """
    booked = booked or set()
    now = now or datetime.now()

    def suggestions(from_day: date, count: int = 3) -> list[str]:
        out: list[str] = []
        d = from_day
        for _ in range(14):  # look ahead up to two weeks
            if is_open_on(d):
                for s in _day_slots(d):
                    if s > now and s not in booked:
                        out.append(s.strftime("%A, %d %b %Y at %I:%M %p"))
                        if len(out) >= count:
                            return out
            d += timedelta(days=1)
        return out

    if requested_dt is None:
        return AvailabilityResult(
            available=False,
            reason="no_time_given",
            requested=None,
            suggested_slots=suggestions(now.date()),
        )

    req_day = requested_dt.date()
    if not is_open_on(req_day):
        return AvailabilityResult(
            available=False,
            reason="closed_day",
            requested=requested_dt.strftime("%A, %d %b %Y at %I:%M %p"),
            suggested_slots=suggestions(req_day + timedelta(days=1)),
        )

    if not (OPEN_TIME <= requested_dt.time() < CLOSE_TIME):
        return AvailabilityResult(
            available=False,
            reason="outside_hours",
            requested=requested_dt.strftime("%A, %d %b %Y at %I:%M %p"),
            suggested_slots=suggestions(req_day),
        )

    if requested_dt <= now:
        return AvailabilityResult(
            available=False,
            reason="in_past",
            requested=requested_dt.strftime("%A, %d %b %Y at %I:%M %p"),
            suggested_slots=suggestions(now.date()),
        )

    # Snap to nearest slot boundary for the "taken" check.
    snapped = requested_dt.replace(
        minute=0 if requested_dt.minute < SLOT_MINUTES else SLOT_MINUTES,
        second=0,
        microsecond=0,
    )
    if snapped in booked:
        return AvailabilityResult(
            available=False,
            reason="slot_taken",
            requested=requested_dt.strftime("%A, %d %b %Y at %I:%M %p"),
            suggested_slots=suggestions(req_day),
        )

    return AvailabilityResult(
        available=True,
        reason="ok",
        requested=requested_dt.strftime("%A, %d %b %Y at %I:%M %p"),
        suggested_slots=[],
    )

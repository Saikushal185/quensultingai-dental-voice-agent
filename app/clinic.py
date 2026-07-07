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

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

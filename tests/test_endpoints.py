"""Tests for the pure availability + service-normalization logic.

These cover the clinic domain module in isolation (no I/O, no HTTP).
"""
import os
from datetime import datetime

os.environ.update(
    ENABLE_SHEETS="false",
    ENABLE_EMAIL="false",
    ENABLE_WEBHOOK="false",
    WEBHOOK_SECRET="test-secret",
)

from app import clinic


# ---------- pure availability logic ----------

def test_sunday_is_closed():
    sunday = datetime(2026, 7, 12, 10, 0)  # a Sunday
    assert not clinic.is_open_on(sunday.date())
    res = clinic.check_availability(sunday, now=datetime(2026, 7, 6, 9, 0))
    assert not res.available and res.reason == "closed_day"
    assert res.suggested_slots  # offers alternatives


def test_outside_hours():
    late = datetime(2026, 7, 8, 20, 0)  # Wed 8 PM
    res = clinic.check_availability(late, now=datetime(2026, 7, 6, 9, 0))
    assert not res.available and res.reason == "outside_hours"


def test_in_hours_available():
    ok = datetime(2026, 7, 8, 11, 0)  # Wed 11 AM
    res = clinic.check_availability(ok, now=datetime(2026, 7, 6, 9, 0))
    assert res.available and res.reason == "ok"


def test_slot_taken():
    ok = datetime(2026, 7, 8, 11, 0)
    res = clinic.check_availability(ok, booked={ok}, now=datetime(2026, 7, 6, 9, 0))
    assert not res.available and res.reason == "slot_taken"


def test_service_normalization():
    assert clinic.normalize_service("I need a cleaning") == "Dental Cleaning"
    assert clinic.normalize_service("rct please") == "Root Canal Treatment"
    assert clinic.normalize_service("get my tooth pulled") == "Tooth Extraction"
    assert clinic.normalize_service("banana") is None

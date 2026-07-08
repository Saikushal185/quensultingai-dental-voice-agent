"""Tests for availability logic and the booking endpoints.

Side effects (Sheets/email/webhook) are disabled via env so the suite runs
offline with no credentials.
"""
import os
from datetime import datetime

os.environ.update(
    ENABLE_SHEETS="false",
    ENABLE_EMAIL="false",
    ENABLE_WEBHOOK="false",
    WEBHOOK_SECRET="test-secret",
)

import pytest
from fastapi.testclient import TestClient

from app import clinic
from app.main import app

client = TestClient(app)
AUTH = {"X-Webhook-Secret": "test-secret"}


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


# ---------- endpoint auth ----------

def test_requires_secret():
    r = client.post("/retell/check-availability", json={"args": {}})
    assert r.status_code == 401


# ---------- endpoints ----------

def test_check_availability_endpoint_sunday():
    r = client.post(
        "/retell/check-availability",
        headers=AUTH,
        json={"args": {"service": "Dental Cleaning", "preferred_datetime_iso": "2026-07-12T10:00"}},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["data"]["available"] is False
    assert body["data"]["suggested_slots"]


def test_book_appointment_success():
    r = client.post(
        "/retell/book-appointment",
        headers=AUTH,
        json={
            "args": {
                "name": "Asha Rao",
                "phone": "+919812345678",
                "service": "cleaning",
                "appointment_datetime_iso": "2026-07-08T11:00",
                "email": "asha@example.com",
            },
            "call": {"call_id": "test123", "from_number": "+919812345678"},
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["data"]["confirmation_id"].startswith("QAI-")
    assert body["data"]["side_effects"]["sheet"] is True


def test_book_appointment_rejects_closed_day():
    r = client.post(
        "/retell/book-appointment",
        headers=AUTH,
        json={
            "args": {
                "name": "Bob",
                "phone": "123",
                "service": "Teeth Whitening",
                "appointment_datetime_iso": "2026-07-12T10:00",  # Sunday
            }
        },
    )
    assert r.json()["success"] is False


def test_book_appointment_bad_datetime():
    r = client.post(
        "/retell/book-appointment",
        headers=AUTH,
        json={
            "args": {
                "name": "Bob",
                "phone": "123",
                "service": "Teeth Whitening",
                "appointment_datetime_iso": "not-a-date",
            }
        },
    )
    assert r.json()["success"] is False


def test_missing_required_field_422():
    r = client.post(
        "/retell/book-appointment",
        headers=AUTH,
        json={"args": {"name": "Bob"}},  # missing phone/service/datetime
    )
    assert r.status_code == 422

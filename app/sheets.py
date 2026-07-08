"""Google Sheets persistence via gspread + a service account.

The worksheet is treated as the source of truth for booked slots in this MVP.
Import is lazy so the app runs (and tests pass) without gspread installed or
credentials present when ENABLE_SHEETS is false.
"""
from __future__ import annotations

import logging
from datetime import datetime

from .config import get_settings

logger = logging.getLogger("clinic.sheets")

HEADERS = [
    "timestamp",
    "name",
    "phone",
    "email",
    "service",
    "appointment_datetime",
    "status",
    "call_id",
    "notes",
]


def _worksheet():
    import gspread  # imported lazily

    settings = get_settings()
    gc = gspread.service_account(filename=settings.google_service_account_json)
    sh = gc.open_by_key(settings.sheet_id)
    try:
        ws = sh.worksheet(settings.sheet_worksheet)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=settings.sheet_worksheet, rows=1000, cols=len(HEADERS))
        ws.append_row(HEADERS)
    # Ensure header row exists.
    if not ws.row_values(1):
        ws.append_row(HEADERS)
    return ws


def append_appointment(
    *,
    name: str,
    phone: str,
    email: str | None,
    service: str,
    appointment_datetime: str,
    status: str,
    call_id: str | None,
    notes: str | None,
) -> None:
    """Append one appointment row. Raises on failure so the caller can report it."""
    settings = get_settings()
    row = [
        datetime.now().isoformat(timespec="seconds"),
        name,
        phone,
        email or "",
        service,
        appointment_datetime,
        status,
        call_id or "",
        notes or "",
    ]
    if not settings.enable_sheets:
        logger.info("[sheets disabled] would append: %s", row)
        return
    ws = _worksheet()
    ws.append_row(row, value_input_option="USER_ENTERED")
    logger.info("Appended appointment row for %s", name)


def booked_slot_starts() -> set[datetime]:
    """Return already-booked slot start times (for availability checks)."""
    settings = get_settings()
    if not settings.enable_sheets:
        return set()
    try:
        ws = _worksheet()
        records = ws.get_all_records()
    except Exception:  # pragma: no cover - network/creds issues degrade gracefully
        logger.exception("Could not read booked slots; treating as empty")
        return set()
    out: set[datetime] = set()
    for r in records:
        if str(r.get("status", "")).lower() != "confirmed":
            continue
        try:
            out.add(datetime.fromisoformat(str(r["appointment_datetime"])))
        except (ValueError, KeyError):
            continue
    return out

"""Post-booking notifications: confirmation email (SMTP)."""
from __future__ import annotations

import logging
import smtplib
from email.mime.text import MIMEText

from .clinic import CLINIC_ADDRESS, CLINIC_NAME
from .config import get_settings

logger = logging.getLogger("clinic.notify")


def send_confirmation_email(
    *,
    to_email: str | None,
    name: str,
    service: str,
    appointment_datetime: str,
    phone: str,
) -> bool:
    """Send a confirmation email to the caller (if we have one) + the clinic inbox.

    Returns True on success, False on failure (never raises — booking still
    succeeds even if email delivery fails).
    """
    settings = get_settings()
    recipients = [e for e in [to_email, settings.clinic_inbox] if e]
    if not recipients:
        return False

    body = (
        f"Hello {name},\n\n"
        f"Your appointment at {CLINIC_NAME} is confirmed.\n\n"
        f"  Service : {service}\n"
        f"  When    : {appointment_datetime}\n"
        f"  Phone   : {phone}\n"
        f"  Address : {CLINIC_ADDRESS}\n\n"
        "Please arrive 10 minutes early. To reschedule, just call us back.\n\n"
        f"Warm regards,\n{CLINIC_NAME} Reception"
    )
    msg = MIMEText(body)
    msg["Subject"] = f"Appointment Confirmed — {CLINIC_NAME}"
    msg["From"] = settings.from_email
    msg["To"] = ", ".join(recipients)

    if not settings.enable_email:
        logger.info("[email disabled] would send to %s:\n%s", recipients, body)
        return True

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.from_email, recipients, msg.as_string())
        logger.info("Confirmation email sent to %s", recipients)
        return True
    except Exception:
        logger.exception("Failed to send confirmation email")
        return False

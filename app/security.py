"""Shared-secret verification for Retell webhook calls."""
from __future__ import annotations

import hmac

from fastapi import Header, HTTPException, status

from .config import get_settings


async def verify_secret(x_webhook_secret: str | None = Header(default=None)) -> None:
    """FastAPI dependency: reject requests without the correct shared secret.

    Retell lets you attach custom headers to custom-function tools; set
    `X-Webhook-Secret` there to the same value as WEBHOOK_SECRET.
    Uses a constant-time compare to avoid timing leaks.
    """
    settings = get_settings()
    expected = settings.webhook_secret
    if not x_webhook_secret or not hmac.compare_digest(x_webhook_secret, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing webhook secret",
        )

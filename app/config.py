"""Application settings loaded from environment / .env file."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Shared secret Retell must send in the X-Webhook-Secret header.
    webhook_secret: str = "change-me"

    # Google Sheets
    google_service_account_json: str = ""  # path to service-account key file
    sheet_id: str = ""
    sheet_worksheet: str = "Appointments"

    # Email (SMTP)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    from_email: str = "reception@quensultingai-dental.com"
    clinic_inbox: str = "reception@quensultingai-dental.com"

    # Outbound webhook fired after a successful booking
    booking_webhook_url: str = ""

    # Human transfer / escalation
    transfer_phone_number: str = "+919999999999"

    # Toggle side effects off for local/dev testing without credentials
    enable_sheets: bool = True
    enable_email: bool = True
    enable_webhook: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()

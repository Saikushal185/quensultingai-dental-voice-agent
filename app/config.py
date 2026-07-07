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


@lru_cache
def get_settings() -> Settings:
    return Settings()

"""Pydantic schemas for the Retell custom-function webhook payloads.

Retell wraps custom-function arguments inside an `args` object and also sends
`call` metadata. We accept a permissive shape and pull out what we need.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class RetellCallMeta(BaseModel):
    call_id: str | None = None
    from_number: str | None = None
    to_number: str | None = None


class CheckAvailabilityArgs(BaseModel):
    service: str | None = None
    # Natural date/time as spoken, plus an optional ISO datetime if the agent
    # already resolved it (Retell can pass a normalized value).
    preferred_datetime_iso: str | None = None
    preferred_date: str | None = None
    preferred_time: str | None = None


class CheckAvailabilityRequest(BaseModel):
    args: CheckAvailabilityArgs = Field(default_factory=CheckAvailabilityArgs)
    call: RetellCallMeta | None = None

    # Allow flat payloads too (e.g. curl testing without the Retell envelope).
    model_config = {"extra": "allow"}


class BookAppointmentArgs(BaseModel):
    name: str
    phone: str
    service: str
    appointment_datetime_iso: str
    email: str | None = None
    notes: str | None = None

    @field_validator("name", "phone", "service", "appointment_datetime_iso")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v or not str(v).strip():
            raise ValueError("must not be blank")
        return str(v).strip()


class BookAppointmentRequest(BaseModel):
    args: BookAppointmentArgs
    call: RetellCallMeta | None = None
    model_config = {"extra": "allow"}


class ToolResponse(BaseModel):
    """Uniform response shape Retell reads back to the caller."""

    success: bool
    message: str
    data: dict[str, Any] = Field(default_factory=dict)

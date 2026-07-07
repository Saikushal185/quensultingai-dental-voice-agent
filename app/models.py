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


class ToolResponse(BaseModel):
    """Uniform response shape Retell reads back to the caller."""

    success: bool
    message: str
    data: dict[str, Any] = Field(default_factory=dict)

"""Shared response/error models used across API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class HealthStatus(BaseModel):
    status: str = Field(examples=["ok"])
    app_name: str
    version: str
    environment: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ErrorResponse(BaseModel):
    """
    Consistent error envelope returned by the global exception handlers.

    Keeping this shape stable means the frontend can rely on
    `error.code` / `error.message` regardless of which endpoint failed.
    """

    error: str
    message: str
    detail: str | None = None
    request_id: str | None = None

"""
Dependency-injection providers for FastAPI routes.

Design rationale:
- FastAPI's `Depends()` mechanism is our DI container. Routes never
  instantiate services directly; they declare what they need and FastAPI
  wires it up. This keeps route handlers thin and makes every service
  swappable in tests via `app.dependency_overrides`.
- As later steps add services (DocumentService, RetrievalService, etc.)
  their providers will live here, following the same pattern established
  by `get_settings_dep` below.
"""

from typing import Annotated

from fastapi import Depends

from app.config.settings import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings)]

"""Health check endpoint — used by Docker/orchestrators for liveness checks."""

from fastapi import APIRouter

from app import __version__
from app.config.dependencies import SettingsDep
from app.models.common import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus)
async def health_check(settings: SettingsDep) -> HealthStatus:
    return HealthStatus(
        status="ok",
        app_name=settings.app_name,
        version=__version__,
        environment=settings.environment,
    )

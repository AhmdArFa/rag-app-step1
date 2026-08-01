"""
Application entrypoint / factory.

Design rationale:
- `create_app()` is a factory, not a module-level `app = FastAPI()`. This
  lets tests build fresh app instances with overridden settings, and
  keeps import-time side effects (like logging config) explicit and
  controlled rather than happening implicitly on import.
- Routers are registered here as they're built in later steps (upload,
  chat, documents, reindex). For now only `health` exists.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.config.logging import configure_logging
from app.config.settings import get_settings
from app.models.common import ErrorResponse
from app.utils.exceptions import AppError

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(log_level=settings.log_level, json_output=settings.log_json)
    settings.ensure_directories()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Document Question-Answering service using Retrieval-Augmented Generation.",
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url="/redoc" if settings.environment != "production" else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        """Attach a request_id for correlating logs across a single request."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        logger.info(
            "request started",
            extra={"request_id": request_id, "method": request.method, "path": request.url.path},
        )
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request finished",
            extra={
                "request_id": request_id,
                "status_code": response.status_code,
                "path": request.url.path,
            },
        )
        return response

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.error(
            "application error",
            extra={"request_id": request_id, "error_code": exc.error_code, "detail": exc.detail},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error=exc.error_code,
                message=exc.message,
                detail=exc.detail,
                request_id=request_id,
            ).model_dump(mode="json"),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.exception("unhandled exception", extra={"request_id": request_id})
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="internal_error",
                message="An unexpected error occurred.",
                request_id=request_id,
            ).model_dump(mode="json"),
        )

    app.include_router(health_router, prefix=settings.api_v1_prefix)

    return app


app = create_app()

"""
Application-level exception hierarchy.

Design rationale:
- Business logic raises these typed exceptions instead of generic
  `Exception` or ad hoc HTTPException calls buried in services. This
  keeps the RAG/service layer framework-agnostic (it doesn't need to
  know about FastAPI or HTTP status codes).
- A single exception handler (registered in `app/main.py`) maps these
  to HTTP responses, giving consistent error payloads everywhere.
"""

from __future__ import annotations


class AppError(Exception):
    """Base class for all application-raised errors."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, detail: str | None = None) -> None:
        self.message = message
        self.detail = detail
        super().__init__(message)


class ValidationAppError(AppError):
    status_code = 422
    error_code = "validation_error"


class NotFoundAppError(AppError):
    status_code = 404
    error_code = "not_found"


class UnsupportedFileTypeError(AppError):
    status_code = 415
    error_code = "unsupported_file_type"


class FileTooLargeError(AppError):
    status_code = 413
    error_code = "file_too_large"


class DuplicateUploadError(AppError):
    status_code = 409
    error_code = "duplicate_upload"


class TextExtractionError(AppError):
    status_code = 422
    error_code = "text_extraction_failed"


class EmbeddingGenerationError(AppError):
    status_code = 502
    error_code = "embedding_generation_failed"


class VectorStoreError(AppError):
    status_code = 500
    error_code = "vector_store_error"


class LLMGenerationError(AppError):
    status_code = 502
    error_code = "llm_generation_failed"

"""
Centralized application configuration.

Design rationale:
- A single Pydantic `Settings` object is the *only* place environment
  variables are read. Every other module receives configuration via
  dependency injection (see `app/config/dependencies.py`), never via
  `os.environ` directly. This keeps modules testable (settings can be
  overridden in tests) and keeps secrets out of business logic.
- `lru_cache` on the factory function ensures the .env file is parsed
  once per process, not on every request.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings, populated from environment variables / .env file.

    All fields have explicit types and sane defaults for local development.
    Secrets (API keys) use `SecretStr` so they never leak into logs or
    `repr()` output by accident.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "RAG QA Service"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- OpenAI / LLM ---
    openai_api_key: SecretStr = Field(..., description="OpenAI API key")
    model_name: str = Field(default="gpt-5", description="Chat completion model")
    embedding_model_name: str = Field(default="text-embedding-3-small")
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    request_timeout_seconds: int = Field(default=60, gt=0)

    # --- Vector store ---
    vector_db_backend: Literal["faiss", "chroma", "qdrant"] = "faiss"
    vector_db_path: Path = Field(default=Path("./data/vector_store"))
    qdrant_url: str | None = None
    qdrant_api_key: SecretStr | None = None
    qdrant_collection_name: str = "documents"

    # --- Chunking / retrieval ---
    chunk_size: int = Field(default=1000, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)
    top_k: int = Field(default=5, gt=0, le=50)
    similarity_threshold: float = Field(default=0.3, ge=0.0, le=1.0)
    rerank_top_n: int = Field(default=3, gt=0)
    enable_reranking: bool = True

    # --- Storage ---
    storage_backend: Literal["local"] = "local"
    upload_dir: Path = Field(default=Path("./data/uploads"))
    max_upload_size_mb: int = Field(default=25, gt=0)
    allowed_extensions: tuple[str, ...] = (
        ".pdf", ".docx", ".txt", ".md", ".html", ".htm", ".csv", ".xlsx",
    )

    # --- Logging ---
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_json: bool = False

    # --- CORS ---
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_must_be_smaller_than_chunk(cls, v: int, info) -> int:
        chunk_size = info.data.get("chunk_size")
        if chunk_size is not None and v >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return v

    def ensure_directories(self) -> None:
        """Create local directories the app needs at startup, if missing."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        if self.vector_db_backend == "faiss":
            self.vector_db_path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings singleton.

    Using a function (rather than a module-level instance) means FastAPI's
    dependency injection can override this in tests via
    `app.dependency_overrides[get_settings] = lambda: test_settings`.
    """
    return Settings()  # type: ignore[call-arg]  # values come from env/.env

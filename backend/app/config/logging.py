"""
Structured logging configuration.

Design rationale:
- Every later feature (uploads, embeddings, retrieval, prompt generation,
  LLM responses, errors, performance timing) needs consistent, structured
  logs. We configure this once, at startup, and every module just calls
  `logging.getLogger(__name__)`.
- Supports plain-text (readable, for local dev) or JSON (for production
  log aggregation) output, controlled by settings.
- A `correlation_id` filter is included so a single request's log lines
  can be traced end-to-end once we wire in request-scoped IDs (added in
  the API layer step).
"""

from __future__ import annotations

import json
import logging
import sys
import time
from typing import Any


class JSONFormatter(logging.Formatter):
    """Renders log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        # Include any extra structured fields passed via `extra={...}`
        reserved = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())
        for key, value in record.__dict__.items():
            if key not in reserved and key not in payload:
                payload[key] = value

        return json.dumps(payload, default=str)


def configure_logging(log_level: str = "INFO", json_output: bool = False) -> None:
    """Configure the root logger once, at application startup."""
    root = logging.getLogger()
    root.setLevel(log_level)

    # Avoid duplicate handlers if called more than once (e.g. in tests).
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    if json_output:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
    root.addHandler(handler)

    # Quiet noisy third-party loggers by default.
    logging.getLogger("uvicorn.access").setLevel("WARNING")
    logging.getLogger("httpx").setLevel("WARNING")


class Timer:
    """
    Small context manager for performance logging.

    Usage:
        with Timer() as t:
            do_work()
        logger.info("did work", extra={"duration_ms": t.duration_ms})
    """

    def __enter__(self) -> "Timer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.duration_ms = round((time.perf_counter() - self._start) * 1000, 2)

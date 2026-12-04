"""Centralized logging configuration for InsightEngine backend.

Sets up stdlib logging with a structured, human-readable format.
Call configure_logging() once during application startup.

The log level is driven by settings.log_level (the LOG_LEVEL environment
variable), keeping configuration ownership in one place (core/config.py).

Security notes:
- Never log secrets, credentials, raw passwords, or private chain-of-thought.
- Log entries are plain text; do not embed untrusted user input without
  sanitization — log safe identifiers or summaries instead.
"""

from __future__ import annotations

import logging


_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"


def configure_logging() -> None:
    """Configure the root logger for the application.

    Reads the log level from settings.log_level (default: INFO).
    Safe to call multiple times; basicConfig is a no-op when handlers are
    already attached so repeated calls during tests are harmless.
    """
    # Import here to avoid a circular import if logging is imported early.
    from app.core.config import settings  # noqa: PLC0415

    level_name = settings.log_level.upper()
    level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=level,
        format=_LOG_FORMAT,
        datefmt=_DATE_FORMAT,
    )

    # Quiet noisy third-party loggers at non-debug levels.
    if level > logging.DEBUG:
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


logger = logging.getLogger("insightengine")

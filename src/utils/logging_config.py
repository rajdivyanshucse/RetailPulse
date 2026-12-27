"""Structured logging configuration for RetailPulse AI."""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DEFAULT_LOG_DIR = Path("logs")


class StructuredFormatter(logging.Formatter):
    """Format log records as compact, single-line structured entries."""

    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(
            timespec="seconds"
        )
        base = (
            f"ts={ts} level={record.levelname} logger={record.name} "
            f"msg={record.getMessage()!r}"
        )
        extra_context = getattr(record, "context", None)
        if isinstance(extra_context, dict) and extra_context:
            pairs = " ".join(f"{k}={v!r}" for k, v in extra_context.items())
            base = f"{base} {pairs}"
        if record.exc_info:
            base = f"{base} exc={self.formatException(record.exc_info)!r}"
        return base


def configure_logging(
    *,
    level: str = "INFO",
    log_dir: Optional[Path] = DEFAULT_LOG_DIR,
    log_filename: str = "retailpulse.log",
    console: bool = True,
) -> logging.Logger:
    """Configure root project logger without duplicating handlers."""
    logger = logging.getLogger("retailpulse")
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = StructuredFormatter()

    if console:
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setLevel(numeric_level)
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    if log_dir is not None:
        log_dir = Path(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(
            log_dir / log_filename, encoding="utf-8"
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the retailpulse namespace."""
    if not logging.getLogger("retailpulse").handlers:
        configure_logging()
    return logging.getLogger(f"retailpulse.{name}")

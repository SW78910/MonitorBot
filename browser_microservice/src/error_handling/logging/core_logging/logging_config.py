"""Logging setup helpers.

This module exposes `setup_logger()` which returns a named logger configured to emit
JSON logs to stdout using `JsonFormatter`. The function is idempotent (won't add
duplicate handlers) and disables propagation so logs don't also appear on the root
logger.
"""

import logging
import sys
from src.error_handling.logging.core_logging.json_formatter import JsonFormatter


def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Create (or retrieve) a named logger that writes JSON logs to stdout.

    - Returns a logger for `name` and configures it once (idempotent: if a handler
      already exists, the logger is returned unchanged to avoid duplicate output).
    - Sets the logger's threshold to `level` (e.g., "DEBUG", "INFO", "WARNING",
      or an int like `logging.INFO`).
    - Attaches a `StreamHandler(sys.stdout)` with `JsonFormatter` for structured,
      Docker-friendly output.
    - Sets `propagate=False` so records don’t bubble up to the root logger (prevents
      duplicate lines if the root is also configured).

    Parameters -
    name: str - The logger name (use a package/module name, e.g. "app.worker").
    level: str - Minimum severity to emit (default "INFO").

    Returns -
    logging.Logger - The configured logger instance for `name`.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)

    logger.propagate = False
    return logger

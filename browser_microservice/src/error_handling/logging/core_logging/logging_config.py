"""
Logging setup helpers for the Browser Microservice.

Exposes `setup_logger()` which returns a named logger configured to emit JSON logs
(using `JsonFormatter`) to:
  1) stdout (journald-friendly for systemd), and
  2) an optional rotating file under `BROWSER_MICROSERVICE_LOG_DIR` (from `src.config`) when configured.

Idempotent: if the logger already has handlers, it is returned unchanged to avoid duplicates.
Propagation is disabled so records don’t bubble to the root logger.
"""

import logging
import sys

from pathlib import Path
from logging.handlers import RotatingFileHandler
from src.error_handling.logging.core_logging.json_formatter import JsonFormatter
from src.config import BROWSER_MICROSERVICE_LOG_DIR


def add_file_handler(logger: logging.Logger, level: str) -> None:
    """
    If BROWSER_MICROSERVICE_LOG_DIR is configured (non-empty), add a rotating file handler into that directory.

    Behavior:
    - Appends to an existing file.
    - Rolls over when file size exceeds `maxBytes`, keeping up to `backupCount` files.
    - Uses delay=True so the file is opened lazily on first log record (fewer open FDs).
    """
    log_dir = Path(BROWSER_MICROSERVICE_LOG_DIR).expanduser()
    log_dir.mkdir(parents=True, exist_ok=True)

    file_path = log_dir / "python_ms.log"
    fh = RotatingFileHandler(
        file_path,
        maxBytes=10_000_000,
        backupCount=7,
        encoding="utf-8",
        delay=True,  # open lazily on first emit
    )
    fh.setLevel(level)
    fh.setFormatter(JsonFormatter())
    logger.addHandler(fh)


def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Create (or retrieve) a named logger that writes JSON logs to stdout and,
    if configured, to a rotating file under BROWSER_MICROSERVICE_LOG_DIR.

    Parameters
    ----------
    name : str
        The logger name (e.g., "app", "browser_scripts.vgg.checkout").
    level : int | str
        Minimum severity to emit (e.g., logging.INFO or "INFO").

    Returns
    -------
    logging.Logger
        The configured logger instance for `name`.
    """
    logger = logging.getLogger(name)

    # Idempotent: don’t re-add handlers if already configured.
    if logger.handlers:
        return logger

    logger.setLevel(level)

    # Stdout -> systemd-journald (JSON)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(JsonFormatter())
    logger.addHandler(sh)

    # Optional rotating file in repo (also JSON)
    add_file_handler(logger, level)

    # Prevent double logging via root logger
    logger.propagate = False
    return logger



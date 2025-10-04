import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from scripts.python_scripts.kameleo.config import SETUP_SCRIPTS_LOG_DIR


def add_file_handler(logger: logging.Logger, level: str) -> None:
    """
    If SETUP_SCRIPTS_LOG_DIR is configured (non-empty), add a rotating file handler into that directory.
    - Appends to an existing file.
    - Rolls over when > maxBytes, keeping up to backupCount historical files.
    - Uses delay=True to defer opening the file until the first log record.
    """
    p = Path(str(SETUP_SCRIPTS_LOG_DIR)).expanduser()
    p.mkdir(parents=True, exist_ok=True)

    file_path = p / "python_setup_scripts.log"
    fh = RotatingFileHandler(
        file_path,
        maxBytes=5_000_000,
        backupCount=5,
        encoding="utf-8",
        delay=True,  # open lazily on first emit
    )
    fh.setLevel(level)
    fh.setFormatter(logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    ))
    logger.addHandler(fh)


def setup_logger(name: str, level: str = "INFO", add_file_handler: bool = False) -> logging.Logger:
    """
    Create (or retrieve) a named logger that writes to stdout (journald-friendly),
    plus an optional rotating file under SETUP_SCRIPTS_LOG_DIR if configured in your config module.
    Idempotent: returns early if handlers already exist.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger  # already configured

    logger.setLevel(level)

    # Stdout -> systemd-journald
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    ))
    logger.addHandler(sh)

    # Optional rotating file (repo-local)
    if add_file_handler:
        add_file_handler(logger, level)

    logger.propagate = False
    return logger

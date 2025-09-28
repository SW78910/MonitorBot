import logging
import sys


def setup_logger(name: str, level: str | int = "INFO") -> logging.Logger:
    """
    Create (or retrieve) a named logger that writes to stdout.
    Idempotent: if it already has handlers, return as-is.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    ))
    logger.addHandler(handler)

    logger.propagate = False
    return logger

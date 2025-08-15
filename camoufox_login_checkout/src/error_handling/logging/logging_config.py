import logging
import sys

def get_logger(name: str) -> logging.Logger:
    """Return a configured stdout logger."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)

    # Include process info so multi-process logs are easy to attribute.
    # Example:
    # [2025-08-08 16:50:31,123] [INFO] [ForkPoolWorker-1:12345] camoform.runner: message
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(processName)s:%(process)d] %(name)s: %(message)s"
    ))
    logger.addHandler(h)

    # Keep logs single-sourced per-logger (avoid root duplication).
    logger.propagate = False
    return logger

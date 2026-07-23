"""
logger.py
----------
Central logging configuration.
Logs to both console and a rotating log file.
Used by every module in the project so we get one consistent log format:
timestamp | level | module | message
"""

import logging
from logging.handlers import RotatingFileHandler
import sys

from app.config import settings


def get_logger(name: str) -> logging.Logger:
    """
    Create (or fetch) a logger with a given name.

    Args:
        name: Usually __name__ of the calling module.

    Returns:
        A configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Logger already configured (avoids duplicate handlers on reload)
        return logger

    logger.setLevel(settings.LOG_LEVEL)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Rotating file handler (max 2MB per file, keep 3 backups)
    file_handler = RotatingFileHandler(
        settings.LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=3
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger

"""
logger_config.py
-----------------
Sets up structured (JSON) logging for the LLM application.

Why JSON logs?
- Machine-parseable: can be shipped to ELK, Datadog, Grafana Loki, CloudWatch, etc.
- Every log line is a self-contained record with consistent fields.
- Easy to grep/filter/aggregate (e.g. average latency, error rate, token usage per day).
"""

import logging
import json
import os
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    """Formats every log record as a single JSON line."""

    def format(self, record):
        base = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Custom structured fields passed via logger.info(..., extra={"data": {...}})
        data = getattr(record, "data", None)
        if data:
            base.update(data)
        return json.dumps(base, ensure_ascii=False)


def setup_logging(log_dir: str = "logs", log_file: str = "app.log", level=logging.INFO):
    """
    Configures the 'llm_observability' logger with two handlers:
      1. File handler  -> writes structured JSON lines to logs/app.log (for machines)
      2. Console handler -> writes human-readable lines to stdout (for developers)
    """
    os.makedirs(log_dir, exist_ok=True)

    logger = logging.getLogger("llm_observability")
    logger.setLevel(level)
    logger.handlers = []  # avoid duplicate handlers if called twice

    file_handler = logging.FileHandler(os.path.join(log_dir, log_file), encoding="utf-8")
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(console_handler)

    return logger

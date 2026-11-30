from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class JsonFormatter(logging.Formatter):
    _standard_fields = frozenset(
        {
            "args",
            "asctime",
            "created",
            "exc_info",
            "exc_text",
            "filename",
            "funcName",
            "levelname",
            "levelno",
            "lineno",
            "module",
            "msecs",
            "message",
            "msg",
            "name",
            "pathname",
            "process",
            "processName",
            "relativeCreated",
            "stack_info",
            "thread",
            "threadName",
        }
    )

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in self._standard_fields and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def get_logger() -> logging.Logger:
    return logging.getLogger("store_inventory")


def configure_logger(log_file: Path | None = None) -> logging.Logger:
    logger = get_logger()
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if any(getattr(handler, "_store_inventory_handler", False) for handler in logger.handlers):
        return logger

    destination = log_file or Path(__file__).resolve().parents[2] / "logs" / "app.log"
    destination.parent.mkdir(parents=True, exist_ok=True)
    formatter = JsonFormatter()

    file_handler = logging.FileHandler(destination, encoding="utf-8", delay=True)
    file_handler.setFormatter(formatter)
    file_handler._store_inventory_handler = True  # type: ignore[attr-defined]
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler._store_inventory_handler = True  # type: ignore[attr-defined]
    logger.addHandler(console_handler)
    return logger


def log_event(level: int, event: str, **fields: Any) -> None:
    get_logger().log(level, event, extra={"event": event, **fields})

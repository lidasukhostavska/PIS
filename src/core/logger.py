from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_SAFE_METADATA_KEYS = frozenset(
    {
        "request_id",
        "method",
        "path",
        "status_code",
        "duration_ms",
        "code",
        "error_count",
        "error_type",
        "product_id",
        "category_id",
        "quantity_in_stock",
        "stock_status",
        "previous_stock_status",
        "version",
        "affected_product_count",
        "page",
        "page_size",
        "total_items",
        "filter_names",
        "expiring_within_days",
        "validation_fields",
        "sort",
        "empty_state",
    }
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "component": getattr(record, "component", "application"),
            "operation": getattr(record, "operation", "event"),
            "event": getattr(record, "event", record.getMessage()),
            "metadata": getattr(record, "metadata", {}),
        }
        return json.dumps(payload, default=str, ensure_ascii=False)


def get_logger() -> logging.Logger:
    return logging.getLogger("store_inventory")


def configure_logger(log_file: Path | None = None) -> logging.Logger:
    logger = get_logger()
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if any(
        getattr(handler, "_store_inventory_handler", False)
        for handler in logger.handlers
    ):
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


def log_event(
    level: int,
    event: str,
    *,
    component: str,
    operation: str,
    **metadata: Any,
) -> None:
    safe_metadata = {
        key: value
        for key, value in metadata.items()
        if key in _SAFE_METADATA_KEYS
    }
    get_logger().log(
        level,
        event,
        extra={
            "event": event,
            "component": component,
            "operation": operation,
            "metadata": safe_metadata,
        },
    )

from __future__ import annotations

from src.core.errors import validation_error


def normalize_idempotency_key(value: str) -> str:
    key = value.strip()
    if not key:
        raise validation_error("Idempotency-Key", "Must not be empty.")
    return key

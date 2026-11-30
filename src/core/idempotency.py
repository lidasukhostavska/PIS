"""Normalization rules for idempotency request headers."""

from __future__ import annotations

from src.core.errors import validation_error


def normalize_idempotency_key(value: str) -> str:
    """Trim and validate a caller-provided idempotency key.

    Args:
        value: Value supplied in the ``Idempotency-Key`` header.

    Returns:
        A non-empty normalized key.

    Raises:
        ApiErrorException: If trimming leaves the key empty.
    """
    key = value.strip()
    if not key:
        raise validation_error("Idempotency-Key", "Must not be empty.")
    return key

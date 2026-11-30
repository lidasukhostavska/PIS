from __future__ import annotations

from src.core.exceptions import ApiErrorException
from src.models.schemas import ApiError, ValidationErrorItem


def normalize_idempotency_key(value: str) -> str:
    key = value.strip()
    if not key:
        raise ApiErrorException(
            ApiError(
                code="VALIDATION_ERROR",
                title="Request validation failed",
                status=400,
                detail="One or more fields are invalid.",
                errors=[
                    ValidationErrorItem(
                        field="Idempotency-Key",
                        message="Must not be empty.",
                    )
                ],
            )
        )
    return key

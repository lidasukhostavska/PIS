"""Reusable input normalization and domain-character validation helpers."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable

from src.core.errors import validation_error


def trimmed_text(
    value: str,
    *,
    field: str,
    minimum: int,
    maximum: int,
    message: str,
    character_is_allowed: Callable[[str], bool] | None = None,
) -> str:
    """Trim and validate a text value against domain constraints.

    Args:
        value: Text to normalize.
        field: API field name included in a validation error.
        minimum: Minimum accepted length after trimming.
        maximum: Maximum accepted length after trimming.
        message: Safe validation detail shown to the caller.
        character_is_allowed: Optional predicate applied to every character.

    Returns:
        The trimmed text when it meets all supplied constraints.

    Raises:
        ApiErrorException: If the length or character constraints are violated.
    """
    normalized = value.strip()
    valid = minimum <= len(normalized) <= maximum
    if valid and character_is_allowed is not None:
        valid = all(character_is_allowed(char) for char in normalized)
    if not valid:
        raise validation_error(field, message)
    return normalized


def is_product_name_character(character: str) -> bool:
    """Check whether one character is permitted in a product name.

    Args:
        character: Unicode character to validate.

    Returns:
        ``True`` for letters, numbers, spaces, and SRS-approved punctuation.
    """
    return (
        character == " "
        or character in "-'.&()"
        or unicodedata.category(character)[0] in {"L", "N"}
    )

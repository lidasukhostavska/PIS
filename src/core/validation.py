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
    normalized = value.strip()
    valid = minimum <= len(normalized) <= maximum
    if valid and character_is_allowed is not None:
        valid = all(character_is_allowed(char) for char in normalized)
    if not valid:
        raise validation_error(field, message)
    return normalized


def is_product_name_character(character: str) -> bool:
    return (
        character == " "
        or character in "-'.&()"
        or unicodedata.category(character)[0] in {"L", "N"}
    )

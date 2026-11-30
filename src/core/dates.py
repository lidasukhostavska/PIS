"""Timezone-aware expiration-date calculations."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo


def expiration_has_passed(
    expiration_date: date | None,
    system_timezone: ZoneInfo,
    *,
    now: datetime | None = None,
) -> bool:
    """Determine whether a product's expiration date has passed locally.

    Args:
        expiration_date: Product expiration date, or ``None`` for no expiry.
        system_timezone: Configured timezone used to evaluate the calendar day.
        now: Optional current time for deterministic evaluation.

    Returns:
        ``True`` only after local midnight following the expiration date.
    """
    if expiration_date is None:
        return False
    current_time = now or datetime.now(system_timezone)
    return current_time.astimezone(system_timezone).date() > expiration_date

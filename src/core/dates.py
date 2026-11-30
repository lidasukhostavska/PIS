from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo


def expiration_has_passed(
    expiration_date: date | None,
    system_timezone: ZoneInfo,
    *,
    now: datetime | None = None,
) -> bool:
    if expiration_date is None:
        return False
    current_time = now or datetime.now(system_timezone)
    return current_time.astimezone(system_timezone).date() > expiration_date

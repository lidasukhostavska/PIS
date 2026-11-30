"""Application settings and deployment-specific defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the inventory application.

    Attributes:
        system_timezone: IANA timezone used for expiration-date calculations.
        product_name_collation: Locale/collation selector for catalog sorting.
        database_path: SQLite file used for persistent application data.
        admin_bearer_token: Configured token accepted by protected Admin routes.
    """

    system_timezone: str = field(
        default_factory=lambda: os.getenv("SYSTEM_TIMEZONE", "Europe/Kyiv")
    )
    product_name_collation: str = field(
        default_factory=lambda: os.getenv("PRODUCT_NAME_COLLATION", "C")
    )
    database_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("DATABASE_PATH", "data/inventory.sqlite3")
        )
    )
    admin_bearer_token: str | None = field(
        default_factory=lambda: os.getenv("ADMIN_BEARER_TOKEN", "dev-admin-token")
    )

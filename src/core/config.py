from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    system_timezone: str = field(
        default_factory=lambda: os.getenv("SYSTEM_TIMEZONE", "UTC")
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
        default_factory=lambda: os.getenv("ADMIN_BEARER_TOKEN")
    )

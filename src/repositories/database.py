from __future__ import annotations

import sqlite3
from pathlib import Path

from src.core.config import Settings


def get_connection(
    database_path: Path | None = None,
    *,
    settings: Settings | None = None,
) -> sqlite3.Connection:
    path = database_path or (settings or Settings()).database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_schema(connection: sqlite3.Connection) -> None:
    raise NotImplementedError("SQLite schema setup is not implemented yet.")

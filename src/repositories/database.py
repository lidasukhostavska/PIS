"""SQLite connection lifecycle, transaction, and schema utilities."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from src.core.config import Settings
from src.core.exceptions import PersistenceUnavailableError
from src.core.logger import log_event


def get_connection(
    database_path: Path | None = None,
    *,
    settings: Settings | None = None,
) -> sqlite3.Connection:
    """Open a configured SQLite connection with integrity pragmas enabled.

    Args:
        database_path: Explicit database file path, if supplied.
        settings: Application settings used when no explicit path is supplied.

    Returns:
        An open SQLite connection with row mappings and foreign keys enabled.

    Raises:
        sqlite3.Error: If SQLite cannot open or configure the database.
        OSError: If the database directory cannot be created.
    """
    path = database_path or (settings or Settings()).database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5.0)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
    except sqlite3.Error:
        connection.close()
        raise
    return connection


@contextmanager
def database_connection(
    settings: Settings,
    operation: str,
) -> Generator[sqlite3.Connection, None, None]:
    """Yield a connection and map low-level persistence failures safely.

    Args:
        settings: Runtime settings identifying the database file.
        operation: Safe operation name used for structured error logging.

    Yields:
        An open SQLite connection, closed when the context exits.

    Raises:
        PersistenceUnavailableError: If opening or using SQLite fails.
    """
    connection: sqlite3.Connection | None = None
    try:
        connection = get_connection(settings=settings)
        yield connection
    except (sqlite3.Error, OSError) as error:
        log_event(
            logging.ERROR,
            "persistence_error",
            component="database",
            operation=operation,
            error_type=type(error).__name__,
        )
        raise PersistenceUnavailableError from None
    finally:
        if connection is not None:
            connection.close()


@contextmanager
def transaction(connection: sqlite3.Connection) -> Generator[None, None, None]:
    """Commit a complete unit of work or roll it back on any failure.

    Args:
        connection: Open SQLite connection participating in the transaction.

    Yields:
        Control to the caller while the transaction is active.

    Raises:
        BaseException: Re-raised after the active transaction is rolled back.
    """
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create inventory, category, idempotency, and snapshot tables.

    Args:
        connection: Connection on which schema creation should run.

    Note:
        Constraints enforce category references, valid quantities, and the
        SRS stock-status vocabulary at the persistence boundary.
    """
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 50),
            name_key TEXT NOT NULL UNIQUE
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 100),
            price TEXT NOT NULL CHECK(
                CAST(price AS REAL) > 0
                AND (
                    instr(price, '.') = 0
                    OR length(substr(price, instr(price, '.') + 1)) <= 2
                )
            ),
            quantity_in_stock INTEGER NOT NULL CHECK(quantity_in_stock >= 0),
            category_id TEXT NOT NULL
                REFERENCES categories(id) ON DELETE RESTRICT,
            expiration_date TEXT NULL CHECK(
                expiration_date IS NULL
                OR (
                    length(expiration_date) = 10
                    AND date(expiration_date) IS NOT NULL
                    AND date(expiration_date) = expiration_date
                )
            ),
            stock_status TEXT NOT NULL CHECK(
                stock_status IN ('Out of Stock', 'Running Low', 'Available')
            ),
            version INTEGER NOT NULL CHECK(version >= 1),
            last_modified TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS idempotency_records (
            operation_scope TEXT NOT NULL,
            key_hash TEXT NOT NULL,
            request_hash TEXT NOT NULL,
            response_body TEXT NOT NULL,
            PRIMARY KEY (operation_scope, key_hash)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS catalog_snapshots (
            snapshot_token TEXT PRIMARY KEY,
            query_hash TEXT NOT NULL,
            products_json TEXT NOT NULL
        )
        """
    )

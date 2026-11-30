"""SQLite persistence operations for managed product categories."""

from __future__ import annotations

import sqlite3
from uuid import uuid4

from src.core.config import Settings
from src.core.exceptions import (
    CategoryInUseError,
    CategoryNameExistsError,
    CategoryNotFoundError,
)
from src.models.schemas import Category, CategoryCreateRequest
from src.repositories.database import database_connection, transaction
from src.repositories.idempotency_repo import (
    canonical_request_hash,
    find_idempotent_response,
    save_idempotent_response,
)


class CategoryRepository:
    """Read, create, and delete categories using atomic SQLite transactions."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Create a category repository.

        Args:
            settings: Runtime settings selecting the SQLite database.
        """
        self.settings = settings or Settings()

    def list_categories(self) -> list[Category]:
        """Return categories in their stable insertion order.

        Returns:
            All stored category records.
        """
        with database_connection(self.settings, "list_categories") as connection:
            rows = connection.execute(
                "SELECT id, name FROM categories ORDER BY rowid"
            ).fetchall()
            return [Category(id=row["id"], name=row["name"]) for row in rows]

    def create_category(
        self,
        request: CategoryCreateRequest,
        idempotency_key: str,
    ) -> tuple[Category, bool]:
        """Create a category or replay its original idempotent response.

        Args:
            request: Validated category name; service validation trims it.
            idempotency_key: Normalized request key scoped to category creation.

        Returns:
            The created category and whether the response was replayed.

        Raises:
            CategoryNameExistsError: If a case-insensitive duplicate exists.
            IdempotencyKeyReuseError: If the key belongs to a different payload.
            PersistenceUnavailableError: If the transaction cannot complete.
        """
        name = request.name.strip()
        category_id = str(uuid4())
        payload_hash = canonical_request_hash(request)
        operation_scope = "POST:/admin/categories"
        with database_connection(self.settings, "create_category") as connection:
            try:
                with transaction(connection):
                    replay = find_idempotent_response(
                        connection,
                        operation_scope,
                        idempotency_key,
                        payload_hash,
                    )
                    if replay is not None:
                        return Category.model_validate_json(replay), True
                    connection.execute(
                        """
                        INSERT INTO categories (id, name, name_key)
                        VALUES (?, ?, ?)
                        """,
                        (category_id, name, name.casefold()),
                    )
                    category = Category(id=category_id, name=name)
                    save_idempotent_response(
                        connection,
                        operation_scope,
                        idempotency_key,
                        payload_hash,
                        category.model_dump_json(by_alias=True),
                    )
            except sqlite3.IntegrityError as error:
                if "categories.name_key" in str(error):
                    raise CategoryNameExistsError from None
                raise
        return category, False

    def delete_category(self, category_id: str) -> None:
        """Delete a category only when no products are assigned to it.

        Args:
            category_id: Identifier of the category to delete.

        Raises:
            CategoryNotFoundError: If the category does not exist.
            CategoryInUseError: If one or more products reference the category.
            PersistenceUnavailableError: If the transaction cannot complete.
        """
        with database_connection(self.settings, "delete_category") as connection:
            with transaction(connection):
                exists = connection.execute(
                    "SELECT 1 FROM categories WHERE id = ?",
                    (category_id,),
                ).fetchone()
                if exists is None:
                    raise CategoryNotFoundError
                affected_count = connection.execute(
                    "SELECT COUNT(*) FROM products WHERE category_id = ?",
                    (category_id,),
                ).fetchone()[0]
                if affected_count:
                    raise CategoryInUseError(affected_count)
                connection.execute(
                    "DELETE FROM categories WHERE id = ?",
                    (category_id,),
                )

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


class CategoryRepository:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()

    def list_categories(self) -> list[Category]:
        with database_connection(self.settings, "list_categories") as connection:
            rows = connection.execute(
                "SELECT id, name FROM categories ORDER BY rowid"
            ).fetchall()
            return [Category(id=row["id"], name=row["name"]) for row in rows]

    def create_category(self, request: CategoryCreateRequest) -> Category:
        name = request.name.strip()
        category_id = str(uuid4())
        with database_connection(self.settings, "create_category") as connection:
            try:
                with transaction(connection):
                    connection.execute(
                        """
                        INSERT INTO categories (id, name, name_key)
                        VALUES (?, ?, ?)
                        """,
                        (category_id, name, name.casefold()),
                    )
            except sqlite3.IntegrityError as error:
                if "categories.name_key" in str(error):
                    raise CategoryNameExistsError from None
                raise
        return Category(id=category_id, name=name)

    def delete_category(self, category_id: str) -> None:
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

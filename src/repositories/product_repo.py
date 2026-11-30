from __future__ import annotations

import sqlite3
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from src.core.config import Settings
from src.core.exceptions import (
    CategoryNotFoundError,
    ProductNotFoundError,
    ProductVersionConflictError,
)
from src.models.schemas import Product, ProductCreateRequest, ProductUpdateRequest
from src.models.schemas import StockStatus
from src.repositories.database import database_connection, transaction


class ProductRepository:
    _product_select = """
        SELECT p.*, c.name AS category_name
        FROM products AS p
        JOIN categories AS c ON c.id = p.category_id
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()

    def list_products(self) -> list[Product]:
        with database_connection(self.settings, "list_products") as connection:
            rows = connection.execute(
                f"{self._product_select} ORDER BY p.rowid"
            ).fetchall()
            return [self._to_product(row) for row in rows]

    def get_product(self, product_id: str) -> Product:
        with database_connection(self.settings, "get_product") as connection:
            row = connection.execute(
                f"{self._product_select} WHERE p.id = ?",
                (product_id,),
            ).fetchone()
            if row is None:
                raise ProductNotFoundError
            return self._to_product(row)

    def create_product(
        self,
        request: ProductCreateRequest,
        stock_status: StockStatus,
        last_modified: datetime,
    ) -> Product:
        product_id = str(uuid4())
        with database_connection(self.settings, "create_product") as connection:
            with transaction(connection):
                category_exists = connection.execute(
                    "SELECT 1 FROM categories WHERE id = ?",
                    (str(request.category_id),),
                ).fetchone()
                if category_exists is None:
                    raise CategoryNotFoundError
                connection.execute(
                    """
                    INSERT INTO products (
                        id, name, price, quantity_in_stock, category_id,
                        expiration_date, stock_status, version, last_modified
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        product_id,
                        request.name,
                        format(request.price, "f"),
                        request.quantity_in_stock,
                        str(request.category_id),
                        (
                            request.expiration_date.isoformat()
                            if request.expiration_date is not None
                            else None
                        ),
                        stock_status.value,
                        last_modified.isoformat(),
                    ),
                )
                row = connection.execute(
                    f"{self._product_select} WHERE p.id = ?",
                    (product_id,),
                ).fetchone()
                if row is None:
                    raise RuntimeError("Inserted product could not be read.")
                product = self._to_product(row)
            return product

    def update_product(
        self,
        product_id: str,
        request: ProductUpdateRequest,
        stock_status: StockStatus,
        last_modified: datetime,
    ) -> Product:
        with database_connection(self.settings, "update_product") as connection:
            with transaction(connection):
                current = connection.execute(
                    "SELECT version FROM products WHERE id = ?",
                    (product_id,),
                ).fetchone()
                if current is None:
                    raise ProductNotFoundError
                if current["version"] != request.version:
                    raise ProductVersionConflictError

                category_exists = connection.execute(
                    "SELECT 1 FROM categories WHERE id = ?",
                    (str(request.category_id),),
                ).fetchone()
                if category_exists is None:
                    raise CategoryNotFoundError
                update_result = connection.execute(
                    """
                    UPDATE products
                    SET name = ?, price = ?, quantity_in_stock = ?,
                        category_id = ?, expiration_date = ?, stock_status = ?,
                        version = version + 1, last_modified = ?
                    WHERE id = ? AND version = ?
                    """,
                    (
                        request.name,
                        format(request.price, "f"),
                        request.quantity_in_stock,
                        str(request.category_id),
                        (
                            request.expiration_date.isoformat()
                            if request.expiration_date is not None
                            else None
                        ),
                        stock_status.value,
                        last_modified.isoformat(),
                        product_id,
                        request.version,
                    ),
                )
                if update_result.rowcount != 1:
                    raise ProductVersionConflictError
                row = connection.execute(
                    f"{self._product_select} WHERE p.id = ?",
                    (product_id,),
                ).fetchone()
                if row is None:
                    raise ProductNotFoundError
                product = self._to_product(row)
            return product

    def delete_product(self, product_id: str) -> None:
        with database_connection(self.settings, "delete_product") as connection:
            with transaction(connection):
                result = connection.execute(
                    "DELETE FROM products WHERE id = ?",
                    (product_id,),
                )
                if result.rowcount != 1:
                    raise ProductNotFoundError

    @staticmethod
    def _to_product(row: sqlite3.Row) -> Product:
        return Product(
            id=row["id"],
            name=row["name"],
            price=Decimal(row["price"]),
            quantityInStock=row["quantity_in_stock"],
            category={"id": row["category_id"], "name": row["category_name"]},
            expirationDate=(
                date.fromisoformat(row["expiration_date"])
                if row["expiration_date"] is not None
                else None
            ),
            stockStatus=StockStatus(row["stock_status"]),
            expired=False,
            version=row["version"],
            lastModified=datetime.fromisoformat(row["last_modified"]),
        )

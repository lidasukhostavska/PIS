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
from src.models.schemas import (
    Product,
    ProductCreateRequest,
    ProductUpdateRequest,
    StockStatus,
)
from src.repositories.database import database_connection, transaction
from src.repositories.idempotency_repo import (
    canonical_request_hash,
    find_idempotent_response,
    save_idempotent_response,
)


class ProductRepository:
    _product_select = """
        SELECT p.*, c.name AS category_name
        FROM products AS p
        JOIN categories AS c ON c.id = p.category_id
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()

    def list_products(
        self,
        *,
        expiration_date_range: tuple[date, date] | None = None,
    ) -> list[Product]:
        with database_connection(self.settings, "list_products") as connection:
            query = self._product_select
            parameters: tuple[str, ...] = ()
            if expiration_date_range is not None:
                start_date, end_date = expiration_date_range
                query += " WHERE p.expiration_date BETWEEN ? AND ?"
                parameters = (start_date.isoformat(), end_date.isoformat())
            rows = connection.execute(
                f"{query} ORDER BY p.rowid",
                parameters,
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
        idempotency_key: str,
    ) -> tuple[Product, bool]:
        product_id = str(uuid4())
        payload_hash = canonical_request_hash(request)
        operation_scope = "POST:/admin/products"
        with database_connection(self.settings, "create_product") as connection:
            with transaction(connection):
                replay = find_idempotent_response(
                    connection,
                    operation_scope,
                    idempotency_key,
                    payload_hash,
                )
                if replay is not None:
                    return Product.model_validate_json(replay), True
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
                save_idempotent_response(
                    connection,
                    operation_scope,
                    idempotency_key,
                    payload_hash,
                    product.model_dump_json(by_alias=True),
                )
            return product, False

    def update_product(
        self,
        product_id: str,
        request: ProductUpdateRequest,
        stock_status: StockStatus,
        last_modified: datetime,
        idempotency_key: str,
    ) -> tuple[Product, bool]:
        payload_hash = canonical_request_hash(request)
        operation_scope = f"PUT:/admin/products/{product_id}"
        with database_connection(self.settings, "update_product") as connection:
            with transaction(connection):
                replay = find_idempotent_response(
                    connection,
                    operation_scope,
                    idempotency_key,
                    payload_hash,
                )
                if replay is not None:
                    return Product.model_validate_json(replay), True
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
                save_idempotent_response(
                    connection,
                    operation_scope,
                    idempotency_key,
                    payload_hash,
                    product.model_dump_json(by_alias=True),
                )
            return product, False

    def get_idempotent_update(
        self,
        product_id: str,
        request: ProductUpdateRequest,
        idempotency_key: str,
    ) -> Product | None:
        with database_connection(
            self.settings, "get_idempotent_product_update"
        ) as connection:
            response_body = find_idempotent_response(
                connection,
                f"PUT:/admin/products/{product_id}",
                idempotency_key,
                canonical_request_hash(request),
            )
        if response_body is None:
            return None
        return Product.model_validate_json(response_body)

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
            daysUntilExpiration=None,
            version=row["version"],
            lastModified=datetime.fromisoformat(row["last_modified"]),
        )

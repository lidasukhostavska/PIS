from __future__ import annotations

import json
from uuid import uuid4

from src.core.config import Settings
from src.models.schemas import Product
from src.repositories.database import database_connection, transaction


class CatalogRepository:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()

    def create_snapshot(self, query_hash: str, products: list[Product]) -> str:
        token = str(uuid4())
        serialized_products = json.dumps(
            [
                product.model_dump(mode="json", by_alias=True)
                for product in products
            ],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        with database_connection(self.settings, "create_catalog_snapshot") as connection:
            with transaction(connection):
                connection.execute(
                    """
                    INSERT INTO catalog_snapshots (
                        snapshot_token, query_hash, products_json
                    ) VALUES (?, ?, ?)
                    """,
                    (token, query_hash, serialized_products),
                )
        return token

    def get_snapshot(self, token: str) -> tuple[str, list[Product]] | None:
        with database_connection(self.settings, "get_catalog_snapshot") as connection:
            row = connection.execute(
                """
                SELECT query_hash, products_json
                FROM catalog_snapshots
                WHERE snapshot_token = ?
                """,
                (token,),
            ).fetchone()
        if row is None:
            return None
        return (
            str(row["query_hash"]),
            [
                Product.model_validate(product)
                for product in json.loads(row["products_json"])
            ],
        )

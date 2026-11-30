from __future__ import annotations

from uuid import UUID

from src.models.schemas import (
    CatalogPage,
    CatalogSort,
    CategoryCollection,
    StockStatus,
)


class CatalogService:
    def list_products(
        self,
        *,
        page: int,
        page_size: int,
        category_id: UUID | None,
        stock_status: StockStatus | None,
        sort: CatalogSort,
        search: str | None,
        snapshot_token: str | None,
    ) -> CatalogPage:
        raise NotImplementedError("Catalog query logic is not implemented yet.")

    def list_categories(self) -> CategoryCollection:
        raise NotImplementedError("Catalog query logic is not implemented yet.")

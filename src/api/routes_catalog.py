from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from src.api.dependencies import get_catalog_service
from src.api.responses import error_responses
from src.models.schemas import (
    CatalogPage,
    CatalogSort,
    CategoryCollection,
    StockStatus,
)
from src.services.catalog_service import CatalogService

router = APIRouter(prefix="/catalog", tags=["Catalog"])


@router.get(
    "/products",
    response_model=CatalogPage,
    operation_id="listCatalogProducts",
    responses=error_responses(400, 503),
    openapi_extra={"security": []},
)
def list_catalog_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=20, alias="pageSize"),
    category_id: UUID | None = Query(default=None, alias="categoryId"),
    stock_status: StockStatus | None = Query(default=None, alias="stockStatus"),
    sort: CatalogSort = Query(
        default=CatalogSort.NAME_ASC,
        json_schema_extra={"default": CatalogSort.NAME_ASC.value},
    ),
    search: str | None = Query(
        default=None,
        description=(
            "Trimmed, case-insensitive substring matched against product names "
            "after expired products are excluded."
        ),
    ),
    snapshot_token: str | None = Query(
        default=None,
        alias="snapshotToken",
        min_length=1,
        description=(
            "Opaque token to preserve the same result snapshot while navigating "
            "pages with unchanged filters and sort."
        ),
    ),
    service: CatalogService = Depends(get_catalog_service),
) -> CatalogPage:
    return service.list_products(
        page=page,
        page_size=page_size,
        category_id=category_id,
        stock_status=stock_status,
        sort=sort,
        search=search,
        snapshot_token=snapshot_token,
    )


@router.get(
    "/categories",
    response_model=CategoryCollection,
    operation_id="listCatalogCategories",
    responses=error_responses(400, 503),
    openapi_extra={"security": []},
)
def list_catalog_categories(
    service: CatalogService = Depends(get_catalog_service),
) -> CategoryCollection:
    return service.list_categories()

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from src.api.dependencies import get_category_service, get_product_service
from src.models.schemas import (
    AppliedCatalogFilters,
    CatalogEmptyState,
    CatalogPage,
    CatalogSort,
    CategoryCollection,
    StockStatus,
)
from src.services.category_service import CategoryService
from src.services.product_service import ProductService

router = APIRouter(prefix="/catalog", tags=["Catalog"])


@router.get("/products", response_model=CatalogPage, operation_id="listCatalogProducts")
def list_catalog_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=20, alias="pageSize"),
    category_id: UUID | None = Query(default=None, alias="categoryId"),
    stock_status: StockStatus | None = Query(default=None, alias="stockStatus"),
    sort: CatalogSort = Query(default=CatalogSort.NAME_ASC),
    search: str | None = Query(default=None),
    snapshot_token: str | None = Query(default=None, alias="snapshotToken"),
    service: ProductService = Depends(get_product_service),
) -> CatalogPage:
    if any(not product.expired for product in service.list_products()):
        raise NotImplementedError(
            "Guest catalog filtering and pagination belong to FEATURE-004."
        )
    filtered = category_id is not None or stock_status is not None
    empty_state = (
        CatalogEmptyState(
            message="No products match the selected filters.",
            clearFiltersAvailable=True,
        )
        if filtered
        else None
    )
    return CatalogPage(
        items=[],
        page=page,
        pageSize=page_size,
        totalItems=0,
        totalPages=0,
        snapshotToken=snapshot_token or "catalog-phase3",
        appliedFilters=AppliedCatalogFilters(
            categoryId=category_id,
            stockStatus=stock_status,
            search=search.strip() if search is not None else None,
            sort=sort,
        ),
        emptyState=empty_state,
    )


@router.get(
    "/categories",
    response_model=CategoryCollection,
    operation_id="listCatalogCategories",
)
def list_catalog_categories(
    service: CategoryService = Depends(get_category_service),
) -> CategoryCollection:
    items = service.list_categories()
    return CategoryCollection(items=items, totalItems=len(items))

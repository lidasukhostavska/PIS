from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ApiSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class StockStatus(str, Enum):
    OUT_OF_STOCK = "Out of Stock"
    RUNNING_LOW = "Running Low"
    AVAILABLE = "Available"


class CatalogSort(str, Enum):
    NAME_ASC = "nameAsc"
    NAME_DESC = "nameDesc"
    PRICE_ASC = "priceAsc"
    PRICE_DESC = "priceDesc"


class Category(ApiSchema):
    id: UUID
    name: str = Field(min_length=1, max_length=50)


class CategoryCreateRequest(ApiSchema):
    name: str = Field(min_length=1, max_length=50)


class Product(ApiSchema):
    id: UUID
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category: Category
    expiration_date: date | None = Field(alias="expirationDate")
    stock_status: StockStatus = Field(alias="stockStatus")
    expired: bool
    version: int = Field(ge=1)
    last_modified: datetime = Field(alias="lastModified")


class CatalogProduct(ApiSchema):
    id: UUID
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    category: Category
    stock_status: StockStatus = Field(alias="stockStatus")


class ProductCreateRequest(ApiSchema):
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category_id: UUID = Field(alias="categoryId")
    expiration_date: date | None = Field(default=None, alias="expirationDate")


class ProductUpdateRequest(ApiSchema):
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category_id: UUID = Field(alias="categoryId")
    expiration_date: date | None = Field(alias="expirationDate")
    version: int = Field(ge=1)


class ProductCollection(ApiSchema):
    items: list[Product]
    total_items: int = Field(alias="totalItems", ge=0)


class CategoryCollection(ApiSchema):
    items: list[Category]
    total_items: int = Field(alias="totalItems", ge=0)


class AppliedCatalogFilters(ApiSchema):
    category_id: UUID | None = Field(default=None, alias="categoryId")
    stock_status: StockStatus | None = Field(default=None, alias="stockStatus")
    search: str | None = None
    sort: CatalogSort


class CatalogEmptyState(ApiSchema):
    message: Literal["No products match the selected filters."]
    clear_filters_available: Literal[True] = Field(alias="clearFiltersAvailable")


class CatalogPage(ApiSchema):
    items: list[CatalogProduct] = Field(max_length=20)
    page: int = Field(ge=1)
    page_size: int = Field(alias="pageSize", ge=1, le=20)
    total_items: int = Field(alias="totalItems", ge=0)
    total_pages: int = Field(alias="totalPages", ge=0)
    snapshot_token: str = Field(alias="snapshotToken", min_length=1)
    applied_filters: AppliedCatalogFilters = Field(alias="appliedFilters")
    empty_state: CatalogEmptyState | None = Field(alias="emptyState")


class ValidationErrorItem(ApiSchema):
    field: str
    message: str


class ApiError(ApiSchema):
    code: str
    title: str
    status: int
    detail: str
    errors: list[ValidationErrorItem] | None = None
    affected_product_count: int | None = Field(default=None, alias="affectedProductCount", ge=0)

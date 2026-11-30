from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
)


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

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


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

    @field_serializer("price", when_used="json")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class CatalogProduct(ApiSchema):
    id: UUID
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    category: Category
    stock_status: StockStatus = Field(alias="stockStatus")

    @field_serializer("price", when_used="json")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class ProductCreateRequest(ApiSchema):
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category_id: UUID = Field(alias="categoryId")
    expiration_date: date | None = Field(default=None, alias="expirationDate")

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("price")
    @classmethod
    def price_must_be_finite(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("Price must be a finite number.")
        if value.as_tuple().exponent < -2:
            raise ValueError("Price must have at most two decimal places.")
        return value

    @field_validator("expiration_date", mode="before")
    @classmethod
    def expiration_date_must_be_iso_calendar_date(cls, value: object) -> object:
        return _validate_expiration_date(value)


class ProductUpdateRequest(ApiSchema):
    name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category_id: UUID = Field(alias="categoryId")
    expiration_date: date | None = Field(alias="expirationDate")
    version: int = Field(ge=1)

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("price")
    @classmethod
    def price_must_be_finite(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("Price must be a finite number.")
        if value.as_tuple().exponent < -2:
            raise ValueError("Price must have at most two decimal places.")
        return value

    @field_validator("expiration_date", mode="before")
    @classmethod
    def expiration_date_must_be_iso_calendar_date(cls, value: object) -> object:
        return _validate_expiration_date(value)


def _validate_expiration_date(value: object) -> object:
    if value is None:
        return None
    if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
        raise ValueError("Must be a valid calendar date in YYYY-MM-DD format.")
    try:
        date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(
            "Must be a valid calendar date in YYYY-MM-DD format."
        ) from error
    return value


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

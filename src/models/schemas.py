from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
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


ExpirationDate = Annotated[date | None, BeforeValidator(_validate_expiration_date)]


class Category(ApiSchema):
    id: UUID
    name: str = Field(min_length=1)


class CategoryCreateRequest(ApiSchema):
    name: str = Field(min_length=1)

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class Product(ApiSchema):
    id: UUID
    name: str = Field(min_length=1)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category: Category
    expiration_date: date | None = Field(alias="expirationDate")
    stock_status: StockStatus = Field(alias="stockStatus")
    expired: bool
    days_until_expiration: int | None = Field(
        alias="daysUntilExpiration",
        json_schema_extra={"readOnly": True},
    )
    version: int = Field(ge=1)
    last_modified: datetime = Field(alias="lastModified")

    @field_serializer("price", when_used="json")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class CatalogProduct(ApiSchema):
    id: UUID
    name: str = Field(min_length=1)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    category: Category
    stock_status: StockStatus = Field(alias="stockStatus")

    @field_serializer("price", when_used="json")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class ProductWriteRequest(ApiSchema):
    name: str = Field(min_length=1)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category_id: UUID = Field(alias="categoryId")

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

class ProductCreateRequest(ProductWriteRequest):
    expiration_date: ExpirationDate = Field(default=None, alias="expirationDate")


class ProductUpdateRequest(ProductWriteRequest):
    expiration_date: ExpirationDate = Field(alias="expirationDate")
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
    code: Literal[
        "VALIDATION_ERROR",
        "AUTHENTICATION_REQUIRED",
        "ACCESS_DENIED",
        "PRODUCT_NOT_FOUND",
        "RESOURCE_NOT_FOUND",
        "VERSION_CONFLICT",
        "CATEGORY_IN_USE",
        "CATEGORY_NAME_EXISTS",
        "IDEMPOTENCY_KEY_REUSE",
        "PERSISTENCE_UNAVAILABLE",
    ]
    title: str
    status: Literal[400, 401, 403, 404, 409, 503]
    detail: str
    errors: list[ValidationErrorItem] | None = None
    affected_product_count: int | None = Field(
        default=None,
        alias="affectedProductCount",
        ge=1,
    )

"""Typed request and response models for the REST API contract."""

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
    """Base model that forbids unknown fields and accepts contract aliases."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class StockStatus(str, Enum):
    """Calculated product availability serialized with SRS glossary values."""

    OUT_OF_STOCK = "Out of Stock"
    LOW_STOCK = "Running Low"
    AVAILABLE = "Available"


class CatalogSort(str, Enum):
    """Supported deterministic sort orders for the Guest catalog."""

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
    """Category attached to a product or exposed as a filter choice.

    Attributes:
        id: Stable category identifier.
        name: Trimmed, non-empty category name.
    """

    id: UUID
    name: str = Field(min_length=1)


class CategoryCreateRequest(ApiSchema):
    """Admin request to create a category.

    Attributes:
        name: Category name, trimmed before length and uniqueness validation.
    """

    name: str = Field(min_length=1)

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        """Trim a string category name before Pydantic field validation.

        Args:
            value: Raw value supplied for the category name.

        Returns:
            Trimmed string input, or the unchanged value for type validation.
        """
        return value.strip() if isinstance(value, str) else value


class Product(ApiSchema):
    """Admin product representation, including computed inventory metadata.

    Attributes:
        id: Stable product identifier.
        name: Validated product name.
        price: Positive currency value with at most two decimal places.
        quantity_in_stock: Non-negative inventory quantity.
        category: Product's current category.
        expiration_date: Optional calendar expiration date.
        stock_status: Calculated status based on quantity in stock.
        expired: Computed local-date expiration state.
        days_until_expiration: Signed days remaining; read-only and null without
            an expiration date.
        version: Optimistic-lock version used for updates.
        last_modified: Server-generated timestamp for the latest committed write.
    """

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
        """Serialize the validated decimal price as a JSON number.

        Args:
            value: Positive price stored as a decimal.

        Returns:
            The numeric JSON representation of the price.
        """
        return float(value)


class CatalogProduct(ApiSchema):
    """Guest-safe product view that excludes Admin-only expiration fields.

    Attributes:
        id: Stable product identifier.
        name: Product display name.
        price: Positive currency value.
        category: Product's current category.
        stock_status: Calculated public stock status.
    """

    id: UUID
    name: str = Field(min_length=1)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    category: Category
    stock_status: StockStatus = Field(alias="stockStatus")

    @field_serializer("price", when_used="json")
    def serialize_price(self, value: Decimal) -> float:
        """Serialize the validated decimal price as a JSON number.

        Args:
            value: Positive price stored as a decimal.

        Returns:
            The numeric JSON representation of the price.
        """
        return float(value)


class ProductWriteRequest(ApiSchema):
    """Shared validated fields accepted when creating or updating a product.

    Attributes:
        name: Trimmed product name, limited to 1 through 100 allowed characters.
        price: Positive finite currency amount with at most two decimal places.
        quantity_in_stock: Non-negative stock quantity.
        category_id: Identifier of an existing category.
    """

    name: str = Field(min_length=1)
    price: Decimal = Field(gt=Decimal("0"), multiple_of=Decimal("0.01"))
    quantity_in_stock: int = Field(alias="quantityInStock", ge=0)
    category_id: UUID = Field(alias="categoryId")

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        """Trim a product name before applying its field constraints.

        Args:
            value: Raw value submitted for the product name.

        Returns:
            Trimmed string input, or the unchanged value for type validation.
        """
        return value.strip() if isinstance(value, str) else value

    @field_validator("price")
    @classmethod
    def price_must_be_finite(cls, value: Decimal) -> Decimal:
        """Reject non-finite amounts and precision beyond currency cents.

        Args:
            value: Parsed decimal price.

        Returns:
            A finite decimal with no more than two fractional digits.

        Raises:
            ValueError: If the value is non-finite or has excess precision.
        """
        if not value.is_finite():
            raise ValueError("Price must be a finite number.")
        if value.as_tuple().exponent < -2:
            raise ValueError("Price must have at most two decimal places.")
        return value


class ProductCreateRequest(ProductWriteRequest):
    """Admin request to create a product with an optional expiration date.

    Attributes:
        expiration_date: Optional calendar date in strict ``YYYY-MM-DD`` form.
    """

    expiration_date: ExpirationDate = Field(default=None, alias="expirationDate")


class ProductUpdateRequest(ProductWriteRequest):
    """Admin request to replace product fields using optimistic locking.

    Attributes:
        expiration_date: Optional calendar date in strict ``YYYY-MM-DD`` form.
        version: Product version observed when the Admin began editing.
    """

    expiration_date: ExpirationDate = Field(alias="expirationDate")
    version: int = Field(ge=1)


class ProductCollection(ApiSchema):
    """Collection response for Admin inventory product listings.

    Attributes:
        items: Matching Admin product representations.
        total_items: Number of products in the response.
    """

    items: list[Product]
    total_items: int = Field(alias="totalItems", ge=0)


class CategoryCollection(ApiSchema):
    """Collection response for category listings.

    Attributes:
        items: Available category representations.
        total_items: Number of categories in the response.
    """

    items: list[Category]
    total_items: int = Field(alias="totalItems", ge=0)


class AppliedCatalogFilters(ApiSchema):
    """Normalized filters and sort applied to a Guest catalog request.

    Attributes:
        category_id: Selected category, if any.
        stock_status: Selected calculated status, if any.
        search: Normalized product-name query, if any.
        sort: Effective catalog sort order.
    """

    category_id: UUID | None = Field(default=None, alias="categoryId")
    stock_status: StockStatus | None = Field(default=None, alias="stockStatus")
    search: str | None = None
    sort: CatalogSort


class CatalogEmptyState(ApiSchema):
    """Explicit Guest UI state when a filtered result set is empty.

    Attributes:
        message: Contract-defined empty-state message.
        clear_filters_available: Always true for this response state.
    """

    message: Literal["No products match the selected filters."]
    clear_filters_available: Literal[True] = Field(alias="clearFiltersAvailable")


class CatalogPage(ApiSchema):
    """One stable page of eligible Guest catalog products.

    Attributes:
        items: At most 20 Guest-safe product representations.
        page: One-based current page.
        page_size: Requested page size, limited to 20.
        total_items: Number of products matching the applied query.
        total_pages: Page count for the matching result set.
        snapshot_token: Token preserving results during page navigation.
        applied_filters: Normalized query filters and sort order.
        empty_state: Optional state for an empty filtered result set.
    """

    items: list[CatalogProduct] = Field(max_length=20)
    page: int = Field(ge=1)
    page_size: int = Field(alias="pageSize", ge=1, le=20)
    total_items: int = Field(alias="totalItems", ge=0)
    total_pages: int = Field(alias="totalPages", ge=0)
    snapshot_token: str = Field(alias="snapshotToken", min_length=1)
    applied_filters: AppliedCatalogFilters = Field(alias="appliedFilters")
    empty_state: CatalogEmptyState | None = Field(alias="emptyState")


class ValidationErrorItem(ApiSchema):
    """One field-level validation issue safe to return to an API caller.

    Attributes:
        field: API field name associated with the rejected value.
        message: Actionable validation detail.
    """

    field: str
    message: str


class ApiError(ApiSchema):
    """Stable API error response shared by all REST endpoints.

    Attributes:
        code: Machine-readable error code.
        title: Short human-readable summary.
        status: HTTP status associated with the error.
        detail: Safe explanation of why the request failed.
        errors: Optional field-level validation details.
        affected_product_count: Optional count blocking category deletion.
    """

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

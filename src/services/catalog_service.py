"""Business rules for public catalog filtering, sorting, and pagination."""

from __future__ import annotations

import hashlib
import json
import logging
import unicodedata
from uuid import UUID

from src.core.config import Settings
from src.core.exceptions import ApiErrorException
from src.core.logger import log_event
from src.models.schemas import (
    ApiError,
    CatalogEmptyState,
    CatalogPage,
    CatalogProduct,
    CatalogSort,
    CategoryCollection,
    Product,
    StockStatus,
    ValidationErrorItem,
)
from src.repositories.catalog_repo import CatalogRepository
from src.services.category_service import CategoryService
from src.services.product_service import ProductService


class CatalogService:
    """Build stable, filtered public catalog pages from eligible products."""

    def __init__(
        self,
        product_service: ProductService,
        category_service: CategoryService,
        repository: CatalogRepository,
        settings: Settings,
    ) -> None:
        """Create a catalog service with its domain and persistence dependencies.

        Args:
            product_service: Service that retrieves and evaluates inventory.
            category_service: Service that provides Guest category choices.
            repository: Repository for snapshot persistence.
            settings: Runtime settings controlling collation behavior.
        """
        self.product_service = product_service
        self.category_service = category_service
        self.repository = repository
        self.settings = settings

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
        """Return one deterministic page of non-expired catalog products.

        Args:
            page: One-based page number.
            page_size: Number of products per page, limited by the API to 20.
            category_id: Optional category filter.
            stock_status: Optional calculated stock-status filter.
            sort: Requested name or price ordering.
            search: Optional case-insensitive product-name substring.
            snapshot_token: Token from the first page to preserve result order.

        Returns:
            A catalog page with applied filters and optional empty-state data.

        Raises:
            ApiErrorException: If the snapshot token does not match the query.
        """
        normalized_search = search.strip() if search is not None else None
        if normalized_search == "":
            normalized_search = None
        query_hash = self._query_hash(
            page_size=page_size,
            category_id=category_id,
            stock_status=stock_status,
            sort=sort,
            search=normalized_search,
        )

        if snapshot_token is None:
            products = self._matching_products(
                self.product_service.list_products(),
                category_id=category_id,
                stock_status=stock_status,
                search=normalized_search,
            )
            products = self._sort_products(products, sort)
            snapshot_token = self.repository.create_snapshot(query_hash, products)
        else:
            snapshot = self.repository.get_snapshot(snapshot_token)
            if snapshot is None or snapshot[0] != query_hash:
                raise self._invalid_snapshot()
            products = [
                product
                for product in (
                    self.product_service.evaluate_expiration(item)
                    for item in snapshot[1]
                )
                if not product.expired
            ]

        total_items = len(products)
        total_pages = (total_items + page_size - 1) // page_size
        offset = (page - 1) * page_size
        items = [
            CatalogProduct(
                id=product.id,
                name=product.name,
                price=product.price,
                category=product.category,
                stockStatus=product.stock_status,
            )
            for product in products[offset : offset + page_size]
        ]
        empty_state = (
            CatalogEmptyState(
                message="No products match the selected filters.",
                clearFiltersAvailable=True,
            )
            if total_items == 0
            and (category_id is not None or stock_status is not None)
            else None
        )
        filter_names = [
            key
            for key, value in (
                ("categoryId", category_id),
                ("stockStatus", stock_status),
                ("search", normalized_search),
            )
            if value is not None
        ]
        log_event(
            logging.INFO,
            "catalog_query",
            component="catalog_service",
            operation="list_catalog_products",
            page=page,
            page_size=page_size,
            total_items=total_items,
            filter_names=filter_names,
            sort=sort.value,
            empty_state=empty_state is not None,
        )
        if empty_state is not None:
            log_event(
                logging.INFO,
                "catalog_empty_state",
                component="catalog_service",
                operation="list_catalog_products",
                page=page,
                filter_names=filter_names,
                total_items=0,
            )

        return CatalogPage(
            items=items,
            page=page,
            pageSize=page_size,
            totalItems=total_items,
            totalPages=total_pages,
            snapshotToken=snapshot_token,
            appliedFilters={
                "categoryId": category_id,
                "stockStatus": stock_status,
                "search": normalized_search,
                "sort": sort,
            },
            emptyState=empty_state,
        )

    def list_categories(self) -> CategoryCollection:
        """Return category choices available to Guest catalog filters.

        Returns:
            A collection containing all categories and its item count.
        """
        categories = self.category_service.list_categories()
        return CategoryCollection(items=categories, totalItems=len(categories))

    def _matching_products(
        self,
        products: list[Product],
        *,
        category_id: UUID | None,
        stock_status: StockStatus | None,
        search: str | None,
    ) -> list[Product]:
        name_query = search.casefold() if search is not None else None
        matches: list[Product] = []
        for product in products:
            if product.expired:
                continue
            if category_id is not None and product.category.id != category_id:
                continue
            if stock_status is not None and product.stock_status != stock_status:
                continue
            if name_query is not None and name_query not in product.name.casefold():
                continue
            matches.append(product)
        return matches

    def _sort_products(
        self,
        products: list[Product],
        sort: CatalogSort,
    ) -> list[Product]:
        reverse = sort in {CatalogSort.NAME_DESC, CatalogSort.PRICE_DESC}
        # Sorting by ID first preserves ascending IDs for equal primary values.
        by_id = sorted(products, key=lambda product: str(product.id))
        if sort in {CatalogSort.NAME_ASC, CatalogSort.NAME_DESC}:
            return sorted(
                by_id,
                key=lambda product: self._name_sort_key(product.name),
                reverse=reverse,
            )
        return sorted(
            by_id,
            key=lambda product: product.price,
            reverse=reverse,
        )

    def _name_sort_key(self, name: str) -> str:
        if self.settings.product_name_collation.casefold() in {"c", "posix"}:
            return name.casefold()
        return unicodedata.normalize("NFKD", name).casefold()

    @staticmethod
    def _query_hash(
        *,
        page_size: int,
        category_id: UUID | None,
        stock_status: StockStatus | None,
        sort: CatalogSort,
        search: str | None,
    ) -> str:
        query = {
            "pageSize": page_size,
            "categoryId": str(category_id) if category_id is not None else None,
            "stockStatus": (stock_status.value if stock_status is not None else None),
            "sort": sort.value,
            "search": search.casefold() if search is not None else None,
        }
        canonical = json.dumps(query, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def _invalid_snapshot() -> ApiErrorException:
        return ApiErrorException(
            ApiError(
                code="VALIDATION_ERROR",
                title="Request validation failed",
                status=400,
                detail="The snapshotToken is invalid for the selected catalog query.",
                errors=[
                    ValidationErrorItem(
                        field="snapshotToken",
                        message="Start a new catalog retrieval for changed filters or sort.",
                    )
                ],
            )
        )

"""Business rules for product validation and inventory lifecycle operations."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from src.core.config import Settings
from src.core.dates import expiration_has_passed
from src.core.errors import (
    category_not_found,
    idempotency_key_reuse,
    product_not_found,
    version_conflict,
)
from src.core.exceptions import (
    CategoryNotFoundError,
    IdempotencyKeyReuseError,
    ProductNotFoundError,
    ProductVersionConflictError,
)
from src.core.idempotency import normalize_idempotency_key
from src.core.logger import log_event
from src.core.validation import is_product_name_character, trimmed_text
from src.models.schemas import (
    Product,
    ProductCreateRequest,
    ProductUpdateRequest,
    StockStatus,
)
from src.repositories.product_repo import ProductRepository


class ProductService:
    """Validate product changes and derive inventory state consistently."""

    def __init__(
        self,
        repository: ProductRepository,
        settings: Settings | None = None,
    ) -> None:
        """Create a product service with timezone-aware behavior.

        Args:
            repository: Persistence adapter for product records.
            settings: Optional runtime settings for timezone and database use.
        """
        self.repository = repository
        self.settings = settings or Settings()
        self._timezone = ZoneInfo(self.settings.system_timezone)

    def list_products(
        self,
        expiring_within_days: int | None = None,
    ) -> list[Product]:
        """List inventory products, optionally filtered by expiration window.

        Args:
            expiring_within_days: Inclusive maximum days to expiration, from 0
                through 365, or ``None`` to include the full inventory.

        Returns:
            Products with expiration and remaining-days state evaluated locally.
        """
        now = datetime.now(self._timezone)
        expiration_date_range = None
        if expiring_within_days is not None:
            today = now.date()
            expiration_date_range = (
                today,
                today + timedelta(days=expiring_within_days),
            )
            log_event(
                logging.INFO,
                "inventory_expiring_soon_filter",
                component="product_service",
                operation="list_inventory_products",
                expiring_within_days=expiring_within_days,
                filter_names=["expiringWithinDays"],
            )
        return [
            self._with_expiration(product, now=now)
            for product in self.repository.list_products(
                expiration_date_range=expiration_date_range
            )
        ]

    def get_product(self, product_id: str) -> Product:
        """Retrieve an Admin product with current computed expiration state.

        Args:
            product_id: Identifier of the product to retrieve.

        Returns:
            The stored product with computed expiration fields.

        Raises:
            ApiErrorException: If the product does not exist.
        """
        try:
            return self._with_expiration(self.repository.get_product(product_id))
        except ProductNotFoundError:
            raise product_not_found(resource_lookup=True) from None

    def create_product(
        self,
        request: ProductCreateRequest,
        idempotency_key: str,
    ) -> Product:
        """Validate, persist, and return a new inventory product.

        Args:
            request: Product fields submitted by the Admin.
            idempotency_key: Request key used to prevent duplicate creation.

        Returns:
            The created product with calculated stock and expiration state.

        Raises:
            ApiErrorException: If validation, category lookup, or idempotency
                checks reject the request.
        """
        key = normalize_idempotency_key(idempotency_key)
        normalized_name = self._validated_name(request.name)
        normalized_request = request.model_copy(update={"name": normalized_name})
        stock_status = self._stock_status(request.quantity_in_stock)
        try:
            product, replayed = self.repository.create_product(
                normalized_request,
                stock_status,
                datetime.now(timezone.utc),
                key,
            )
        except IdempotencyKeyReuseError:
            self._log_idempotency("create_product", "idempotency_conflict")
            raise idempotency_key_reuse() from None
        except CategoryNotFoundError:
            raise category_not_found() from None
        if replayed:
            self._log_idempotency("create_product", "idempotency_replay", product)
            return self._with_expiration(product)
        self._log_stock_recalculation(product)
        log_event(
            logging.INFO,
            "product_created",
            component="product_service",
            operation="create_product",
            product_id=str(product.id),
        )
        return self._with_expiration(product)

    def update_product(
        self,
        product_id: str,
        request: ProductUpdateRequest,
        idempotency_key: str,
    ) -> Product:
        """Apply a version-checked product update and recalculate stock state.

        Args:
            product_id: Identifier of the inventory product to update.
            request: New product values and the Admin's observed version.
            idempotency_key: Request key used to prevent duplicate updates.

        Returns:
            The updated product with a new version and modification timestamp.

        Raises:
            ApiErrorException: If validation fails, the product/category is
                missing, the version is stale, or the key conflicts.
        """
        key = normalize_idempotency_key(idempotency_key)
        normalized_name = self._validated_name(request.name)
        normalized_request = request.model_copy(update={"name": normalized_name})
        try:
            replay = self.repository.get_idempotent_update(
                product_id,
                normalized_request,
                key,
            )
        except IdempotencyKeyReuseError:
            self._log_idempotency(
                "update_product",
                "idempotency_conflict",
                product_id=product_id,
            )
            raise idempotency_key_reuse() from None
        if replay is not None:
            self._log_idempotency(
                "update_product",
                "idempotency_replay",
                replay,
            )
            return self._with_expiration(replay)
        try:
            current = self.repository.get_product(product_id)
        except ProductNotFoundError:
            raise product_not_found() from None

        stock_status = self._stock_status(request.quantity_in_stock)
        last_modified = max(
            datetime.now(timezone.utc),
            current.last_modified.astimezone(timezone.utc) + timedelta(microseconds=1),
        )
        try:
            updated, replayed = self.repository.update_product(
                product_id,
                normalized_request,
                stock_status,
                last_modified,
                key,
            )
        except IdempotencyKeyReuseError:
            self._log_idempotency(
                "update_product",
                "idempotency_conflict",
                product_id=product_id,
            )
            raise idempotency_key_reuse() from None
        except ProductNotFoundError:
            raise product_not_found() from None
        except ProductVersionConflictError:
            log_event(
                logging.WARNING,
                "optimistic_lock_conflict",
                component="product_service",
                operation="update_product",
                product_id=product_id,
                code="VERSION_CONFLICT",
            )
            raise version_conflict() from None
        except CategoryNotFoundError:
            raise category_not_found() from None
        if replayed:
            self._log_idempotency(
                "update_product",
                "idempotency_replay",
                updated,
            )
            return self._with_expiration(updated)
        self._log_stock_recalculation(updated, current.stock_status)
        log_event(
            logging.INFO,
            "product_updated",
            component="product_service",
            operation="update_product",
            product_id=str(updated.id),
            version=updated.version,
        )
        return self._with_expiration(updated)

    def delete_product(self, product_id: str) -> None:
        """Permanently remove a product from inventory.

        Args:
            product_id: Identifier of the product to delete.

        Raises:
            ApiErrorException: If the product no longer exists.
        """
        try:
            self.repository.delete_product(product_id)
        except ProductNotFoundError:
            raise product_not_found() from None
        log_event(
            logging.INFO,
            "product_deleted",
            component="product_service",
            operation="delete_product",
            product_id=product_id,
        )

    def _validated_name(self, value: str) -> str:
        return trimmed_text(
            value,
            field="name",
            minimum=1,
            maximum=100,
            message="Must contain 1 to 100 supported characters after trimming.",
            character_is_allowed=is_product_name_character,
        )

    @staticmethod
    def _stock_status(quantity: int) -> StockStatus:
        if quantity == 0:
            return StockStatus.OUT_OF_STOCK
        if quantity <= 10:
            return StockStatus.LOW_STOCK
        return StockStatus.AVAILABLE

    def _with_expiration(
        self,
        product: Product,
        *,
        now: datetime | None = None,
    ) -> Product:
        current_time = now or datetime.now(self._timezone)
        local_today = current_time.astimezone(self._timezone).date()
        days_until_expiration = (
            (product.expiration_date - local_today).days
            if product.expiration_date is not None
            else None
        )
        return product.model_copy(
            update={
                "expired": self._is_expired(
                    product.expiration_date,
                    now=current_time,
                ),
                "days_until_expiration": days_until_expiration,
            }
        )

    def _is_expired(
        self,
        expiration_date: date | None,
        *,
        now: datetime | None = None,
    ) -> bool:
        return expiration_has_passed(
            expiration_date,
            self._timezone,
            now=now,
        )

    def evaluate_expiration(self, product: Product) -> Product:
        """Return a product copy with expiration fields evaluated for today.

        Args:
            product: Stored product whose local expiration state may be stale.

        Returns:
            A copy with ``expired`` and ``days_until_expiration`` recomputed.
        """
        return self._with_expiration(product)

    @staticmethod
    def _log_idempotency(
        operation: str,
        event: str,
        product: Product | None = None,
        *,
        product_id: str | None = None,
    ) -> None:
        log_event(
            logging.INFO if event == "idempotency_replay" else logging.WARNING,
            event,
            component="product_service",
            operation=operation,
            product_id=product_id or (str(product.id) if product is not None else None),
            code="IDEMPOTENCY_KEY_REUSE" if event == "idempotency_conflict" else None,
        )

    @staticmethod
    def _log_stock_recalculation(
        product: Product,
        previous_status: StockStatus | None = None,
    ) -> None:
        log_event(
            logging.INFO,
            "stock_status_recalculated",
            component="product_service",
            operation="calculate_stock_status",
            product_id=str(product.id),
            quantity_in_stock=product.quantity_in_stock,
            stock_status=product.stock_status.value,
            previous_stock_status=(
                previous_status.value if previous_status is not None else None
            ),
        )

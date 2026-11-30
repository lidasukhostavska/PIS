from __future__ import annotations

import logging
import unicodedata
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from src.core.config import Settings
from src.core.exceptions import (
    ApiErrorException,
    CategoryNotFoundError,
    IdempotencyKeyReuseError,
    ProductNotFoundError,
    ProductVersionConflictError,
)
from src.core.idempotency import normalize_idempotency_key
from src.core.logger import log_event
from src.models.schemas import (
    ApiError,
    Product,
    ProductCreateRequest,
    ProductUpdateRequest,
    StockStatus,
    ValidationErrorItem,
)
from src.repositories.product_repo import ProductRepository


class ProductService:
    def __init__(
        self,
        repository: ProductRepository,
        settings: Settings | None = None,
    ) -> None:
        self.repository = repository
        self.settings = settings or Settings()
        self._timezone = ZoneInfo(self.settings.system_timezone)

    def list_products(self) -> list[Product]:
        return [
            self._with_expiration(product)
            for product in self.repository.list_products()
        ]

    def get_product(self, product_id: str) -> Product:
        try:
            return self._with_expiration(self.repository.get_product(product_id))
        except ProductNotFoundError:
            raise self._product_not_found(resource_not_found=True) from None

    def create_product(
        self,
        request: ProductCreateRequest,
        idempotency_key: str,
    ) -> Product:
        key = normalize_idempotency_key(idempotency_key)
        normalized_name = self._validated_name(request.name)
        normalized_request = request.model_copy(
            update={"name": normalized_name}
        )
        stock_status = self._stock_status(request.quantity_in_stock)
        expired = self._is_expired(request.expiration_date)
        try:
            product, replayed = self.repository.create_product(
                normalized_request,
                stock_status,
                datetime.now(timezone.utc),
                expired,
                key,
            )
        except IdempotencyKeyReuseError:
            self._log_idempotency("create_product", "idempotency_conflict")
            raise self._idempotency_conflict() from None
        except CategoryNotFoundError:
            raise self._category_not_found() from None
        if replayed:
            self._log_idempotency("create_product", "idempotency_replay", product)
            return product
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
            raise self._idempotency_conflict() from None
        if replay is not None:
            self._log_idempotency(
                "update_product",
                "idempotency_replay",
                replay,
            )
            return replay
        try:
            current = self.repository.get_product(product_id)
        except ProductNotFoundError:
            raise self._product_not_found() from None

        stock_status = self._stock_status(request.quantity_in_stock)
        expired = self._is_expired(request.expiration_date)
        last_modified = max(
            datetime.now(timezone.utc),
            current.last_modified.astimezone(timezone.utc)
            + timedelta(microseconds=1),
        )
        try:
            updated, replayed = self.repository.update_product(
                product_id,
                normalized_request,
                stock_status,
                last_modified,
                expired,
                key,
            )
        except IdempotencyKeyReuseError:
            self._log_idempotency(
                "update_product",
                "idempotency_conflict",
                product_id=product_id,
            )
            raise self._idempotency_conflict() from None
        except ProductNotFoundError:
            raise self._product_not_found() from None
        except ProductVersionConflictError:
            log_event(
                logging.WARNING,
                "optimistic_lock_conflict",
                component="product_service",
                operation="update_product",
                product_id=product_id,
                code="VERSION_CONFLICT",
            )
            raise ApiErrorException(
                ApiError(
                    code="VERSION_CONFLICT",
                    title="Product update conflict",
                    status=409,
                    detail=(
                        "Product was changed by another Admin. Refresh the "
                        "product and review the current values."
                    ),
                )
            ) from None
        except CategoryNotFoundError:
            raise self._category_not_found() from None
        if replayed:
            self._log_idempotency(
                "update_product",
                "idempotency_replay",
                updated,
            )
            return updated
        self._log_stock_recalculation(updated, current.stock_status)
        log_event(
            logging.INFO,
            "product_updated",
            component="product_service",
            operation="update_product",
            product_id=str(updated.id),
            version=updated.version,
        )
        return updated

    def delete_product(self, product_id: str) -> None:
        try:
            self.repository.delete_product(product_id)
        except ProductNotFoundError:
            raise self._product_not_found() from None
        log_event(
            logging.INFO,
            "product_deleted",
            component="product_service",
            operation="delete_product",
            product_id=product_id,
        )

    def _validated_name(self, value: str) -> str:
        name = value.strip()
        valid = 1 <= len(name) <= 100 and all(
            character == " "
            or character in "-'.&()"
            or unicodedata.category(character)[0] in {"L", "N"}
            for character in name
        )
        if not valid:
            raise ApiErrorException(
                ApiError(
                    code="VALIDATION_ERROR",
                    title="Request validation failed",
                    status=400,
                    detail="One or more fields are invalid.",
                    errors=[
                        ValidationErrorItem(
                            field="name",
                            message=(
                                "Must contain 1 to 100 supported characters "
                                "after trimming."
                            ),
                        )
                    ],
                )
            )
        return name

    @staticmethod
    def _stock_status(quantity: int) -> StockStatus:
        if quantity == 0:
            return StockStatus.OUT_OF_STOCK
        if quantity <= 10:
            return StockStatus.RUNNING_LOW
        return StockStatus.AVAILABLE

    def _with_expiration(self, product: Product) -> Product:
        expired = self._is_expired(product.expiration_date)
        return product.model_copy(update={"expired": expired})

    def _is_expired(self, expiration_date: date | None) -> bool:
        return (
            expiration_date is not None
            and datetime.now(self._timezone).date() > expiration_date
        )

    def evaluate_expiration(self, product: Product) -> Product:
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
    def _idempotency_conflict() -> ApiErrorException:
        return ApiErrorException(
            ApiError(
                code="IDEMPOTENCY_KEY_REUSE",
                title="Idempotency key conflict",
                status=409,
                detail="Use a new Idempotency-Key for a different request.",
            )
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

    @staticmethod
    def _product_not_found(resource_not_found: bool = False) -> ApiErrorException:
        if resource_not_found:
            return ApiErrorException(
                ApiError(
                    code="RESOURCE_NOT_FOUND",
                    title="Resource not found",
                    status=404,
                    detail="The requested resource was not found.",
                )
            )
        return ApiErrorException(
            ApiError(
                code="PRODUCT_NOT_FOUND",
                title="Product no longer exists",
                status=404,
                detail="Product no longer exists. Refresh the inventory and try again.",
            )
        )

    @staticmethod
    def _category_not_found() -> ApiErrorException:
        return ApiErrorException(
            ApiError(
                code="RESOURCE_NOT_FOUND",
                title="Resource not found",
                status=404,
                detail="The requested resource was not found.",
            )
        )

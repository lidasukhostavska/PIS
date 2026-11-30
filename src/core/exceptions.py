from __future__ import annotations

from src.models.schemas import ApiError


class ApiErrorException(Exception):
    def __init__(self, error: ApiError) -> None:
        super().__init__(error.detail)
        self.error = error


class PersistenceUnavailableError(Exception):
    pass


class CategoryNameExistsError(Exception):
    pass


class CategoryNotFoundError(Exception):
    pass


class CategoryInUseError(Exception):
    def __init__(self, affected_product_count: int) -> None:
        self.affected_product_count = affected_product_count


class ProductNotFoundError(Exception):
    pass


class ProductVersionConflictError(Exception):
    pass


class IdempotencyKeyReuseError(Exception):
    pass

"""Domain and infrastructure exceptions translated at application boundaries."""

from __future__ import annotations

from src.models.schemas import ApiError


class ApiErrorException(Exception):
    """Carry a validated API error through the service and route layers."""

    def __init__(self, error: ApiError) -> None:
        """Initialize the exception with its response DTO.

        Args:
            error: Structured API error returned to the HTTP caller.
        """
        super().__init__(error.detail)
        self.error = error


class PersistenceUnavailableError(Exception):
    """Indicate that a persistence operation could not be completed safely."""

    pass


class CategoryNameExistsError(Exception):
    """Indicate that a category name conflicts case-insensitively."""

    pass


class CategoryNotFoundError(Exception):
    """Indicate that a referenced category no longer exists."""

    pass


class CategoryInUseError(Exception):
    """Indicate that active products prevent category deletion."""

    def __init__(self, affected_product_count: int) -> None:
        """Store the number of products assigned to the category.

        Args:
            affected_product_count: Number of product records using the category.
        """
        self.affected_product_count = affected_product_count


class ProductNotFoundError(Exception):
    """Indicate that a product lookup or mutation target is absent."""

    pass


class ProductVersionConflictError(Exception):
    """Indicate that a product's stored version differs from the submitted one."""

    pass


class IdempotencyKeyReuseError(Exception):
    """Indicate reuse of an idempotency key with a different request payload."""

    pass

"""Business rules for creating and managing product categories."""

from __future__ import annotations

import logging

from src.core.errors import (
    category_in_use,
    category_name_exists,
    idempotency_key_reuse,
    resource_not_found,
)
from src.core.exceptions import (
    CategoryInUseError,
    CategoryNameExistsError,
    CategoryNotFoundError,
    IdempotencyKeyReuseError,
)
from src.core.idempotency import normalize_idempotency_key
from src.core.logger import log_event
from src.core.validation import trimmed_text
from src.models.schemas import Category, CategoryCreateRequest
from src.repositories.category_repo import CategoryRepository


class CategoryService:
    """Validate category changes before delegating persistence operations."""

    def __init__(self, repository: CategoryRepository) -> None:
        """Create a category service.

        Args:
            repository: Persistence adapter for category records.
        """
        self.repository = repository

    def list_categories(self) -> list[Category]:
        """Return all categories in repository order.

        Returns:
            Stored category records.
        """
        return self.repository.list_categories()

    def create_category(
        self,
        request: CategoryCreateRequest,
        idempotency_key: str,
    ) -> Category:
        """Validate and create a category or replay its original response.

        Args:
            request: Category name supplied by the Admin.
            idempotency_key: Request key used to prevent duplicate creation.

        Returns:
            The newly created or previously persisted category.

        Raises:
            ApiErrorException: If the name is invalid, duplicated, or the key
                is reused for a different request.
        """
        key = normalize_idempotency_key(idempotency_key)
        name = trimmed_text(
            request.name,
            field="name",
            minimum=1,
            maximum=50,
            message="Must contain 1 to 50 characters after trimming.",
        )
        try:
            category, replayed = self.repository.create_category(
                request.model_copy(update={"name": name}),
                key,
            )
        except IdempotencyKeyReuseError:
            log_event(
                logging.WARNING,
                "idempotency_conflict",
                component="category_service",
                operation="create_category",
                code="IDEMPOTENCY_KEY_REUSE",
            )
            raise idempotency_key_reuse() from None
        except CategoryNameExistsError:
            raise category_name_exists() from None
        if replayed:
            log_event(
                logging.INFO,
                "idempotency_replay",
                component="category_service",
                operation="create_category",
                category_id=str(category.id),
            )
            return category
        log_event(
            logging.INFO,
            "category_created",
            component="category_service",
            operation="create_category",
            category_id=str(category.id),
        )
        return category

    def delete_category(self, category_id: str) -> None:
        """Delete a category only when it has no assigned products.

        Args:
            category_id: Identifier of the category to remove.

        Raises:
            ApiErrorException: If the category is missing or still in use.
        """
        try:
            self.repository.delete_category(category_id)
        except CategoryNotFoundError:
            raise resource_not_found() from None
        except CategoryInUseError as error:
            raise category_in_use(error.affected_product_count) from None
        log_event(
            logging.INFO,
            "category_deleted",
            component="category_service",
            operation="delete_category",
            category_id=category_id,
        )

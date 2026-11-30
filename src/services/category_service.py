from __future__ import annotations

import logging

from src.core.exceptions import (
    ApiErrorException,
    CategoryInUseError,
    CategoryNameExistsError,
    CategoryNotFoundError,
)
from src.core.logger import log_event
from src.models.schemas import Category, CategoryCreateRequest
from src.repositories.category_repo import CategoryRepository
from src.models.schemas import ApiError, ValidationErrorItem


class CategoryService:
    def __init__(self, repository: CategoryRepository) -> None:
        self.repository = repository

    def list_categories(self) -> list[Category]:
        return self.repository.list_categories()

    def create_category(self, request: CategoryCreateRequest) -> Category:
        name = request.name.strip()
        if not 1 <= len(name) <= 50:
            raise ApiErrorException(
                ApiError(
                    code="VALIDATION_ERROR",
                    title="Request validation failed",
                    status=400,
                    detail="One or more fields are invalid.",
                    errors=[
                        ValidationErrorItem(
                            field="name",
                            message="Must contain 1 to 50 characters after trimming.",
                        )
                    ],
                )
            )
        try:
            category = self.repository.create_category(
                request.model_copy(update={"name": name})
            )
        except CategoryNameExistsError:
            raise ApiErrorException(
                ApiError(
                    code="CATEGORY_NAME_EXISTS",
                    title="Category name already exists",
                    status=409,
                    detail="A category with this name already exists.",
                )
            ) from None
        log_event(
            logging.INFO,
            "category_created",
            component="category_service",
            operation="create_category",
            category_id=str(category.id),
        )
        return category

    def delete_category(self, category_id: str) -> None:
        try:
            self.repository.delete_category(category_id)
        except CategoryNotFoundError:
            raise ApiErrorException(
                ApiError(
                    code="RESOURCE_NOT_FOUND",
                    title="Resource not found",
                    status=404,
                    detail="The requested resource was not found.",
                )
            ) from None
        except CategoryInUseError as error:
            raise ApiErrorException(
                ApiError(
                    code="CATEGORY_IN_USE",
                    title="Category is in use",
                    status=409,
                    detail="Reassign the affected products before deleting this category.",
                    affectedProductCount=error.affected_product_count,
                )
            ) from None
        log_event(
            logging.INFO,
            "category_deleted",
            component="category_service",
            operation="delete_category",
            category_id=category_id,
        )

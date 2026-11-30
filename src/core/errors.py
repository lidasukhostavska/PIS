from __future__ import annotations

from src.core.exceptions import ApiErrorException
from src.models.schemas import ApiError, ValidationErrorItem


def build_api_error(
    code: str,
    title: str,
    status: int,
    detail: str,
    *,
    errors: list[ValidationErrorItem] | None = None,
    affected_product_count: int | None = None,
) -> ApiError:
    return ApiError(
        code=code,
        title=title,
        status=status,
        detail=detail,
        errors=errors,
        affectedProductCount=affected_product_count,
    )


def validation_error(field: str, message: str) -> ApiErrorException:
    return ApiErrorException(
        build_api_error(
            "VALIDATION_ERROR",
            "Request validation failed",
            400,
            "One or more fields are invalid.",
            errors=[ValidationErrorItem(field=field, message=message)],
        )
    )


def category_name_exists() -> ApiErrorException:
    return ApiErrorException(
        build_api_error(
            "CATEGORY_NAME_EXISTS",
            "Category name already exists",
            409,
            "A category with this name already exists.",
        )
    )


def category_in_use(affected_product_count: int) -> ApiErrorException:
    return ApiErrorException(
        build_api_error(
            "CATEGORY_IN_USE",
            "Category is in use",
            409,
            "Reassign the affected products before deleting this category.",
            affected_product_count=affected_product_count,
        )
    )


def product_not_found(*, resource_lookup: bool = False) -> ApiErrorException:
    if resource_lookup:
        return ApiErrorException(
            build_api_error(
                "RESOURCE_NOT_FOUND",
                "Resource not found",
                404,
                "The requested resource was not found.",
            )
        )
    return ApiErrorException(
        build_api_error(
            "PRODUCT_NOT_FOUND",
            "Product no longer exists",
            404,
            "Product no longer exists. Refresh the inventory and try again.",
        )
    )


def resource_not_found() -> ApiErrorException:
    return ApiErrorException(
        build_api_error(
            "RESOURCE_NOT_FOUND",
            "Resource not found",
            404,
            "The requested resource was not found.",
        )
    )


def category_not_found() -> ApiErrorException:
    return resource_not_found()


def version_conflict() -> ApiErrorException:
    return ApiErrorException(
        build_api_error(
            "VERSION_CONFLICT",
            "Product update conflict",
            409,
            "Product was changed by another Admin. Refresh the product and review the current values.",
        )
    )


def idempotency_key_reuse() -> ApiErrorException:
    return ApiErrorException(
        build_api_error(
            "IDEMPOTENCY_KEY_REUSE",
            "Idempotency key conflict",
            409,
            "Use a new Idempotency-Key for a different request.",
        )
    )


def persistence_unavailable() -> ApiError:
    return build_api_error(
        "PERSISTENCE_UNAVAILABLE",
        "Update not saved",
        503,
        "The update was not saved. Please try again later.",
    )

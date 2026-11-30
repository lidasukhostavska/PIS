"""Factories for the API's stable, structured error responses."""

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
    """Build an API error DTO with optional field or category details.

    Args:
        code: Stable machine-readable error code.
        title: Short human-readable error title.
        status: HTTP status associated with the error.
        detail: Actionable explanation safe to return to the caller.
        errors: Optional field-level validation issues.
        affected_product_count: Number of products preventing category deletion.

    Returns:
        A validated ``ApiError`` response model.
    """
    return ApiError(
        code=code,
        title=title,
        status=status,
        detail=detail,
        errors=errors,
        affectedProductCount=affected_product_count,
    )


def validation_error(field: str, message: str) -> ApiErrorException:
    """Create a field-specific HTTP 400 error.

    Args:
        field: API field that failed validation.
        message: Safe explanation of the rejected value.

    Returns:
        An exception carrying the standard validation response.
    """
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
    """Create the conflict raised for a duplicate category name."""
    return ApiErrorException(
        build_api_error(
            "CATEGORY_NAME_EXISTS",
            "Category name already exists",
            409,
            "A category with this name already exists.",
        )
    )


def category_in_use(affected_product_count: int) -> ApiErrorException:
    """Create the conflict raised when products still use a category.

    Args:
        affected_product_count: Number of products assigned to the category.

    Returns:
        An exception carrying the category-in-use response.
    """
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
    """Create the appropriate not-found error for a product operation.

    Args:
        resource_lookup: Select the generic lookup error instead of the
            concurrent-delete message used by mutation operations.

    Returns:
        An exception carrying the corresponding HTTP 404 response.
    """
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
    """Create the generic HTTP 404 response for a missing resource."""
    return ApiErrorException(
        build_api_error(
            "RESOURCE_NOT_FOUND",
            "Resource not found",
            404,
            "The requested resource was not found.",
        )
    )


def category_not_found() -> ApiErrorException:
    """Create the generic not-found response used for category references."""
    return resource_not_found()


def version_conflict() -> ApiErrorException:
    """Create the conflict returned for a stale optimistic-lock version."""
    return ApiErrorException(
        build_api_error(
            "VERSION_CONFLICT",
            "Product update conflict",
            409,
            "Product was changed by another Admin. Refresh the product and review the current values.",
        )
    )


def idempotency_key_reuse() -> ApiErrorException:
    """Create the conflict returned when a key is reused for another payload."""
    return ApiErrorException(
        build_api_error(
            "IDEMPOTENCY_KEY_REUSE",
            "Idempotency key conflict",
            409,
            "Use a new Idempotency-Key for a different request.",
        )
    )


def persistence_unavailable() -> ApiError:
    """Create a safe HTTP 503 response for an unavailable persistence layer.

    Returns:
        An error response that does not expose database or network internals.
    """
    return build_api_error(
        "PERSISTENCE_UNAVAILABLE",
        "Update not saved",
        503,
        "The update was not saved. Please try again later.",
    )

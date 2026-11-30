"""Authenticated Admin endpoints for inventory and category management."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Path, Query, Response, status

from src.api.dependencies import (
    get_category_service,
    get_product_service,
    require_admin,
)
from src.api.responses import created_resource_response, error_responses
from src.models.schemas import (
    Category,
    CategoryCollection,
    CategoryCreateRequest,
    Product,
    ProductCollection,
    ProductCreateRequest,
    ProductUpdateRequest,
)
from src.services.category_service import CategoryService
from src.services.product_service import ProductService

router = APIRouter(
    prefix="/admin",
    tags=["Inventory", "Categories"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "/products",
    response_model=ProductCollection,
    operation_id="listInventoryProducts",
    responses=error_responses(400, 401, 403, 503),
)
def list_inventory_products(
    expiring_within_days: int | None = Query(
        default=None,
        ge=0,
        le=365,
        alias="expiringWithinDays",
    ),
    service: ProductService = Depends(get_product_service),
) -> ProductCollection:
    """List inventory products, optionally limited to an expiration window.

    Args:
        expiring_within_days: Optional inclusive day range from 0 to 365.
        service: Injected product business service.

    Returns:
        The matching products and their total count.
    """
    items = service.list_products(expiring_within_days)
    return ProductCollection(items=items, totalItems=len(items))


@router.post(
    "/products",
    response_model=Product,
    status_code=status.HTTP_201_CREATED,
    operation_id="createProduct",
    responses={
        **error_responses(400, 401, 403, 404, 409, 503),
        201: created_resource_response(
            "Product created and persisted.",
            "URI of the created product.",
        ),
    },
)
def create_product(
    request: ProductCreateRequest,
    idempotency_key: str = Header(
        ..., min_length=1, max_length=128, alias="Idempotency-Key"
    ),
    service: ProductService = Depends(get_product_service),
) -> Product:
    """Create a product using the required idempotency key.

    Args:
        request: Validated product creation fields.
        idempotency_key: Client key used to prevent duplicate writes.
        service: Injected product business service.

    Returns:
        The created product.
    """
    return service.create_product(request, idempotency_key)


@router.get(
    "/products/{productId}",
    response_model=Product,
    operation_id="getInventoryProduct",
    responses=error_responses(401, 403, 404, 503),
)
def get_inventory_product(
    product_id: UUID = Path(alias="productId"),
    service: ProductService = Depends(get_product_service),
) -> Product:
    """Retrieve one product for the authenticated Admin inventory view.

    Args:
        product_id: Product identifier from the route.
        service: Injected product business service.

    Returns:
        The product with computed expiration and modification metadata.
    """
    return service.get_product(str(product_id))


@router.put(
    "/products/{productId}",
    response_model=Product,
    operation_id="updateProduct",
    responses=error_responses(400, 401, 403, 404, 409, 503),
)
def update_product(
    request: ProductUpdateRequest,
    product_id: UUID = Path(alias="productId"),
    idempotency_key: str = Header(
        ..., min_length=1, max_length=128, alias="Idempotency-Key"
    ),
    service: ProductService = Depends(get_product_service),
) -> Product:
    """Update a product using optimistic locking and idempotent replay.

    Args:
        request: Validated fields and current product version.
        product_id: Product identifier from the route.
        idempotency_key: Client key used to prevent duplicate writes.
        service: Injected product business service.

    Returns:
        The updated product.
    """
    return service.update_product(
        str(product_id),
        request,
        idempotency_key,
    )


@router.delete(
    "/products/{productId}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteProduct",
    responses=error_responses(401, 403, 404, 503),
)
def delete_product(
    product_id: UUID = Path(alias="productId"),
    service: ProductService = Depends(get_product_service),
) -> Response:
    """Permanently delete one product from the inventory.

    Args:
        product_id: Product identifier from the route.
        service: Injected product business service.

    Returns:
        An empty HTTP 204 response after successful deletion.
    """
    service.delete_product(str(product_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/categories",
    response_model=CategoryCollection,
    operation_id="listAdminCategories",
    responses=error_responses(401, 403, 503),
)
def list_admin_categories(
    service: CategoryService = Depends(get_category_service),
) -> CategoryCollection:
    """List categories for the Admin inventory interface.

    Args:
        service: Injected category business service.

    Returns:
        All categories and their total count.
    """
    items = service.list_categories()
    return CategoryCollection(items=items, totalItems=len(items))


@router.post(
    "/categories",
    response_model=Category,
    status_code=status.HTTP_201_CREATED,
    operation_id="createCategory",
    responses={
        **error_responses(400, 401, 403, 409, 503),
        201: created_resource_response(
            "Category created.",
            "URI of the created category.",
        ),
    },
)
def create_category(
    request: CategoryCreateRequest,
    idempotency_key: str = Header(
        ..., min_length=1, max_length=128, alias="Idempotency-Key"
    ),
    service: CategoryService = Depends(get_category_service),
) -> Category:
    """Create a category using the required idempotency key.

    Args:
        request: Validated category creation fields.
        idempotency_key: Client key used to prevent duplicate writes.
        service: Injected category business service.

    Returns:
        The created category.
    """
    return service.create_category(request, idempotency_key)


@router.delete(
    "/categories/{categoryId}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteCategory",
    responses=error_responses(401, 403, 404, 409, 503),
)
def delete_category(
    category_id: UUID = Path(alias="categoryId"),
    service: CategoryService = Depends(get_category_service),
) -> Response:
    """Delete an unused category.

    Args:
        category_id: Category identifier from the route.
        service: Injected category business service.

    Returns:
        An empty HTTP 204 response after successful deletion.
    """
    service.delete_category(str(category_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

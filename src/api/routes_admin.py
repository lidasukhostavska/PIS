from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response, status

from src.api.dependencies import require_admin
from src.models.schemas import (
    Category,
    CategoryCollection,
    CategoryCreateRequest,
    Product,
    ProductCollection,
    ProductCreateRequest,
    ProductUpdateRequest,
)

router = APIRouter(
    prefix="/admin",
    tags=["Inventory", "Categories"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "/products",
    response_model=ProductCollection,
    operation_id="listInventoryProducts",
)
def list_inventory_products() -> ProductCollection:
    raise NotImplementedError("Admin inventory endpoint is not implemented yet.")


@router.post(
    "/products",
    response_model=Product,
    status_code=status.HTTP_201_CREATED,
    operation_id="createProduct",
)
def create_product(
    request: ProductCreateRequest,
    idempotency_key: str = Header(
        ..., min_length=1, max_length=128, alias="Idempotency-Key"
    ),
) -> Product:
    raise NotImplementedError("Admin inventory endpoint is not implemented yet.")


@router.get(
    "/products/{product_id}",
    response_model=Product,
    operation_id="getInventoryProduct",
)
def get_inventory_product(product_id: UUID) -> Product:
    raise NotImplementedError("Admin inventory endpoint is not implemented yet.")


@router.put(
    "/products/{product_id}",
    response_model=Product,
    operation_id="updateProduct",
)
def update_product(
    product_id: UUID,
    request: ProductUpdateRequest,
    idempotency_key: str = Header(
        ..., min_length=1, max_length=128, alias="Idempotency-Key"
    ),
) -> Product:
    raise NotImplementedError("Admin inventory endpoint is not implemented yet.")


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteProduct",
)
def delete_product(product_id: UUID) -> Response:
    raise NotImplementedError("Admin inventory endpoint is not implemented yet.")


@router.get(
    "/categories",
    response_model=CategoryCollection,
    operation_id="listAdminCategories",
)
def list_admin_categories() -> CategoryCollection:
    raise NotImplementedError("Admin category endpoint is not implemented yet.")


@router.post(
    "/categories",
    response_model=Category,
    status_code=status.HTTP_201_CREATED,
    operation_id="createCategory",
)
def create_category(
    request: CategoryCreateRequest,
    idempotency_key: str = Header(
        ..., min_length=1, max_length=128, alias="Idempotency-Key"
    ),
) -> Category:
    raise NotImplementedError("Admin category endpoint is not implemented yet.")


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteCategory",
)
def delete_category(category_id: UUID) -> Response:
    raise NotImplementedError("Admin category endpoint is not implemented yet.")

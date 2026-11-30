from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response, status

from src.api.dependencies import (
    get_category_service,
    get_product_service,
    require_admin,
)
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
)
def list_inventory_products(
    service: ProductService = Depends(get_product_service),
) -> ProductCollection:
    items = service.list_products()
    return ProductCollection(items=items, totalItems=len(items))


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
    service: ProductService = Depends(get_product_service),
) -> Product:
    return service.create_product(request, idempotency_key)


@router.get(
    "/products/{product_id}",
    response_model=Product,
    operation_id="getInventoryProduct",
)
def get_inventory_product(
    product_id: UUID,
    service: ProductService = Depends(get_product_service),
) -> Product:
    return service.get_product(str(product_id))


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
    service: ProductService = Depends(get_product_service),
) -> Product:
    return service.update_product(
        str(product_id),
        request,
        idempotency_key,
    )


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteProduct",
)
def delete_product(
    product_id: UUID,
    service: ProductService = Depends(get_product_service),
) -> Response:
    service.delete_product(str(product_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/categories",
    response_model=CategoryCollection,
    operation_id="listAdminCategories",
)
def list_admin_categories(
    service: CategoryService = Depends(get_category_service),
) -> CategoryCollection:
    items = service.list_categories()
    return CategoryCollection(items=items, totalItems=len(items))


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
    service: CategoryService = Depends(get_category_service),
) -> Category:
    return service.create_category(request, idempotency_key)


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteCategory",
)
def delete_category(
    category_id: UUID,
    service: CategoryService = Depends(get_category_service),
) -> Response:
    service.delete_category(str(category_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

"""TEST-005: REQ-F-025–REQ-F-027, REQ-F-041, and REQ-NF-009."""

from __future__ import annotations

from uuid import uuid4

import pytest

ADMIN_OPERATIONS = [
    ("GET", "/admin/products"),
    ("POST", "/admin/products"),
    ("GET", f"/admin/products/{uuid4()}"),
    ("PUT", f"/admin/products/{uuid4()}"),
    ("DELETE", f"/admin/products/{uuid4()}"),
    ("GET", "/admin/categories"),
    ("POST", "/admin/categories"),
    ("DELETE", f"/admin/categories/{uuid4()}"),
]


@pytest.mark.parametrize(
    "authorization",
    [None, "Bearer invalid-token"],
    ids=["missing-credentials", "invalid-bearer-token"],
)
@pytest.mark.parametrize(
    ("method", "path"),
    ADMIN_OPERATIONS,
    ids=[
        "list-products",
        "create-product",
        "get-product",
        "update-product",
        "delete-product",
        "list-categories",
        "create-category",
        "delete-category",
    ],
)
def test_all_admin_operations_reject_unauthenticated_guests(
    client, authorization, method, path, assert_api_error
):
    headers = {}
    if authorization is not None:
        headers["Authorization"] = authorization
    if method in {"POST", "PUT"}:
        headers["Idempotency-Key"] = str(uuid4())

    product_body = {
        "name": "Unauthorized Product",
        "price": 1.25,
        "quantityInStock": 5,
        "categoryId": str(uuid4()),
        "expirationDate": None,
    }
    if method == "PUT":
        product_body["version"] = 1
    body = (
        product_body
        if path.endswith("/products") or method == "PUT"
        else {"name": "Unauthorized Category"}
    )
    response = client.request(
        method,
        path,
        headers=headers,
        json=body if method in {"POST", "PUT"} else None,
    )

    error = assert_api_error(response, 401, "AUTHENTICATION_REQUIRED")
    resource_id = path.rsplit("/", 1)[-1]
    if resource_id not in {"products", "categories"}:
        assert resource_id not in error["detail"]
    assert "items" not in error


def test_guest_catalog_endpoints_remain_public(client):
    products = client.get("/catalog/products")
    categories = client.get("/catalog/categories")

    assert products.status_code == 200, products.text
    assert categories.status_code == 200, categories.text


def test_openapi_excludes_all_req_f_027_features_and_tracks_current_api(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200, response.text
    schema = response.json()
    paths = schema["paths"]
    forbidden_path_terms = (
        "cart",
        "checkout",
        "payment",
        "supplier",
        "register",
        "location",
    )
    for path in paths:
        assert not any(term in path.casefold() for term in forbidden_path_terms)

    operation_ids = {
        operation["operationId"]
        for path_item in paths.values()
        for operation in path_item.values()
        if isinstance(operation, dict) and "operationId" in operation
    }
    assert operation_ids == {
        "listCatalogProducts",
        "listCatalogCategories",
        "listInventoryProducts",
        "createProduct",
        "getInventoryProduct",
        "updateProduct",
        "deleteProduct",
        "listAdminCategories",
        "createCategory",
        "deleteCategory",
    }

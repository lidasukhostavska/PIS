"""TEST-003: REQ-F-032–REQ-F-034 and REQ-NF-007."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx import Response


def test_category_creation_trims_name_and_is_visible_to_admin(
    client, admin_headers, post_category
):
    created = post_category("  Bakery  ")
    assert created.status_code == 201, created.text
    category = created.json()
    assert category["name"] == "Bakery"

    listed = client.get("/admin/categories", headers=admin_headers)
    assert listed.status_code == 200, listed.text
    assert category in listed.json()["items"]


@pytest.mark.parametrize(
    "name",
    ["", "   ", "C" * 51],
    ids=["empty", "whitespace-only", "over-50-characters"],
)
def test_invalid_category_names_are_rejected_without_partial_records(
    name, post_category, client, admin_headers, assert_api_error
):
    rejected = post_category(name)
    error = assert_api_error(rejected, 400, "VALIDATION_ERROR")
    assert any(item["field"] == "name" for item in error["errors"])

    listed = client.get("/admin/categories", headers=admin_headers)
    assert listed.status_code == 200, listed.text
    assert all(category["name"] != name.strip() for category in listed.json()["items"])


def test_category_names_are_unique_case_insensitively(
    client, admin_headers, post_category, assert_api_error
):
    created = post_category("Bakery")
    assert created.status_code == 201, created.text

    duplicate = post_category("  bAkErY  ")
    assert_api_error(duplicate, 409, "CATEGORY_NAME_EXISTS")

    categories = client.get("/admin/categories", headers=admin_headers)
    assert categories.status_code == 200, categories.text
    assert sum(
        category["name"].casefold() == "bakery"
        for category in categories.json()["items"]
    ) == 1


def test_concurrent_duplicate_category_creates_commit_at_most_one(
    client_factory,
    admin_headers,
    write_headers,
    assert_api_error,
):
    with client_factory() as admin_a, client_factory() as admin_b:
        barrier = Barrier(2)

        def create(client: TestClient, name: str, key: str) -> Response:
            barrier.wait()
            return client.post(
                "/admin/categories",
                json={"name": name},
                headers=write_headers(key),
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                create, admin_a, "Bakery", str(uuid4())
            )
            second = executor.submit(
                create, admin_b, " bakery ", str(uuid4())
            )
            responses = [first.result(), second.result()]

        assert sorted(response.status_code for response in responses) == [201, 409]
        conflict = next(
            response for response in responses if response.status_code == 409
        )
        assert_api_error(conflict, 409, "CATEGORY_NAME_EXISTS")

        categories = admin_a.get("/admin/categories", headers=admin_headers)
        assert categories.status_code == 200, categories.text
        assert categories.json()["totalItems"] == 1


def test_nonexistent_category_id_is_rejected_on_product_create_and_update(
    client,
    admin_headers,
    write_headers,
    post_category,
    post_product,
    assert_api_error,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]
    missing_category_id = str(uuid4())

    rejected_create = post_product(category_id)
    assert rejected_create.status_code == 201, rejected_create.text
    product = rejected_create.json()

    create_with_missing_category = client.post(
        "/admin/products",
        json={
            "name": "Uncategorized",
            "price": 1.25,
            "quantityInStock": 3,
            "categoryId": missing_category_id,
            "expirationDate": None,
        },
        headers=write_headers(),
    )
    assert_api_error(
        create_with_missing_category, 404, "RESOURCE_NOT_FOUND"
    )

    update_with_missing_category = {
        "name": "Changed Name",
        "price": product["price"],
        "quantityInStock": product["quantityInStock"],
        "categoryId": missing_category_id,
        "expirationDate": product["expirationDate"],
        "version": product["version"],
    }
    update_response = client.put(
        f"/admin/products/{product['id']}",
        json=update_with_missing_category,
        headers=write_headers(),
    )
    assert_api_error(update_response, 404, "RESOURCE_NOT_FOUND")

    current = client.get(
        f"/admin/products/{product['id']}", headers=admin_headers
    )
    assert current.status_code == 200, current.text
    assert current.json() == product
    inventory = client.get("/admin/products", headers=admin_headers)
    assert inventory.status_code == 200, inventory.text
    assert inventory.json()["totalItems"] == 1


def test_unused_category_can_be_permanently_deleted(
    client, admin_headers, post_category
):
    created = post_category("Seasonal")
    assert created.status_code == 201, created.text
    category_id = created.json()["id"]

    deleted = client.delete(
        f"/admin/categories/{category_id}", headers=admin_headers
    )
    assert deleted.status_code == 204, deleted.text

    remaining = client.get("/admin/categories", headers=admin_headers)
    assert remaining.status_code == 200, remaining.text
    assert all(item["id"] != category_id for item in remaining.json()["items"])


def test_category_in_use_delete_reports_count_and_preserves_products(
    client,
    admin_headers,
    post_category,
    post_product,
    assert_api_error,
):
    created_category = post_category("Bakery")
    assert created_category.status_code == 201, created_category.text
    category_id = created_category.json()["id"]

    first = post_product(category_id, {"name": "Bread"})
    second = post_product(category_id, {"name": "Roll"})
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    conflict = client.delete(
        f"/admin/categories/{category_id}", headers=admin_headers
    )
    error = assert_api_error(conflict, 409, "CATEGORY_IN_USE")
    assert error["affectedProductCount"] == 2

    categories = client.get("/admin/categories", headers=admin_headers)
    products = client.get("/admin/products", headers=admin_headers)
    assert categories.status_code == 200, categories.text
    assert products.status_code == 200, products.text
    assert any(item["id"] == category_id for item in categories.json()["items"])
    remaining_ids = {item["id"] for item in products.json()["items"]}
    assert {first.json()["id"], second.json()["id"]} <= remaining_ids

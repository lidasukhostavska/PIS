"""TEST-001:
REQ-F-001–REQ-F-005, REQ-F-011–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-042,
REQ-NF-004–REQ-NF-005, and REQ-NF-010.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
import time_machine


def _update_body(product: dict, **overrides: object) -> dict:
    body = {
        "name": product["name"],
        "price": product["price"],
        "quantityInStock": product["quantityInStock"],
        "categoryId": product["category"]["id"],
        "expirationDate": product["expirationDate"],
        "version": product["version"],
    }
    body.update(overrides)
    return body


def _parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() is not None
    return parsed


def test_admin_product_create_read_update_and_permanent_delete(
    client,
    admin_headers,
    write_headers,
    post_category,
    post_product,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    category = category_response.json()

    created = post_product(category["id"])
    assert created.status_code == 201, created.text
    product = created.json()
    product_id = product["id"]
    assert product["category"]["id"] == category["id"]

    listed = client.get("/admin/products", headers=admin_headers)
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == product_id for item in listed.json()["items"])

    read = client.get(f"/admin/products/{product_id}", headers=admin_headers)
    assert read.status_code == 200, read.text
    assert read.json()["id"] == product_id

    updated = client.put(
        f"/admin/products/{product_id}",
        json=_update_body(product, name="Updated Product", quantityInStock=8),
        headers=write_headers(),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Updated Product"
    assert updated.json()["quantityInStock"] == 8
    assert updated.json()["version"] == product["version"] + 1

    deleted = client.delete(
        f"/admin/products/{product_id}", headers=admin_headers
    )
    assert deleted.status_code == 204, deleted.text
    assert client.get(
        f"/admin/products/{product_id}", headers=admin_headers
    ).status_code == 404
    inventory = client.get("/admin/products", headers=admin_headers)
    assert all(item["id"] != product_id for item in inventory.json()["items"])


def test_product_name_is_trimmed_and_allowed_symbols_are_accepted(
    post_category, post_product
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text

    response = post_product(
        category_response.json()["id"],
        {"name": "  O'Neill & Sons (Fresh)-2.5.  "},
    )
    assert response.status_code == 201, response.text
    assert response.json()["name"] == "O'Neill & Sons (Fresh)-2.5."


def test_product_name_length_100_is_accepted_and_101_is_rejected(
    post_category, post_product, assert_api_error
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]

    accepted = post_product(category_id, {"name": "A" * 100})
    assert accepted.status_code == 201, accepted.text
    assert len(accepted.json()["name"]) == 100

    rejected = post_product(category_id, {"name": "A" * 101})
    error = assert_api_error(rejected, 400, "VALIDATION_ERROR")
    assert any(item["field"] == "name" for item in error["errors"])


@pytest.mark.parametrize(
    "name",
    ["", "   ", "Product@Name"],
    ids=["empty", "whitespace-only", "disallowed-symbol"],
)
def test_invalid_product_names_are_rejected_without_persistence(
    name, post_category, post_product, assert_api_error, client, admin_headers
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text

    rejected = post_product(category_response.json()["id"], {"name": name})
    error = assert_api_error(rejected, 400, "VALIDATION_ERROR")
    assert any(item["field"] == "name" for item in error["errors"])

    inventory = client.get("/admin/products", headers=admin_headers)
    assert inventory.status_code == 200, inventory.text
    assert all(item["name"] != name.strip() for item in inventory.json()["items"])


def test_minimum_valid_price_is_accepted(post_category, post_product):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text

    response = post_product(
        category_response.json()["id"], {"price": 0.01}
    )
    assert response.status_code == 201, response.text
    assert response.json()["price"] == 0.01


@pytest.mark.parametrize(
    "price",
    [0, -0.01, 2.555, "not-a-price"],
    ids=["zero", "negative", "excess-precision", "text"],
)
def test_invalid_prices_are_rejected(
    price, post_category, post_product, assert_api_error
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text

    rejected = post_product(category_response.json()["id"], {"price": price})
    error = assert_api_error(rejected, 400, "VALIDATION_ERROR")
    assert any(item["field"] == "price" for item in error["errors"])


def test_impossible_expiration_calendar_date_is_rejected(
    post_category, post_product, assert_api_error
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text

    rejected = post_product(
        category_response.json()["id"], {"expirationDate": "2026-02-30"}
    )
    error = assert_api_error(rejected, 400, "VALIDATION_ERROR")
    assert any(item["field"] == "expirationDate" for item in error["errors"])


def test_negative_quantity_is_rejected_on_create_and_update(
    post_category, post_product, client, admin_headers, write_headers, assert_api_error
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]

    rejected_create = post_product(category_id, {"quantityInStock": -1})
    assert_api_error(rejected_create, 400, "VALIDATION_ERROR")

    created = post_product(category_id)
    assert created.status_code == 201, created.text
    original = created.json()
    rejected_update = client.put(
        f"/admin/products/{original['id']}",
        json=_update_body(original, quantityInStock=-1),
        headers=write_headers(),
    )
    assert_api_error(rejected_update, 400, "VALIDATION_ERROR")
    current = client.get(
        f"/admin/products/{original['id']}", headers=admin_headers
    ).json()
    assert current["quantityInStock"] == original["quantityInStock"]
    assert current["stockStatus"] == original["stockStatus"]


def test_expiration_flag_changes_at_configured_local_midnight_without_editing(
    client_factory,
    write_headers,
):
    timezone = "Europe/Kyiv"
    zone = ZoneInfo(timezone)
    expiry_date = "2026-06-15"

    with client_factory(timezone) as client:
        with time_machine.travel(
            datetime(2026, 6, 15, 12, 0, tzinfo=zone), tick=False
        ):
            category_response = client.post(
                "/admin/categories",
                json={"name": "Perishables"},
                headers=write_headers(),
            )
            assert category_response.status_code == 201, category_response.text
            category_id = category_response.json()["id"]
            created = client.post(
                "/admin/products",
                json={
                    "name": "Fresh Item",
                    "price": 1.25,
                    "quantityInStock": 11,
                    "categoryId": category_id,
                    "expirationDate": expiry_date,
                },
                headers=write_headers(),
            )
            assert created.status_code == 201, created.text
            assert created.json()["expired"] is False
            product_id = created.json()["id"]

        with time_machine.travel(
            datetime(2026, 6, 15, 23, 59, 59, 999999, tzinfo=zone),
            tick=False,
        ):
            before_boundary = client.get(
                f"/admin/products/{product_id}",
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert before_boundary.status_code == 200, before_boundary.text
            assert before_boundary.json()["expired"] is False

        with time_machine.travel(
            datetime(2026, 6, 16, 0, 0, tzinfo=zone), tick=False
        ):
            at_boundary = client.get(
                f"/admin/products/{product_id}",
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert at_boundary.status_code == 200, at_boundary.text
            product = at_boundary.json()
            assert product["expired"] is True
            assert product["stockStatus"] == "Available"

            catalog = client.get(
                "/catalog/products",
                params={
                    "search": "Fresh",
                    "categoryId": category_id,
                    "stockStatus": "Available",
                },
            )
            assert catalog.status_code == 200, catalog.text
            assert product_id not in {
                item["id"] for item in catalog.json()["items"]
            }


def test_expiration_date_null_clears_expired_flag(
    post_category, post_product, client, write_headers
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(
        category_response.json()["id"],
        {"expirationDate": "2000-01-01"},
    )
    assert created.status_code == 201, created.text
    product = created.json()
    assert product["expired"] is True

    updated = client.put(
        f"/admin/products/{product['id']}",
        json=_update_body(product, expirationDate=None),
        headers=write_headers(),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["expirationDate"] is None
    assert updated.json()["expired"] is False


def test_last_modified_is_server_generated_and_changes_only_on_success(
    client,
    post_category,
    post_product,
    admin_headers,
    write_headers,
    assert_api_error,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(category_response.json()["id"])
    assert created.status_code == 201, created.text
    product = created.json()
    created_at = _parse_timestamp(product["lastModified"])

    updated = client.put(
        f"/admin/products/{product['id']}",
        json=_update_body(product, price=2.50),
        headers=write_headers(),
    )
    assert updated.status_code == 200, updated.text
    updated_product = updated.json()
    updated_at = _parse_timestamp(updated_product["lastModified"])
    assert updated_at > created_at

    rejected = client.put(
        f"/admin/products/{product['id']}",
        json=_update_body(updated_product, price=0),
        headers=write_headers(),
    )
    assert_api_error(rejected, 400, "VALIDATION_ERROR")
    current = client.get(
        f"/admin/products/{product['id']}", headers=admin_headers
    ).json()
    assert current["lastModified"] == updated_product["lastModified"]

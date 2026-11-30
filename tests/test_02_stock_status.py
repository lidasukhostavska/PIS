"""TEST-002: REQ-F-006–REQ-F-010 and REQ-NF-002."""

from __future__ import annotations

import pytest


@pytest.mark.parametrize(
    ("quantity", "expected_status"),
    [
        (0, "Out of Stock"),
        (1, "Running Low"),
        (10, "Running Low"),
        (11, "Available"),
    ],
)
def test_stock_status_threshold_boundaries(
    quantity, expected_status, post_category, post_product
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text

    created = post_product(
        category_response.json()["id"], {"quantityInStock": quantity}
    )
    assert created.status_code == 201, created.text
    assert created.json()["quantityInStock"] == quantity
    assert created.json()["stockStatus"] == expected_status


def test_quantity_update_recalculates_stock_status_immediately_and_persists(
    client, admin_headers, write_headers, post_category, post_product
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(
        category_response.json()["id"], {"quantityInStock": 11}
    )
    assert created.status_code == 201, created.text
    product = created.json()
    assert product["stockStatus"] == "Available"

    update = {
        "name": product["name"],
        "price": product["price"],
        "quantityInStock": 10,
        "categoryId": product["category"]["id"],
        "expirationDate": product["expirationDate"],
        "version": product["version"],
    }
    response = client.put(
        f"/admin/products/{product['id']}",
        json=update,
        headers=write_headers(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["stockStatus"] == "Running Low"
    assert response.json()["quantityInStock"] == 10

    persisted = client.get(
        f"/admin/products/{product['id']}", headers=admin_headers
    )
    assert persisted.status_code == 200, persisted.text
    assert persisted.json()["stockStatus"] == "Running Low"
    assert persisted.json()["quantityInStock"] == 10


def test_expired_flag_does_not_replace_stock_status(
    client, admin_headers, write_headers, post_category, post_product
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(
        category_response.json()["id"],
        {"quantityInStock": 0, "expirationDate": "2000-01-01"},
    )
    assert created.status_code == 201, created.text
    product = created.json()
    assert product["expired"] is True
    assert product["stockStatus"] == "Out of Stock"

    updated = {
        "name": product["name"],
        "price": product["price"],
        "quantityInStock": 11,
        "categoryId": product["category"]["id"],
        "expirationDate": product["expirationDate"],
        "version": product["version"],
    }
    response = client.put(
        f"/admin/products/{product['id']}",
        json=updated,
        headers=write_headers(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["expired"] is True
    assert response.json()["stockStatus"] == "Available"

    persisted = client.get(
        f"/admin/products/{product['id']}", headers=admin_headers
    ).json()
    assert persisted["expired"] is True
    assert persisted["stockStatus"] == "Available"

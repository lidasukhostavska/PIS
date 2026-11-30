"""TEST-004: REQ-F-018–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008."""

from __future__ import annotations

from time import perf_counter

import pytest


def test_guest_catalog_uses_public_product_shape_and_excludes_expired_products(
    client, post_category, post_product
):
    category_response = post_category("Fresh")
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]

    active = post_product(
        category_id,
        {"name": "Fresh Apple", "expirationDate": None},
    )
    expired = post_product(
        category_id,
        {"name": "Old Apple", "expirationDate": "2000-01-01"},
    )
    assert active.status_code == 201, active.text
    assert expired.status_code == 201, expired.text
    assert expired.json()["expired"] is True

    response = client.get("/catalog/products")
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    returned_ids = {item["id"] for item in items}
    assert active.json()["id"] in returned_ids
    assert expired.json()["id"] not in returned_ids

    for item in items:
        assert {
            "id",
            "name",
            "price",
            "category",
            "stockStatus",
        } == set(item)
        assert not {"expirationDate", "expired", "version"} & item.keys()


def test_catalog_filters_by_category_and_stock_status(
    client, post_category, post_product
):
    bakery = post_category("Bakery")
    dairy = post_category("Dairy")
    assert bakery.status_code == 201, bakery.text
    assert dairy.status_code == 201, dairy.text

    bread = post_product(
        bakery.json()["id"], {"name": "Bread", "quantityInStock": 12}
    )
    milk = post_product(
        dairy.json()["id"], {"name": "Milk", "quantityInStock": 4}
    )
    assert bread.status_code == 201, bread.text
    assert milk.status_code == 201, milk.text

    filtered_by_category = client.get(
        "/catalog/products", params={"categoryId": bakery.json()["id"]}
    )
    assert filtered_by_category.status_code == 200, filtered_by_category.text
    assert {item["id"] for item in filtered_by_category.json()["items"]} == {
        bread.json()["id"]
    }

    filtered_by_status = client.get(
        "/catalog/products", params={"stockStatus": "Running Low"}
    )
    assert filtered_by_status.status_code == 200, filtered_by_status.text
    assert {item["id"] for item in filtered_by_status.json()["items"]} == {
        milk.json()["id"]
    }


def test_empty_filter_state_retains_selection_and_can_be_cleared(
    client, post_category
):
    empty_category = post_category("No Products")
    assert empty_category.status_code == 201, empty_category.text
    category_id = empty_category.json()["id"]

    filtered = client.get(
        "/catalog/products", params={"categoryId": category_id}
    )
    assert filtered.status_code == 200, filtered.text
    page = filtered.json()
    assert page["items"] == []
    assert page["emptyState"]["message"] == (
        "No products match the selected filters."
    )
    assert page["emptyState"]["clearFiltersAvailable"] is True
    assert page["appliedFilters"]["categoryId"] == category_id

    cleared = client.get("/catalog/products")
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["emptyState"] is None
    assert cleared.json()["appliedFilters"]["sort"] == "nameAsc"


def test_expired_products_are_excluded_from_search_and_filtered_results(
    client, post_category, post_product
):
    category_response = post_category("Produce")
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]

    expired = post_product(
        category_id,
        {
            "name": "Golden Apple",
            "quantityInStock": 12,
            "expirationDate": "2000-01-01",
        },
    )
    assert expired.status_code == 201, expired.text
    assert expired.json()["expired"] is True

    searched = client.get(
        "/catalog/products",
        params={"search": "Apple", "categoryId": category_id},
    )
    assert searched.status_code == 200, searched.text
    assert expired.json()["id"] not in {
        item["id"] for item in searched.json()["items"]
    }


def test_page_size_above_twenty_is_rejected(client, assert_api_error):
    response = client.get("/catalog/products", params={"pageSize": 21})
    assert_api_error(response, 400, "VALIDATION_ERROR")


def test_catalog_pagination_keeps_filters_sort_and_snapshot_with_id_tie_breaking(
    client, post_category, post_product
):
    category_response = post_category("Pagination")
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]
    created_ids = []
    for index in range(21):
        created = post_product(
            category_id,
            {
                "name": f"Tie-{index:02d}",
                "price": 1.00,
                "quantityInStock": 11,
            },
        )
        assert created.status_code == 201, created.text
        created_ids.append(created.json()["id"])

    filters = {
        "pageSize": 20,
        "categoryId": category_id,
        "stockStatus": "Available",
        "search": "Tie",
        "sort": "priceAsc",
    }
    first = client.get("/catalog/products", params={**filters, "page": 1})
    assert first.status_code == 200, first.text
    first_page = first.json()
    assert len(first_page["items"]) == 20
    assert first_page["page"] == 1
    assert first_page["totalPages"] == 2
    assert first_page["appliedFilters"]["categoryId"] == category_id
    assert first_page["appliedFilters"]["stockStatus"] == "Available"
    assert first_page["appliedFilters"]["search"] == "Tie"
    assert first_page["appliedFilters"]["sort"] == "priceAsc"

    second = client.get(
        "/catalog/products",
        params={
            **filters,
            "page": 2,
            "snapshotToken": first_page["snapshotToken"],
        },
    )
    assert second.status_code == 200, second.text
    second_page = second.json()
    assert len(second_page["items"]) == 1
    assert second_page["page"] == 2
    assert second_page["snapshotToken"] == first_page["snapshotToken"]
    assert second_page["appliedFilters"] == first_page["appliedFilters"]

    result_ids = [
        item["id"]
        for item in first_page["items"] + second_page["items"]
    ]
    assert len(result_ids) == len(set(result_ids)) == 21
    assert set(result_ids) == set(created_ids)
    assert result_ids in (sorted(result_ids), sorted(result_ids, reverse=True))

    repeated = client.get("/catalog/products", params={**filters, "page": 1})
    assert repeated.status_code == 200, repeated.text
    assert [
        item["id"] for item in repeated.json()["items"]
    ] == [item["id"] for item in first_page["items"]]


@pytest.mark.parametrize(
    ("sort", "expected_names"),
    [
        ("nameAsc", ["Apple", "Banana", "Pear"]),
        ("nameDesc", ["Pear", "Banana", "Apple"]),
        ("priceAsc", ["Banana", "Pear", "Apple"]),
        ("priceDesc", ["Apple", "Pear", "Banana"]),
    ],
)
def test_catalog_supports_each_documented_sort_order(
    sort, expected_names, client, post_category, post_product
):
    category_response = post_category("Sorting")
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]
    for name, price in [("Pear", 2.00), ("Apple", 3.00), ("Banana", 1.00)]:
        created = post_product(
            category_id,
            {"name": name, "price": price, "quantityInStock": 12},
        )
        assert created.status_code == 201, created.text

    response = client.get("/catalog/products", params={"sort": sort})
    assert response.status_code == 200, response.text
    assert [item["name"] for item in response.json()["items"]] == expected_names


def test_catalog_response_meets_two_second_target(client):
    started = perf_counter()
    response = client.get("/catalog/products")
    elapsed = perf_counter() - started

    assert response.status_code == 200, response.text
    assert elapsed < 2.0

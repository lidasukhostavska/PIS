"""TEST-008: REQ-F-043 from spec/addendum-001-expiring-soon.md."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
import time_machine


def _create_product(
    client,
    category_id: str,
    headers: dict[str, str],
    *,
    name: str,
    expiration_date: str | None,
):
    return client.post(
        "/admin/products",
        json={
            "name": name,
            "price": 1.25,
            "quantityInStock": 12,
            "categoryId": category_id,
            "expirationDate": expiration_date,
        },
        headers=headers,
    )


def test_days_until_expiration_is_null_without_an_expiration_date(
    client_factory, write_headers
):
    timezone = "Europe/Kyiv"
    with client_factory(timezone) as client:
        category = client.post(
            "/admin/categories",
            json={"name": "No Expiry"},
            headers=write_headers(),
        )
        assert category.status_code == 201, category.text
        product = _create_product(
            client,
            category.json()["id"],
            write_headers(),
            name="No Expiration",
            expiration_date=None,
        )
        assert product.status_code == 201, product.text
        product_body = product.json()
        assert "daysUntilExpiration" in product_body
        assert product_body["daysUntilExpiration"] is None


def test_days_until_expiration_uses_configured_local_calendar_date(
    client_factory, write_headers
):
    timezone = "Europe/Kyiv"
    zone = ZoneInfo(timezone)
    with client_factory(timezone) as client:
        with time_machine.travel(
            datetime(2026, 6, 12, 10, 0, tzinfo=zone), tick=False
        ):
            category = client.post(
                "/admin/categories",
                json={"name": "Perishables"},
                headers=write_headers(),
            )
            assert category.status_code == 201, category.text
            created = _create_product(
                client,
                category.json()["id"],
                write_headers(),
                name="Expiring Soon",
                expiration_date="2026-06-15",
            )
            assert created.status_code == 201, created.text
            product_id = created.json()["id"]
            assert created.json().get("daysUntilExpiration") == 3

        with time_machine.travel(
            datetime(2026, 6, 15, 12, 0, tzinfo=zone), tick=False
        ):
            on_expiration_date = client.get(
                f"/admin/products/{product_id}",
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert on_expiration_date.status_code == 200, on_expiration_date.text
            assert on_expiration_date.json().get("daysUntilExpiration") == 0

        with time_machine.travel(
            datetime(2026, 6, 16, 0, 0, tzinfo=zone), tick=False
        ):
            after_midnight = client.get(
                f"/admin/products/{product_id}",
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert after_midnight.status_code == 200, after_midnight.text
            assert after_midnight.json().get("daysUntilExpiration") == -1


def test_admin_expiring_within_filter_includes_only_eligible_products(
    client_factory, write_headers
):
    timezone = "Europe/Kyiv"
    zone = ZoneInfo(timezone)
    with client_factory(timezone) as client:
        with time_machine.travel(
            datetime(2026, 6, 12, 10, 0, tzinfo=zone), tick=False
        ):
            category = client.post(
                "/admin/categories",
                json={"name": "Dated Goods"},
                headers=write_headers(),
            )
            assert category.status_code == 201, category.text
            category_id = category.json()["id"]
            products = {
                "today": _create_product(
                    client,
                    category_id,
                    write_headers(),
                    name="Expires Today",
                    expiration_date="2026-06-12",
                ),
                "three_days": _create_product(
                    client,
                    category_id,
                    write_headers(),
                    name="Expires In Three Days",
                    expiration_date="2026-06-15",
                ),
                "four_days": _create_product(
                    client,
                    category_id,
                    write_headers(),
                    name="Expires In Four Days",
                    expiration_date="2026-06-16",
                ),
                "expired": _create_product(
                    client,
                    category_id,
                    write_headers(),
                    name="Already Expired",
                    expiration_date="2026-06-11",
                ),
                "undated": _create_product(
                    client,
                    category_id,
                    write_headers(),
                    name="No Expiration Date",
                    expiration_date=None,
                ),
            }
            for response in products.values():
                assert response.status_code == 201, response.text

            response = client.get(
                "/admin/products",
                params={"expiringWithinDays": 3},
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert response.status_code == 200, response.text
            expected_ids = {
                products["today"].json()["id"],
                products["three_days"].json()["id"],
            }
            items = response.json()["items"]
            actual_ids = {item["id"] for item in items}
            assert actual_ids == expected_ids
            days_by_id = {
                item["id"]: item["daysUntilExpiration"] for item in items
            }
            assert days_by_id == {
                products["today"].json()["id"]: 0,
                products["three_days"].json()["id"]: 3,
            }


@pytest.mark.parametrize("days", [-1, 366])
def test_expiring_within_out_of_range_values_are_rejected(
    client, admin_headers, assert_api_error, days
):
    response = client.get(
        "/admin/products",
        params={"expiringWithinDays": days},
        headers=admin_headers,
    )
    assert_api_error(response, 400, "VALIDATION_ERROR")


def test_guest_catalog_product_does_not_expose_days_until_expiration(
    client, post_category, post_product
):
    category = post_category("Future Dated")
    assert category.status_code == 201, category.text
    product = post_product(
        category.json()["id"],
        {"name": "Guest Visible Product", "expirationDate": "2099-12-31"},
    )
    assert product.status_code == 201, product.text

    catalog = client.get("/catalog/products")
    assert catalog.status_code == 200, catalog.text
    item = next(
        item for item in catalog.json()["items"] if item["id"] == product.json()["id"]
    )
    assert "daysUntilExpiration" not in item

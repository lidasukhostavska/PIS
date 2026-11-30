"""TEST-009: REQ-F-044 from spec/addendum-002-web-ui.md."""

from __future__ import annotations

import pytest


UI_PATHS = ("/", "/ui")
REQUIRED_UI_BINDINGS = (
    "Guest Catalog",
    "Admin Inventory",
    "categoryId",
    "stockStatus",
    "search",
    "sort",
    "page",
    "pageSize",
    "/catalog/products",
    "/admin/products",
    "/admin/categories",
    "Idempotency-Key",
    "expiringWithinDays",
    "daysUntilExpiration",
    "expired",
)


@pytest.mark.parametrize("path", UI_PATHS)
def test_public_ui_route_serves_catalog_and_inventory_controls(client, path):
    response = client.get(path)

    assert response.status_code == 200, response.text
    content_type = response.headers.get("content-type", "").lower()
    assert content_type.startswith("text/html")
    assert "charset=utf-8" in content_type
    for binding in REQUIRED_UI_BINDINGS:
        assert binding in response.text


@pytest.mark.parametrize("path", UI_PATHS)
def test_public_ui_source_does_not_expose_admin_credentials(
    client, admin_headers, path
):
    response = client.get(path)

    assert response.status_code == 200, response.text
    token = admin_headers["Authorization"].removeprefix("Bearer ")
    assert token not in response.text
    assert "ADMIN_BEARER_TOKEN=" not in response.text

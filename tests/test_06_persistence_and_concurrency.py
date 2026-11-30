"""TEST-006: REQ-F-035–REQ-F-037, REQ-F-040, REQ-NF-003, REQ-NF-006–REQ-NF-007."""

from __future__ import annotations

import sqlite3
from uuid import uuid4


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


def test_stale_concurrent_update_returns_conflict_without_overwriting(
    client_factory,
    post_category,
    post_product,
    write_headers,
    assert_api_error,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(category_response.json()["id"], {"quantityInStock": 8})
    assert created.status_code == 201, created.text
    original = created.json()

    with client_factory() as admin_a, client_factory() as admin_b:
        first_read = admin_a.get(
            f"/admin/products/{original['id']}",
            headers={"Authorization": "Bearer test-admin-token"},
        )
        second_read = admin_b.get(
            f"/admin/products/{original['id']}",
            headers={"Authorization": "Bearer test-admin-token"},
        )
        assert first_read.status_code == 200, first_read.text
        assert second_read.status_code == 200, second_read.text
        assert first_read.json()["version"] == second_read.json()["version"]

        committed = admin_a.put(
            f"/admin/products/{original['id']}",
            json=_update_body(first_read.json(), quantityInStock=12),
            headers=write_headers(),
        )
        assert committed.status_code == 200, committed.text

        stale = admin_b.put(
            f"/admin/products/{original['id']}",
            json=_update_body(second_read.json(), quantityInStock=15),
            headers=write_headers(),
        )
        conflict = assert_api_error(stale, 409, "VERSION_CONFLICT")
        assert "changed by another Admin" in conflict["detail"]

        current = admin_b.get(
            f"/admin/products/{original['id']}",
            headers={"Authorization": "Bearer test-admin-token"},
        )
        assert current.status_code == 200, current.text
        assert current.json()["quantityInStock"] == 12
        assert current.json()["stockStatus"] == "Available"
        assert current.json()["version"] == committed.json()["version"]


def test_identical_product_idempotency_replay_returns_original_without_duplicate(
    client,
    admin_headers,
    post_category,
    write_headers,
    assert_api_error,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]
    key = str(uuid4())
    body = {
        "name": "Idempotent Product",
        "price": 1.25,
        "quantityInStock": 5,
        "categoryId": category_id,
        "expirationDate": None,
    }
    headers = write_headers(key)

    first = client.post("/admin/products", json=body, headers=headers)
    assert first.status_code == 201, first.text
    replay = client.post("/admin/products", json=body, headers=headers)
    assert replay.status_code == 201, replay.text
    assert replay.json() == first.json()

    inventory = client.get("/admin/products", headers=admin_headers)
    assert inventory.status_code == 200, inventory.text
    assert inventory.json()["totalItems"] == 1
    assert len(inventory.json()["items"]) == 1

    different_body = {**body, "name": "Different Body"}
    conflict = client.post(
        "/admin/products", json=different_body, headers=headers
    )
    assert_api_error(conflict, 409, "IDEMPOTENCY_KEY_REUSE")
    current = client.get(
        f"/admin/products/{first.json()['id']}", headers=admin_headers
    )
    assert current.status_code == 200, current.text
    assert current.json()["name"] == "Idempotent Product"


def test_category_idempotency_replay_and_key_reuse_conflict(
    client, admin_headers, write_headers, assert_api_error
):
    key = str(uuid4())
    headers = write_headers(key)

    first = client.post(
        "/admin/categories", json={"name": "Idempotent Category"}, headers=headers
    )
    assert first.status_code == 201, first.text
    replay = client.post(
        "/admin/categories", json={"name": "Idempotent Category"}, headers=headers
    )
    assert replay.status_code == 201, replay.text
    assert replay.json() == first.json()

    conflict = client.post(
        "/admin/categories", json={"name": "Other Category"}, headers=headers
    )
    assert_api_error(conflict, 409, "IDEMPOTENCY_KEY_REUSE")
    categories = client.get("/admin/categories", headers=admin_headers)
    assert categories.status_code == 200, categories.text
    assert categories.json()["totalItems"] == 1


def test_missing_idempotency_key_is_rejected_without_creating_a_product(
    client, admin_headers, post_category, assert_api_error
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    before = client.get("/admin/products", headers=admin_headers)
    assert before.status_code == 200, before.text

    response = client.post(
        "/admin/products",
        json={
            "name": "Missing Key Product",
            "price": 1.25,
            "quantityInStock": 4,
            "categoryId": category_response.json()["id"],
            "expirationDate": None,
        },
        headers=admin_headers,
    )
    assert_api_error(response, 400, "VALIDATION_ERROR")

    after = client.get("/admin/products", headers=admin_headers)
    assert after.status_code == 200, after.text
    assert after.json() == before.json()


def test_reconnect_reads_previously_committed_product(
    client_factory, post_category, post_product, admin_headers
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(category_response.json()["id"])
    assert created.status_code == 201, created.text
    product = created.json()

    with client_factory() as reconnected_client:
        read = reconnected_client.get(
            f"/admin/products/{product['id']}", headers=admin_headers
        )
        assert read.status_code == 200, read.text
        assert read.json() == product


def test_product_deleted_by_another_session_cannot_be_updated_or_restored(
    client_factory,
    post_category,
    post_product,
    write_headers,
    assert_api_error,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(category_response.json()["id"])
    assert created.status_code == 201, created.text
    product = created.json()

    with client_factory() as admin_a, client_factory() as admin_b:
        deleted = admin_a.delete(
            f"/admin/products/{product['id']}",
            headers={"Authorization": "Bearer test-admin-token"},
        )
        assert deleted.status_code == 204, deleted.text

        stale_update = admin_b.put(
            f"/admin/products/{product['id']}",
            json=_update_body(product, quantityInStock=7),
            headers=write_headers(),
        )
        error = assert_api_error(
            stale_update, 404, "PRODUCT_NOT_FOUND"
        )
        assert error["detail"] == (
            "Product no longer exists. Refresh the inventory and try again."
        )

        stale_delete = admin_b.delete(
            f"/admin/products/{product['id']}",
            headers={"Authorization": "Bearer test-admin-token"},
        )
        assert_api_error(stale_delete, 404, "PRODUCT_NOT_FOUND")


def test_sqlite_persistence_failure_is_safe_and_preserves_committed_state(
    client,
    admin_headers,
    post_category,
    post_product,
    write_headers,
    monkeypatch,
    assert_api_error,
):
    category_response = post_category()
    assert category_response.status_code == 201, category_response.text
    created = post_product(
        category_response.json()["id"], {"quantityInStock": 8}
    )
    assert created.status_code == 201, created.text
    product = created.json()

    def fail_sqlite_connection(*_args, **_kwargs):
        raise sqlite3.OperationalError("simulated private SQL failure")

    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", fail_sqlite_connection)
        failed_update = client.put(
            f"/admin/products/{product['id']}",
            json=_update_body(product, name="Uncommitted Name", quantityInStock=15),
            headers=write_headers(),
        )

    error = assert_api_error(
        failed_update, 503, "PERSISTENCE_UNAVAILABLE"
    )
    assert "not saved" in error["detail"].casefold()
    assert "simulated private SQL failure" not in failed_update.text
    assert "OperationalError" not in failed_update.text
    assert "traceback" not in failed_update.text.casefold()

    persisted = client.get(
        f"/admin/products/{product['id']}", headers=admin_headers
    )
    assert persisted.status_code == 200, persisted.text
    assert persisted.json() == product

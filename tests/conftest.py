from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx import Response as ClientResponse

from src.core.config import Settings
from src.main import create_app


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    return tmp_path / "test-inventory.sqlite3"


@pytest.fixture
def client_factory(database_path: Path) -> Callable[..., TestClient]:
    def create_client(system_timezone: str = "UTC") -> TestClient:
        settings = Settings(
            database_path=database_path,
            admin_bearer_token="test-admin-token",
            system_timezone=system_timezone,
        )
        return TestClient(create_app(settings))

    return create_client


@pytest.fixture
def client(client_factory: Callable[..., TestClient]) -> Iterator[TestClient]:
    with client_factory() as test_client:
        yield test_client


@pytest.fixture
def admin_headers() -> dict[str, str]:
    return {"Authorization": "Bearer test-admin-token"}


@pytest.fixture
def idempotency_headers() -> dict[str, str]:
    return {"Idempotency-Key": str(uuid4())}


@pytest.fixture
def write_headers(
    admin_headers: dict[str, str],
) -> Callable[[str | None], dict[str, str]]:
    def build_headers(key: str | None = None) -> dict[str, str]:
        return {
            **admin_headers,
            "Idempotency-Key": key or str(uuid4()),
        }

    return build_headers


@pytest.fixture
def post_category(
    client: TestClient,
    write_headers: Callable[[str | None], dict[str, str]],
) -> Callable[..., ClientResponse]:
    def send_category(
        name: str = "Bakery", *, idempotency_key: str | None = None
    ) -> ClientResponse:
        return client.post(
            "/admin/categories",
            json={"name": name},
            headers=write_headers(idempotency_key),
        )

    return send_category


@pytest.fixture
def post_product(
    client: TestClient,
    write_headers: Callable[[str | None], dict[str, str]],
) -> Callable[..., ClientResponse]:
    def send_product(
        category_id: str,
        overrides: dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> ClientResponse:
        body: dict[str, Any] = {
            "name": "Test Product",
            "price": 1.25,
            "quantityInStock": 12,
            "categoryId": category_id,
            "expirationDate": None,
        }
        body.update(overrides or {})
        return client.post(
            "/admin/products",
            json=body,
            headers=write_headers(idempotency_key),
        )

    return send_product


@pytest.fixture
def assert_api_error() -> Callable[[ClientResponse, int, str], dict[str, Any]]:
    def assert_error(
        response: ClientResponse, status_code: int, code: str
    ) -> dict[str, Any]:
        assert response.status_code == status_code, response.text
        payload = response.json()
        assert {"code", "title", "status", "detail"} <= payload.keys()
        assert payload["status"] == status_code
        assert payload["code"] == code
        return payload

    return assert_error

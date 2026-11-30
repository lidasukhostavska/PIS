"""Contract and structured-logging verification for the live FastAPI app."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
import yaml

from src.core.logger import get_logger


_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
_SUCCESS_STATUSES = {"200", "201", "202", "204"}
_SCHEMA_ATTRIBUTES = (
    "type",
    "format",
    "enum",
    "minimum",
    "maximum",
    "minLength",
    "maxLength",
    "default",
)


def _resolve(document: dict[str, Any], value: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in value:
        siblings = {key: item for key, item in value.items() if key != "$ref"}
        target = document
        for segment in value["$ref"].removeprefix("#/").split("/"):
            target = target[segment]
        value = {**target, **siblings}
    return value


def _schema_without_null(
    document: dict[str, Any], schema: dict[str, Any]
) -> dict[str, Any]:
    resolved = _resolve(document, schema)
    alternatives = resolved.get("anyOf")
    if alternatives is not None:
        non_null = [item for item in alternatives if item.get("type") != "null"]
        if len(non_null) == 1:
            return _schema_without_null(document, non_null[0])
    return resolved


def _all_parameters(
    document: dict[str, Any],
    path_item: dict[str, Any],
    operation: dict[str, Any],
) -> dict[tuple[str, str], dict[str, Any]]:
    parameters: dict[tuple[str, str], dict[str, Any]] = {}
    for parameter in [*path_item.get("parameters", []), *operation.get("parameters", [])]:
        resolved = _resolve(document, parameter)
        parameters[(resolved["name"], resolved["in"])] = resolved
    return parameters


def _assert_schema_compatibility(
    contract: dict[str, Any],
    live: dict[str, Any],
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> None:
    expected = _schema_without_null(contract, expected)
    actual = _schema_without_null(live, actual)
    for attribute in _SCHEMA_ATTRIBUTES:
        if attribute in expected:
            assert actual.get(attribute) == expected[attribute]
    if expected.get("type") == "array":
        _assert_schema_compatibility(
            contract,
            live,
            expected["items"],
            actual["items"],
        )


@pytest.fixture
def api_contract() -> dict[str, Any]:
    contract_path = Path(__file__).parents[1] / "spec" / "openapi.yaml"
    return yaml.safe_load(contract_path.read_text(encoding="utf-8"))


def test_live_openapi_matches_paths_operations_and_request_contract(
    client, api_contract: dict[str, Any]
):
    live = client.get("/openapi.json").json()
    expected_paths = api_contract["paths"]
    live_paths = live["paths"]
    ui_paths = {"/", "/ui"}
    live_rest_paths = {
        path: path_item
        for path, path_item in live_paths.items()
        if path not in ui_paths
    }
    assert set(live_rest_paths) == set(expected_paths)

    for path, contract_path_item in expected_paths.items():
        live_path_item = live_rest_paths[path]
        expected_methods = {
            method
            for method in contract_path_item
            if method in _HTTP_METHODS
        }
        live_methods = {method for method in live_path_item if method in _HTTP_METHODS}
        assert live_methods == expected_methods

        for method in expected_methods:
            expected_operation = contract_path_item[method]
            live_operation = live_path_item[method]
            assert live_operation["operationId"] == expected_operation["operationId"]
            expected_responses = expected_operation["responses"]
            assert set(live_operation["responses"]) == set(expected_responses)

            expected_parameters = _all_parameters(
                api_contract,
                contract_path_item,
                expected_operation,
            )
            live_parameters = _all_parameters(
                live,
                live_path_item,
                live_operation,
            )
            assert set(live_parameters) == set(expected_parameters)
            for parameter_key, contract_parameter in expected_parameters.items():
                live_parameter = live_parameters[parameter_key]
                assert live_parameter.get("required", False) == contract_parameter.get(
                    "required", False
                )
                _assert_schema_compatibility(
                    api_contract,
                    live,
                    contract_parameter["schema"],
                    live_parameter["schema"],
                )

            expected_security = expected_operation.get("security", [])
            assert live_operation.get("security", []) == expected_security
            for security_requirement in expected_security:
                for scheme_name in security_requirement:
                    expected_scheme = api_contract["components"]["securitySchemes"][
                        scheme_name
                    ]
                    live_scheme = live["components"]["securitySchemes"][scheme_name]
                    for attribute in ("type", "scheme", "bearerFormat"):
                        if attribute in expected_scheme:
                            assert live_scheme.get(attribute) == expected_scheme[attribute]

            for status, contract_response in expected_responses.items():
                expected_response = _resolve(api_contract, contract_response)
                live_response = live_operation["responses"][status]
                expected_headers = expected_response.get("headers", {})
                live_headers = live_response.get("headers", {})
                assert set(live_headers) == set(expected_headers)
                for header_name, expected_header in expected_headers.items():
                    _assert_schema_compatibility(
                        api_contract,
                        live,
                        expected_header["schema"],
                        live_headers[header_name]["schema"],
                    )
                if status in _SUCCESS_STATUSES:
                    continue
                expected_schema = expected_response["content"]["application/json"]["schema"]
                actual_schema = live_response["content"][
                    "application/json"
                ]["schema"]
                assert expected_schema["$ref"].endswith("/ApiError")
                assert actual_schema["$ref"].endswith("/ApiError")

    expected_error = api_contract["components"]["schemas"]["ApiError"]
    live_error = live["components"]["schemas"]["ApiError"]
    assert live_error["required"] == expected_error["required"]
    assert live_error["additionalProperties"] == expected_error["additionalProperties"]
    assert set(live_error["properties"]) == set(expected_error["properties"])
    for property_name, expected_property in expected_error["properties"].items():
        _assert_schema_compatibility(
            api_contract,
            live,
            expected_property,
            live_error["properties"][property_name],
        )

    expected_product = api_contract["components"]["schemas"]["Product"]
    live_product = live["components"]["schemas"]["Product"]
    assert "daysUntilExpiration" in expected_product["required"]
    assert "daysUntilExpiration" in live_product["required"]
    expected_days = expected_product["properties"]["daysUntilExpiration"]
    live_days = live_product["properties"]["daysUntilExpiration"]
    _assert_schema_compatibility(
        api_contract,
        live,
        expected_days,
        live_days,
    )
    assert expected_days["readOnly"] is True
    assert live_days["readOnly"] is True
    assert expected_days["nullable"] is True
    assert (
        live_days.get("nullable") is True
        or any(
            alternative.get("type") == "null"
            for alternative in live_days.get("anyOf", [])
        )
    )
    expected_catalog_product = api_contract["components"]["schemas"][
        "CatalogProduct"
    ]
    live_catalog_product = live["components"]["schemas"]["CatalogProduct"]
    assert "daysUntilExpiration" not in expected_catalog_product["properties"]
    assert "daysUntilExpiration" not in live_catalog_product["properties"]


@pytest.fixture
def log_file_window():
    log_path = Path(__file__).parents[1] / "logs" / "app.log"
    initial_contents = log_path.read_bytes()
    initial_size = len(initial_contents)
    try:
        yield log_path, initial_size
    finally:
        for handler in get_logger().handlers:
            handler.flush()
        log_path.write_bytes(initial_contents)


def _read_logged_records(log_path: Path, start: int) -> list[dict[str, Any]]:
    for handler in get_logger().handlers:
        handler.flush()
    appended = log_path.read_bytes()[start:].decode("utf-8")
    return [json.loads(line) for line in appended.splitlines() if line.strip()]


def test_crud_errors_and_catalog_actions_write_safe_structured_logs(
    client,
    admin_headers,
    write_headers,
    post_category,
    post_product,
    log_file_window,
    monkeypatch,
):
    log_path, start = log_file_window
    category_response = post_category("Log Category")
    assert category_response.status_code == 201, category_response.text
    category_id = category_response.json()["id"]

    created = post_product(category_id, {"quantityInStock": 10})
    assert created.status_code == 201, created.text
    product = created.json()

    read = client.get(
        f"/admin/products/{product['id']}",
        headers=admin_headers,
    )
    assert read.status_code == 200, read.text
    updated = client.put(
        f"/admin/products/{product['id']}",
        json={
            "name": product["name"],
            "price": product["price"],
            "quantityInStock": 11,
            "categoryId": category_id,
            "expirationDate": product["expirationDate"],
            "version": product["version"],
        },
        headers=write_headers(),
    )
    assert updated.status_code == 200, updated.text

    catalog = client.get("/catalog/products", params={"search": "log"})
    assert catalog.status_code == 200, catalog.text
    expiring_soon = client.get(
        "/admin/products",
        params={"expiringWithinDays": 3},
        headers=admin_headers,
    )
    assert expiring_soon.status_code == 200, expiring_soon.text
    invalid_expiring_filter = client.get(
        "/admin/products",
        params={"expiringWithinDays": -1},
        headers=admin_headers,
    )
    assert invalid_expiring_filter.status_code == 400, invalid_expiring_filter.text
    denied = client.get("/admin/products")
    assert denied.status_code == 401, denied.text
    invalid = client.get("/catalog/products", params={"pageSize": 21})
    assert invalid.status_code == 400, invalid.text

    stale = client.put(
        f"/admin/products/{product['id']}",
        json={
            "name": product["name"],
            "price": product["price"],
            "quantityInStock": 12,
            "categoryId": category_id,
            "expirationDate": product["expirationDate"],
            "version": product["version"],
        },
        headers=write_headers(),
    )
    assert stale.status_code == 409, stale.text

    deleted = client.delete(
        f"/admin/products/{product['id']}",
        headers=admin_headers,
    )
    assert deleted.status_code == 204, deleted.text
    deleted_category = client.delete(
        f"/admin/categories/{category_id}",
        headers=admin_headers,
    )
    assert deleted_category.status_code == 204, deleted_category.text

    private_sql_message = "private SQL diagnostic must not be logged"

    def fail_connect(*_args: Any, **_kwargs: Any):
        del _args, _kwargs
        raise sqlite3.OperationalError(private_sql_message)

    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", fail_connect)
        unavailable = client.get("/admin/products", headers=admin_headers)
    assert unavailable.status_code == 503, unavailable.text

    records = _read_logged_records(log_path, start)
    assert records
    for record in records:
        assert {"timestamp", "level", "component", "operation", "metadata"} <= set(
            record
        )
        datetime.fromisoformat(record["timestamp"])
        assert isinstance(record["metadata"], dict)
        assert not {
            "authorization",
            "token",
            "request_body",
            "sql",
            "sql_error",
        } & set(record["metadata"])
        assert "test-admin-token" not in json.dumps(record)
        assert private_sql_message not in json.dumps(record)

    events = {record["event"] for record in records}
    assert {
        "category_created",
        "product_created",
        "stock_status_recalculated",
        "product_updated",
        "product_deleted",
        "category_deleted",
        "catalog_query",
        "inventory_expiring_soon_filter",
        "authorization_denial",
        "validation_failure",
        "optimistic_lock_conflict",
        "persistence_error",
    } <= events
    expiring_filter_log = next(
        record
        for record in records
        if record["event"] == "inventory_expiring_soon_filter"
    )
    assert expiring_filter_log["metadata"]["expiring_within_days"] == 3
    assert expiring_filter_log["metadata"]["filter_names"] == [
        "expiringWithinDays"
    ]
    assert any(
        record["event"] == "validation_failure"
        and "expiringWithinDays"
        in record["metadata"].get("validation_fields", [])
        for record in records
    )
    assert any(
        record["event"] == "request_started"
        and record["metadata"].get("method") == "GET"
        and record["metadata"].get("path", "").startswith("/admin/products/")
        for record in records
    )

    stock_change = next(
        record
        for record in records
        if record["event"] == "stock_status_recalculated"
        and record["metadata"].get("previous_stock_status") == "Running Low"
    )
    assert stock_change["metadata"]["stock_status"] == "Available"

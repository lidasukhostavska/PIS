"""SQLite helpers for durable idempotency request and response records."""

from __future__ import annotations

import hashlib
import json
import sqlite3

from pydantic import BaseModel

from src.core.exceptions import IdempotencyKeyReuseError


def canonical_request_hash(payload: BaseModel) -> str:
    """Hash a normalized API request independently of JSON key order.

    Args:
        payload: Pydantic request model serialized with contract aliases.

    Returns:
        A SHA-256 digest of the canonical JSON representation.
    """
    canonical = json.dumps(
        payload.model_dump(mode="json", by_alias=True),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def find_idempotent_response(
    connection: sqlite3.Connection,
    operation_scope: str,
    idempotency_key: str,
    payload_hash: str,
) -> str | None:
    """Find a previous response or detect conflicting reuse of its key.

    Args:
        connection: Active SQLite connection.
        operation_scope: HTTP method and route scope for the request.
        idempotency_key: Caller-provided key, stored only as a digest.
        payload_hash: Canonical hash of the current request body.

    Returns:
        The previously stored response JSON, or ``None`` when not found.

    Raises:
        IdempotencyKeyReuseError: If the stored payload differs.
    """
    key_hash = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
    row = connection.execute(
        """
        SELECT request_hash, response_body
        FROM idempotency_records
        WHERE operation_scope = ? AND key_hash = ?
        """,
        (operation_scope, key_hash),
    ).fetchone()
    if row is None:
        return None
    if row["request_hash"] != payload_hash:
        raise IdempotencyKeyReuseError
    return str(row["response_body"])


def save_idempotent_response(
    connection: sqlite3.Connection,
    operation_scope: str,
    idempotency_key: str,
    payload_hash: str,
    response_body: str,
) -> None:
    """Save a request's original response within its write transaction.

    Args:
        connection: Active SQLite connection and transaction.
        operation_scope: HTTP method and route scope for the request.
        idempotency_key: Caller-provided key, stored only as a digest.
        payload_hash: Canonical hash of the request body.
        response_body: Serialized response to replay for an identical request.
    """
    key_hash = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
    connection.execute(
        """
        INSERT INTO idempotency_records (
            operation_scope, key_hash, request_hash, response_body
        ) VALUES (?, ?, ?, ?)
        """,
        (
            operation_scope,
            key_hash,
            payload_hash,
            response_body,
        ),
    )

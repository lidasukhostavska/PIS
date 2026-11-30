from __future__ import annotations

import hashlib
import json
import sqlite3

from pydantic import BaseModel

from src.core.exceptions import IdempotencyKeyReuseError


def canonical_request_hash(payload: BaseModel) -> str:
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

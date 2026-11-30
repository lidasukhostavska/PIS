from __future__ import annotations

from typing import Any

from src.models.schemas import ApiError


_ERROR_DESCRIPTIONS = {
    400: "Request validation failed; no data was written.",
    401: "Authentication is required or credentials are invalid.",
    403: "Authenticated caller is not authorized for this operation.",
    404: "Requested resource was not found.",
    409: "The requested operation conflicts with current state.",
    503: "Persistence/network service unavailable; operation was not saved.",
}


def error_responses(*status_codes: int) -> dict[int, dict[str, Any]]:
    responses = {
        status_code: {
            "model": ApiError,
            "description": _ERROR_DESCRIPTIONS[status_code],
        }
        for status_code in status_codes
    }
    if 503 in responses:
        responses[503]["headers"] = {
            "Retry-After": {
                "description": "Optional retry delay in seconds.",
                "schema": {"type": "integer", "minimum": 0},
            }
        }
    return responses


def created_resource_response(
    description: str,
    location_description: str,
) -> dict[str, Any]:
    return {
        "description": description,
        "headers": {
            "Location": {
                "description": location_description,
                "schema": {"type": "string", "format": "uri-reference"},
            }
        },
    }

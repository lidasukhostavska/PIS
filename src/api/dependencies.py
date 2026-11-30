from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

admin_bearer = HTTPBearer(
    scheme_name="AdminBearer",
    bearerFormat="opaque Admin access token",
    auto_error=False,
)


def require_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(admin_bearer),
) -> None:
    raise NotImplementedError("Admin bearer authentication is not implemented yet.")

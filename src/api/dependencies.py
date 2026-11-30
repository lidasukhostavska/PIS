"""FastAPI dependencies for Admin authorization and service construction."""

from __future__ import annotations

import hmac

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.config import Settings
from src.repositories.catalog_repo import CatalogRepository
from src.repositories.category_repo import CategoryRepository
from src.repositories.product_repo import ProductRepository
from src.services.catalog_service import CatalogService
from src.services.category_service import CategoryService
from src.services.product_service import ProductService

admin_bearer = HTTPBearer(
    scheme_name="AdminBearer",
    bearerFormat="opaque Admin access token",
    auto_error=False,
)


def require_admin(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(admin_bearer),
) -> None:
    """Require a valid configured bearer token for Admin operations.

    Args:
        request: Current request, including application settings.
        credentials: Optional bearer credentials parsed by FastAPI.

    Raises:
        HTTPException: If credentials are missing or do not match the token.
    """
    configured_token = request.app.state.settings.admin_bearer_token
    valid_token = (
        configured_token is not None
        and credentials is not None
        and hmac.compare_digest(credentials.credentials, configured_token)
    )
    if not valid_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_category_service(request: Request) -> CategoryService:
    """Construct the category service for the current application settings.

    Args:
        request: Current request with application configuration.

    Returns:
        A category service backed by the configured SQLite database.
    """
    settings: Settings = request.app.state.settings
    return CategoryService(CategoryRepository(settings))


def get_product_service(request: Request) -> ProductService:
    """Construct the product service for the current application settings.

    Args:
        request: Current request with application configuration.

    Returns:
        A product service backed by the configured SQLite database.
    """
    settings: Settings = request.app.state.settings
    return ProductService(ProductRepository(settings), settings)


def get_catalog_service(request: Request) -> CatalogService:
    """Construct the catalog service and its required domain services.

    Args:
        request: Current request with application configuration.

    Returns:
        A catalog service with product, category, and snapshot dependencies.
    """
    settings: Settings = request.app.state.settings
    return CatalogService(
        get_product_service(request),
        get_category_service(request),
        CatalogRepository(settings),
        settings,
    )

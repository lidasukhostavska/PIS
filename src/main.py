"""FastAPI application factory and API-wide error/logging handlers."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from typing import Any, AsyncGenerator
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.routes_admin import router as admin_router
from src.api.routes_catalog import router as catalog_router
from src.core.config import Settings
from src.core.errors import build_api_error, persistence_unavailable
from src.core.exceptions import ApiErrorException, PersistenceUnavailableError
from src.core.logger import configure_logger, log_event
from src.models.schemas import ApiError, ValidationErrorItem
from src.repositories.database import (
    database_connection,
    initialize_schema,
    transaction,
)


def _error_response(
    error: ApiError,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Serialize a structured API error using contract field aliases.

    Args:
        error: Validated error response model.
        headers: Optional HTTP headers, such as ``WWW-Authenticate``.

    Returns:
        A JSON response with the error's status and contract representation.
    """
    return JSONResponse(
        status_code=error.status,
        content=error.model_dump(mode="json", by_alias=True, exclude_none=True),
        headers=headers,
    )


def _validation_field(location: tuple[Any, ...]) -> str:
    ignored_parts = {"body", "query", "path", "header"}
    return ".".join(str(part) for part in location if part not in ignored_parts)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the application, routers, persistence lifecycle, and handlers.

    Args:
        settings: Optional settings override, useful for isolated environments.

    Returns:
        A configured FastAPI application.

    Note:
        Public UI routes are intentionally excluded from the REST OpenAPI
        contract; all inventory and category endpoints remain Admin-protected.
    """
    app_settings = settings or Settings()
    configure_logger()
    ui_file = Path(__file__).resolve().parents[1] / "static" / "index.html"

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        """Initialize the SQLite schema before serving requests.

        Args:
            _: FastAPI application being started.

        Yields:
            Control to the server after schema initialization.
        """
        with database_connection(app_settings, "initialize_schema") as connection:
            with transaction(connection):
                initialize_schema(connection)
        yield

    app = FastAPI(
        title="Store Inventory and Public Catalog API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.openapi_version = "3.0.3"
    app.state.settings = app_settings
    app.include_router(catalog_router)
    app.include_router(admin_router)

    @app.get("/", include_in_schema=False)
    @app.get("/ui", include_in_schema=False)
    async def serve_web_ui() -> FileResponse:
        """Serve the public static Guest and Admin browser interface."""
        return FileResponse(
            ui_file,
            media_type="text/html; charset=utf-8",
        )

    def contract_openapi() -> dict[str, Any]:
        """Build the REST schema while removing framework-only responses.

        Returns:
            The OpenAPI document for the catalog and inventory API.
        """
        if app.openapi_schema is not None:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            openapi_version=app.openapi_version,
            routes=app.routes,
            description=(
                "REST contract for Guest catalog reads and authenticated Admin "
                "inventory and category management. Excludes shopping carts, "
                "checkout, payments, supplier management, user registration, "
                "and multi-location inventory."
            ),
            tags=[
                {"name": "Catalog", "description": "Public catalog reads for Guests."},
                {
                    "name": "Inventory",
                    "description": "Admin-only product inventory operations.",
                },
                {
                    "name": "Categories",
                    "description": "Public category choices and Admin category management.",
                },
            ],
        )
        schema["info"]["license"] = {
            "name": "MIT",
            "url": "https://opensource.org/license/mit",
        }
        schema["servers"] = [
            {
                "url": "https://api.example.invalid",
                "description": "Deployment placeholder; replace with the approved deployment URL.",
            }
        ]
        security_scheme = schema["components"]["securitySchemes"].get("AdminBearer")
        if security_scheme is not None:
            security_scheme["description"] = (
                "Admin authorization credential. Token issuance is outside this "
                "API contract; all /admin operations require an authenticated "
                "Admin identity."
            )
        for path_item in schema["paths"].values():
            for operation in path_item.values():
                if not isinstance(operation, dict) or "responses" not in operation:
                    continue
                operation["responses"].pop("422", None)
                for parameter in operation.get("parameters", []):
                    if (
                        parameter.get("name") == "sort"
                        and parameter.get("in") == "query"
                    ):
                        parameter["schema"]["default"] = "nameAsc"
        app.openapi_schema = schema
        return schema

    app.openapi = contract_openapi  # type: ignore[method-assign]

    @app.middleware("http")
    async def request_response_logging(request: Request, call_next: Any) -> Response:
        """Log request start and completion with safe HTTP metadata.

        Args:
            request: Incoming HTTP request.
            call_next: FastAPI middleware continuation.

        Returns:
            The response produced by the downstream application.
        """
        request_id = str(uuid4())
        request.state.request_id = request_id
        started = perf_counter()
        response: Response | None = None
        log_event(
            logging.INFO,
            "request_started",
            component="http",
            operation="request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )
        try:
            response = await call_next(request)
            return response
        finally:
            log_event(
                logging.INFO
                if response is None or response.status_code < 400
                else logging.WARNING,
                "response_completed",
                component="http",
                operation="response",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code if response is not None else 500,
                duration_ms=round((perf_counter() - started) * 1000, 3),
            )

    @app.exception_handler(ApiErrorException)
    async def handle_api_error(
        request: Request, exception: ApiErrorException
    ) -> JSONResponse:
        """Convert a service-layer API error to its HTTP response.

        Args:
            request: Request that produced the error.
            exception: Domain exception containing a structured API error.

        Returns:
            JSON response using the error's status and safe detail.
        """
        error = exception.error
        if error.status in {400, 401, 403, 409, 503}:
            log_event(
                logging.WARNING if error.status < 500 else logging.ERROR,
                "api_error",
                component="api",
                operation="error_response",
                request_id=getattr(request.state, "request_id", ""),
                method=request.method,
                path=request.url.path,
                status_code=error.status,
                code=error.code,
            )
        return _error_response(error)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        request: Request, exception: RequestValidationError
    ) -> JSONResponse:
        """Translate FastAPI/Pydantic input errors into the API error schema.

        Args:
            request: Request containing invalid input.
            exception: Framework validation details.

        Returns:
            HTTP 400 response with field-specific validation issues.
        """
        validation_fields = [
            field
            for field in (
                _validation_field(tuple(issue.get("loc", ())))
                for issue in exception.errors()
            )
            if field
        ]
        errors = [
            ValidationErrorItem(
                field=_validation_field(tuple(issue.get("loc", ()))),
                message=str(issue.get("msg", "Invalid value.")),
            )
            for issue in exception.errors()
        ]
        log_event(
            logging.WARNING,
            "validation_failure",
            component="api",
            operation="request_validation",
            request_id=getattr(request.state, "request_id", ""),
            method=request.method,
            path=request.url.path,
            status_code=400,
            error_count=len(errors),
            validation_fields=validation_fields,
        )
        return _error_response(
            build_api_error(
                "VALIDATION_ERROR",
                "Request validation failed",
                400,
                "One or more fields are invalid.",
                errors=errors,
            )
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request, exception: StarletteHTTPException
    ) -> JSONResponse:
        """Translate known HTTP exceptions into safe API error responses.

        Args:
            request: Request that produced the HTTP exception.
            exception: Framework exception with status and response headers.

        Returns:
            Standardized response for authorization and not-found failures.
        """
        error_details = {
            401: (
                "AUTHENTICATION_REQUIRED",
                "Authentication required",
                "Authentication is required.",
            ),
            403: (
                "ACCESS_DENIED",
                "Access denied",
                "You are not authorized to perform this operation.",
            ),
            404: (
                "RESOURCE_NOT_FOUND",
                "Resource not found",
                "The requested resource was not found.",
            ),
        }
        error_details_for_status = error_details.get(exception.status_code)
        if error_details_for_status is None:
            return JSONResponse(
                status_code=exception.status_code,
                content={
                    "code": "HTTP_ERROR",
                    "title": "Request failed",
                    "status": exception.status_code,
                    "detail": "The request could not be completed.",
                },
                headers=exception.headers,
            )
        code, title, detail = error_details_for_status
        if exception.status_code in {401, 403}:
            log_event(
                logging.WARNING,
                "authorization_denial",
                component="api",
                operation="admin_authorization",
                request_id=getattr(request.state, "request_id", ""),
                method=request.method,
                path=request.url.path,
                status_code=exception.status_code,
                code=(
                    "AUTHENTICATION_REQUIRED"
                    if exception.status_code == 401
                    else "ACCESS_DENIED"
                ),
            )
        return _error_response(
            build_api_error(
                code,
                title,
                exception.status_code,
                detail,
            ),
            headers=exception.headers,
        )

    @app.exception_handler(NotImplementedError)
    async def handle_not_implemented(
        request: Request, exception: NotImplementedError
    ) -> JSONResponse:
        """Return a safe HTTP 501 response for reserved unimplemented paths.

        Args:
            request: Request that reached an unimplemented path.
            exception: Deliberately suppressed implementation exception.

        Returns:
            A generic HTTP 501 response without implementation details.
        """
        del exception
        log_event(
            logging.INFO,
            "stub_endpoint_reached",
            component="api",
            operation="unimplemented_endpoint",
            path=request.url.path,
        )
        return JSONResponse(
            status_code=501,
            content={
                "code": "NOT_IMPLEMENTED",
                "title": "Not implemented",
                "status": 501,
                "detail": "This endpoint is reserved for a later implementation phase.",
            },
        )

    def unavailable_response(request: Request) -> JSONResponse:
        """Log and return the shared safe persistence-unavailable response.

        Args:
            request: Request whose persistence operation failed.

        Returns:
            A structured HTTP 503 response without SQLite internals.
        """
        log_event(
            logging.ERROR,
            "persistence_unavailable",
            component="api",
            operation="persistence_error_response",
            request_id=getattr(request.state, "request_id", ""),
            method=request.method,
            path=request.url.path,
            status_code=503,
            code="PERSISTENCE_UNAVAILABLE",
        )
        return _error_response(persistence_unavailable())

    @app.exception_handler(PersistenceUnavailableError)
    async def handle_persistence_unavailable(
        request: Request, exception: PersistenceUnavailableError
    ) -> JSONResponse:
        """Handle repository-mapped persistence failures.

        Args:
            request: Request whose persistence operation failed.
            exception: Safe application-level persistence exception.

        Returns:
            The standardized HTTP 503 response.
        """
        del exception
        return unavailable_response(request)

    @app.exception_handler(sqlite3.Error)
    async def handle_persistence_error(
        request: Request, exception: sqlite3.Error
    ) -> JSONResponse:
        """Handle any SQLite exception not mapped by a repository context.

        Args:
            request: Request whose persistence operation failed.
            exception: SQLite exception, used only for safe type metadata.

        Returns:
            The standardized HTTP 503 response.
        """
        log_event(
            logging.ERROR,
            "persistence_error",
            component="api",
            operation="persistence_error_response",
            request_id=getattr(request.state, "request_id", ""),
            method=request.method,
            path=request.url.path,
            status_code=503,
            code="PERSISTENCE_UNAVAILABLE",
            error_type=type(exception).__name__,
        )
        return _error_response(persistence_unavailable())

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.main:app", host="127.0.0.1", port=8000, reload=True)

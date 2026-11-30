# Store Inventory REST API Guide

This guide describes the REST operations in [`spec/openapi.yaml`](../spec/openapi.yaml)
and the controlled additions in
[`addendum-001-expiring-soon.md`](../spec/addendum-001-expiring-soon.md) and
[`addendum-002-web-ui.md`](../spec/addendum-002-web-ui.md). The API supports Guest
catalog browsing and authenticated Admin inventory/category management. It does
not provide shopping carts, checkout, payments, supplier management, user
registration, or multi-location inventory.

The examples use `https://api.example.invalid` as the contract placeholder.
Replace it with the deployed API base URL.

## Endpoints

| Method | Path | Access | Success |
|---|---|---|---|
| `GET` | `/catalog/products` | Guest | `200` catalog page |
| `GET` | `/catalog/categories` | Guest | `200` category collection |
| `GET` | `/admin/products` | Admin | `200` inventory collection |
| `POST` | `/admin/products` | Admin | `201` product created |
| `GET` | `/admin/products/{productId}` | Admin | `200` product |
| `PUT` | `/admin/products/{productId}` | Admin | `200` product updated |
| `DELETE` | `/admin/products/{productId}` | Admin | `204` product deleted |
| `GET` | `/admin/categories` | Admin | `200` category collection |
| `POST` | `/admin/categories` | Admin | `201` category created |
| `DELETE` | `/admin/categories/{categoryId}` | Admin | `204` category deleted |
| `GET` | `/` | Guest | `200` static HTML interface |
| `GET` | `/ui` | Guest | `200` static HTML interface |

The two HTML routes are defined by REQ-F-044 and are not REST/OpenAPI operations.

## Authentication and Request Headers

Catalog endpoints and the static Web UI are public. Every `/admin/*` endpoint
requires the configured Admin Bearer token:

```http
Authorization: Bearer <ADMIN_TOKEN>
```

The server validates authorization independently of the UI. Do not place a
server token in the static page or share it with Guests.

Product creation, product update, and category creation require an
`Idempotency-Key` header. A UUID is a suitable client-generated key:

```http
Idempotency-Key: 30d2d7ad-55f4-4a2d-b905-5a9fd3e9b627
```

The header accepts 1–128 characters. Repeating the same key with the same
operation and request body replays the original response instead of performing
a duplicate write. Reusing the key with a different body returns
`409 IDEMPOTENCY_KEY_REUSE`; use a new key for a new request.

## Guest Catalog

### `GET /catalog/products`

Query parameters:

| Parameter | Default / range | Description |
|---|---|---|
| `page` | `1`, minimum `1` | One-based page number. |
| `pageSize` | `20`, `1`–`20` | Requested number of products per page. |
| `categoryId` | Optional UUID | Filter by category. |
| `stockStatus` | Optional | `Out of Stock`, `Running Low`, or `Available`. |
| `search` | Optional string | Trimmed, case-insensitive substring in product names. |
| `sort` | `nameAsc` | `nameAsc`, `nameDesc`, `priceAsc`, or `priceDesc`. Equal values are ordered by product ID. |
| `snapshotToken` | Optional opaque token | Reuse the token from the first page to preserve a result snapshot while navigating pages with unchanged filters and sort. |

Expired products are excluded before searching, filtering, sorting, and
pagination. `CatalogProduct` contains `id`, `name`, `price`, `category`, and
`stockStatus`; it does not expose `expirationDate`, `expired`, `version`, or the
Admin-only `daysUntilExpiration` field.

Example request:

```http
GET /catalog/products?categoryId=7ed6473e-6756-4e42-8640-2f705811527b&stockStatus=Available&sort=priceAsc&page=1&pageSize=20
```

Example response:

```json
{
  "items": [
    {
      "id": "08c28aa5-7bd2-4c75-9c52-6eadbbd114ac",
      "name": "Fresh Milk (1L)",
      "price": 2.5,
      "category": {
        "id": "7ed6473e-6756-4e42-8640-2f705811527b",
        "name": "Dairy"
      },
      "stockStatus": "Available"
    }
  ],
  "page": 1,
  "pageSize": 20,
  "totalItems": 1,
  "totalPages": 1,
  "snapshotToken": "eyJzbmFwc2hvdCI6ImNhdGFsb2ctMTIzIn0",
  "appliedFilters": {
    "categoryId": "7ed6473e-6756-4e42-8640-2f705811527b",
    "stockStatus": "Available",
    "sort": "priceAsc"
  },
  "emptyState": null
}
```

When a Category or Stock Status filter has no matches, the response has no
product items and includes the defined empty state:

```json
{
  "items": [],
  "page": 1,
  "pageSize": 20,
  "totalItems": 0,
  "totalPages": 0,
  "snapshotToken": "eyJzbmFwc2hvdCI6ImNhdGFsb2ctMTIzIn0",
  "appliedFilters": {
    "categoryId": "7ed6473e-6756-4e42-8640-2f705811527b",
    "stockStatus": "Available",
    "sort": "nameAsc"
  },
  "emptyState": {
    "message": "No products match the selected filters.",
    "clearFiltersAvailable": true
  }
}
```

To clear filters, issue a new request without `categoryId` and `stockStatus`.
Omit `snapshotToken` to start a new catalog retrieval.

### `GET /catalog/categories`

Returns public category choices for catalog filtering. No authorization is
required.

```json
{
  "items": [
    {
      "id": "7ed6473e-6756-4e42-8640-2f705811527b",
      "name": "Dairy"
    }
  ],
  "totalItems": 1
}
```

## Admin Inventory

All examples in this section require `Authorization: Bearer <ADMIN_TOKEN>`.

### Product representation

Admin product responses include the computed and concurrency fields below.
`stockStatus`, `expired`, `daysUntilExpiration`, `version`, and `lastModified`
are generated by the server.

```json
{
  "id": "08c28aa5-7bd2-4c75-9c52-6eadbbd114ac",
  "name": "Fresh Milk",
  "price": 2.5,
  "quantityInStock": 12,
  "category": {
    "id": "7ed6473e-6756-4e42-8640-2f705811527b",
    "name": "Dairy"
  },
  "expirationDate": "2026-12-10",
  "stockStatus": "Available",
  "expired": false,
  "daysUntilExpiration": 10,
  "version": 3,
  "lastModified": "2026-11-30T18:30:00Z"
}
```

`daysUntilExpiration` (REQ-F-043) is an integer relative to the current date in
the configured `system_timezone`: `null` without an expiration date, `0` on the
expiration date, and negative after it. The Guest `CatalogProduct` does not
include this field.

### `GET /admin/products`

Returns the complete Admin inventory, including expired products. The optional
`expiringWithinDays` query parameter accepts integers from `0` through `365`.
When present, the result contains only non-expired products with an expiration
date from today through the requested number of calendar days ahead, inclusive.
For example:

```http
GET /admin/products?expiringWithinDays=3
Authorization: Bearer <ADMIN_TOKEN>
```

Without the parameter, the full inventory is returned. The response is a
`ProductCollection` with `items` and `totalItems`.

Example response (the item uses the Admin `Product` shape shown above):

```json
{
  "items": [
    {
      "id": "08c28aa5-7bd2-4c75-9c52-6eadbbd114ac",
      "name": "Fresh Milk",
      "price": 2.5,
      "quantityInStock": 12,
      "category": {
        "id": "7ed6473e-6756-4e42-8640-2f705811527b",
        "name": "Dairy"
      },
      "expirationDate": "2026-12-10",
      "stockStatus": "Available",
      "expired": false,
      "daysUntilExpiration": 10,
      "version": 3,
      "lastModified": "2026-11-30T18:30:00Z"
    }
  ],
  "totalItems": 1
}
```

### `POST /admin/products`

Creates a product. `name` must be 1–100 allowed characters after trimming;
`price` must be positive with at most two decimal places; `quantityInStock`
must be a non-negative integer; and `categoryId` must identify an existing
category. `expirationDate` is optional and uses `YYYY-MM-DD` for a valid
calendar date, or `null`.

```http
POST /admin/products
Authorization: Bearer <ADMIN_TOKEN>
Idempotency-Key: 30d2d7ad-55f4-4a2d-b905-5a9fd3e9b627
Content-Type: application/json

{
  "name": "Fresh Milk",
  "price": 2.5,
  "quantityInStock": 12,
  "categoryId": "7ed6473e-6756-4e42-8640-2f705811527b",
  "expirationDate": "2026-12-10"
}
```

Success is `201 Created`, with a `Location` header and a `Product` response as
shown above.

### `GET /admin/products/{productId}`

Returns one product, including its current version and computed expiration
fields; the response uses the same `Product` shape shown above. A missing
product returns `404 RESOURCE_NOT_FOUND`.

### `PUT /admin/products/{productId}`

Replaces product data. Submit the `version` from the last successful read; a
successful update increments it. A stale version returns
`409 VERSION_CONFLICT` and does not overwrite the committed values. Updates
also require an `Idempotency-Key`.

```http
PUT /admin/products/08c28aa5-7bd2-4c75-9c52-6eadbbd114ac
Authorization: Bearer <ADMIN_TOKEN>
Idempotency-Key: 8f5a1d1b-b85e-4567-bd4a-459bc84c2e8a
Content-Type: application/json

{
  "name": "Fresh Milk",
  "price": 2.75,
  "quantityInStock": 15,
  "categoryId": "7ed6473e-6756-4e42-8640-2f705811527b",
  "expirationDate": "2026-12-10",
  "version": 3
}
```

Success is `200 OK`; the returned product has the incremented `version` and
updated `lastModified`.

### `DELETE /admin/products/{productId}`

Permanently deletes a product. Success is `204 No Content`. If another session
already deleted the product, the API returns `404 PRODUCT_NOT_FOUND` and
instructs the Admin to refresh the inventory.

## Admin Categories

### `GET /admin/categories`

Returns the Admin category collection as `items` and `totalItems`, using the
same shape shown for `GET /catalog/categories`.

### `POST /admin/categories`

Creates a category. The name is trimmed, must contain 1–50 characters, and must
be unique without regard to case. The request requires an `Idempotency-Key`.

```http
POST /admin/categories
Authorization: Bearer <ADMIN_TOKEN>
Idempotency-Key: 27a52f35-4366-41e2-a8c0-25ca2c8ab43d
Content-Type: application/json

{
  "name": "Bakery"
}
```

Success is `201 Created`, with a `Location` header:

```json
{
  "id": "7ed6473e-6756-4e42-8640-2f705811527b",
  "name": "Bakery"
}
```

### `DELETE /admin/categories/{categoryId}`

Deletes an unused category and returns `204 No Content`. If products still use
the category, the request returns `409 CATEGORY_IN_USE`, includes
`affectedProductCount`, and leaves the category and products unchanged.

## Web Interface (REQ-F-044)

`GET /` and `GET /ui` serve the same public static page with content type
`text/html; charset=utf-8`; neither requires authorization. The page uses the
existing Guest catalog and Admin endpoints described above. Admin operations
still require a Bearer token, and the HTML does not contain a server token.

## Errors

Errors use the `ApiError` response shape. Validation responses may include
field-specific `errors`; category deletion conflicts may include
`affectedProductCount`.

```json
{
  "code": "VALIDATION_ERROR",
  "title": "Request validation failed",
  "status": 400,
  "detail": "One or more fields are invalid.",
  "errors": [
    {
      "field": "price",
      "message": "Must be greater than zero and have at most two decimal places."
    }
  ]
}
```

| HTTP status | Representative error codes | Meaning |
|---|---|---|
| `400` | `VALIDATION_ERROR` | Invalid field, query value, date, or request header; no invalid write is committed. |
| `401` | `AUTHENTICATION_REQUIRED` | Admin credentials are absent or invalid. |
| `403` | `ACCESS_DENIED` | Caller is authenticated but not authorized. |
| `404` | `PRODUCT_NOT_FOUND`, `RESOURCE_NOT_FOUND` | Product or referenced resource is missing. |
| `409` | `VERSION_CONFLICT`, `CATEGORY_IN_USE`, `CATEGORY_NAME_EXISTS`, `IDEMPOTENCY_KEY_REUSE` | Current data conflicts with the requested operation. |
| `503` | `PERSISTENCE_UNAVAILABLE` | Persistence is unavailable; the operation was not saved. |

The service never returns SQL text, stack traces, or raw persistence exception
details in an `ApiError`.

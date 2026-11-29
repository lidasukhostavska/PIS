# REST API Design

## 1. Purpose and Contract Boundaries

This document defines the REST contract for the Store Inventory Accounting System and Store Catalog. It is derived from `srs.md` and the approved `SPEC-*`, `FEATURE-*`, `TEST-*`, and `VERIFICATION-*` tickets in `decomposition.md`. It defines an API only; it does not prescribe or implement a backend.

The contract exposes public catalog reads to Guests and inventory/category management to authenticated Admins. There are no endpoints for shopping carts, checkout, payment processing, supplier management, user registration, or multiple inventory locations, as prohibited by REQ-F-027.

### 1.1 Requirements exposed by the API

| Requirement area | Requirement IDs | API surface |
|---|---|---|
| Product lifecycle and validation | REQ-F-001–REQ-F-005, REQ-F-029–REQ-F-031 | Admin product create/read/update/delete; request validation and error responses. |
| Calculated stock status | REQ-F-006–REQ-F-010 | Product response `stockStatus`; calculated on successful writes and not supplied by clients. |
| Expiration state | REQ-F-011–REQ-F-017 | Admin product response `expirationDate` and computed `expired`; catalog excludes expired products. |
| Public catalog, search, filters, empty results | REQ-F-018–REQ-F-019, REQ-F-020, REQ-F-021–REQ-F-024, REQ-F-028 | Guest catalog query with case-insensitive substring search by product name (REQ-F-020), category and stock-status filters, pagination, sorting, and empty-result metadata. Expired products are excluded before search and filtering. |
| Access and explicit exclusions | REQ-F-025–REQ-F-027, REQ-F-041 | Public read endpoints and Admin-protected management endpoints; no operation for excluded features. |
| Category lifecycle | REQ-F-032–REQ-F-034 | Admin category list/create/delete; category input validation and in-use deletion conflict. |
| Missing records, persistence, atomicity, concurrency | REQ-F-035–REQ-F-037, REQ-F-040 | Product update/delete statuses, optimistic locking via `version`, atomic update behavior and safe errors. |
| Pagination and sorting | REQ-F-038–REQ-F-039 | Catalog page query parameters and deterministic ordering. |
| Catalog response-time and stability targets | REQ-NF-001, REQ-NF-008 | Catalog operations; responses shall meet the SRS 2-second target under normal operating conditions. |
| Persistence, validation, failure, and data integrity | REQ-NF-002–REQ-NF-007 | Atomic writes, validation at API boundary, durable success responses, failure responses, and conflict handling. |
| Authorization and modification metadata | REQ-NF-009–REQ-NF-010, REQ-F-042 | Server-side Admin authorization and transactionally consistent `lastModified`. |

REQ-F-027 is realized by the absence of operations for its excluded capabilities; it is not an invitation to add those features.

## 2. Domain Resource Model

- **Product** — Admin-managed inventory item: identifier, name, price, quantity, category, optional expiration date, calculated stock status, calculated expired flag, optimistic-lock version, and last-modified timestamp.
- **Category** — Admin-managed classification with an identifier and validated name. Products reference a category.
- **Public catalog product** — Limited product representation for Guest catalog results. Expired products are never included. The public DTO does not expose Admin-only expiration or concurrency metadata.
- **Catalog page** — Public catalog products plus page metadata, applied filters/sort, and optional empty-state metadata.
- **Error** — Stable client-facing error code and safe message, with optional field errors or affected-product count.

Identifiers are represented as UUID strings in this API contract. The SRS does not prescribe an identifier format; this is an API representation choice. `version` starts at 1 for a created product and increments after each successful update.

## 3. Authentication and Common Semantics

- Guest catalog endpoints require no credentials.
- All `/admin` operations require an authenticated Admin bearer token. A bearer-token scheme is used to express this boundary; token issuance and authentication-provider details are outside this API because the SRS defines no login or registration operation.
- Authorization is checked before protected resource lookup. Unauthorized callers receive a generic error and are not told whether a protected product/category exists (REQ-NF-009).
- JSON request and response bodies use `application/json`.
- Product update is full replacement via `PUT`; all product fields are required in the update request. `expirationDate` is required but may be `null`.
- Product writes and the calculated `stockStatus`/`lastModified` are atomic. A success response is returned only after persistence commits.
- Invalid request data returns `400`; missing resources return `404`; stale versions and category-in-use/duplicate conflicts return `409`; unavailable persistence returns `503`. Internal exception details, database details, and stack traces are never returned.
- `stockStatus`, `expired`, `lastModified`, and product response `version` are server-calculated or server-managed; clients cannot set these response fields.

### 3.1 Date and collation decisions to confirm

The SRS defines expiration at midnight on the calendar day after the expiration date but does not state which timezone defines the system calendar date. The implementation must use one human-approved system timezone consistently for expiration evaluation. The API encodes dates as `YYYY-MM-DD` and timestamps as ISO 8601 date-times with timezone information.

The SRS requires alphabetical product-name sorting but does not specify locale/collation. Product-name sorting uses the deployment's configured locale; product ID is the deterministic tie-breaker. Confirm the deployment locale as part of the specification gate.

## 4. API Operations

| operationId | Method | URI | Access role | Parameters | Request body | Response body | HTTP status codes | Linked requirements |
|---|---|---|---|---|---|---|---|---|
| `listCatalogProducts` | GET | `/catalog/products` | Guest | Query: `page` (1-based, default 1), `pageSize` (default 20, max 20), `search` (optional; trimmed, case-insensitive substring against product name), `categoryId`, `stockStatus`, `sort` (default `nameAsc`), `snapshotToken` (carry forward for page navigation). | None | `CatalogPage` | 200, 400, 503 | REQ-F-018–REQ-F-019, REQ-F-020, REQ-F-021–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008 |
| `listCatalogCategories` | GET | `/catalog/categories` | Guest | None | None | `CategoryCollection` | 200, 503 | REQ-F-018, REQ-F-022, REQ-F-028 |
| `listInventoryProducts` | GET | `/admin/products` | Admin | Bearer authentication | None | `ProductCollection` (complete inventory, including expired) | 200, 401, 403, 503 | REQ-F-025–REQ-F-026, REQ-F-041, REQ-NF-003, REQ-NF-009 |
| `createProduct` | POST | `/admin/products` | Admin | Bearer authentication; required `Idempotency-Key` header | `ProductCreateRequest` | `Product` | 201, 400, 401, 403, 404, 409, 503 | REQ-F-001, REQ-F-005, REQ-F-009, REQ-F-011–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-041–REQ-F-042, REQ-NF-002, REQ-NF-004–REQ-NF-006, REQ-NF-010 |
| `getInventoryProduct` | GET | `/admin/products/{productId}` | Admin | Bearer authentication; path `productId` UUID | None | `Product` | 200, 401, 403, 404, 503 | REQ-F-002, REQ-F-025, REQ-F-040–REQ-F-042, REQ-NF-003, REQ-NF-009–REQ-NF-010 |
| `updateProduct` | PUT | `/admin/products/{productId}` | Admin | Bearer authentication; path `productId` UUID; required `Idempotency-Key` header | `ProductUpdateRequest`, including expected `version` | `Product` | 200, 400, 401, 403, 404, 409, 503 | REQ-F-002, REQ-F-005, REQ-F-009–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-035–REQ-F-037, REQ-F-040–REQ-F-042, REQ-NF-002–REQ-NF-007, REQ-NF-010 |
| `deleteProduct` | DELETE | `/admin/products/{productId}` | Admin | Bearer authentication; path `productId` UUID | None | None | 204, 401, 403, 404, 503 | REQ-F-003–REQ-F-004, REQ-F-035, REQ-F-041, REQ-NF-006–REQ-NF-007, REQ-NF-009 |
| `listAdminCategories` | GET | `/admin/categories` | Admin | Bearer authentication | None | `CategoryCollection` | 200, 401, 403, 503 | REQ-F-025, REQ-F-032–REQ-F-034, REQ-F-041, REQ-NF-009 |
| `createCategory` | POST | `/admin/categories` | Admin | Bearer authentication; required `Idempotency-Key` header | `CategoryCreateRequest` | `Category` | 201, 400, 401, 403, 409, 503 | REQ-F-032–REQ-F-033, REQ-F-041, REQ-NF-005–REQ-NF-006, REQ-NF-009 |
| `deleteCategory` | DELETE | `/admin/categories/{categoryId}` | Admin | Bearer authentication; path `categoryId` UUID | None | None | 204, 401, 403, 404, 409, 503 | REQ-F-034, REQ-F-041, REQ-NF-006–REQ-NF-007, REQ-NF-009 |

### 4.1 Operation behavior

- **Catalog**: expired products are excluded before search, filters, sorting, and pagination. The optional `search` value is trimmed and matched as a case-insensitive substring against `CatalogProduct.name`. Search and filter parameters are retained by the client when it navigates pages. With `categoryId` or `stockStatus` applied and no matches, return an empty `items` array and `emptyState.message` exactly `No products match the selected filters.` `clearFiltersAvailable` is `true`; the client clears filters by repeating the request without the filter parameters.
- **Catalog paging stability**: the first page response supplies an opaque `snapshotToken`. The client sends that token with subsequent page requests for the same filter/sort selection; this keeps page navigation within one stable catalog retrieval as required by REQ-NF-008. A changed filter or sort starts a new retrieval without the old token.
- **Catalog categories**: returns categories for the public filter control. This read does not expose product counts or inventory data.
- **Create product**: trims Product Name before validating and storing. Category must exist. Response is returned only after the product is persisted; computed fields are included.
- **Create retries**: product and category create requests require an `Idempotency-Key`. Replaying the same key and request returns the original result rather than creating a duplicate; reusing the key with a different request returns 409 `IDEMPOTENCY_KEY_REUSE`.
- **Update product**: requires the version read from the current product. A missing/deleted product returns 404 with the REQ-F-035 message. A stale version returns 409 and does not change any field. A successful update increments version and updates `lastModified`.
- **Delete product**: permanent deletion. A product deleted by another session returns the same 404 missing-record error.
- **Create category**: trims name; rejects empty or over-50-character trimmed names with 400; rejects case-insensitive duplicates with 409.
- **Delete category**: if assigned to active products, returns 409 with `affectedProductCount`, does not delete the category, and does not modify products.
- **Unavailable persistence**: inventory write operations return 503 with a safe `PERSISTENCE_UNAVAILABLE` error and do not claim success or expose internal failure details.

## 5. Data Schemas

Constraints that depend on trimming are evaluated after trimming by the service. In OpenAPI, such limits are described in field metadata because a raw JSON Schema `maxLength` would incorrectly reject values whose surrounding whitespace is removed before validation.

### 5.1 Product (Admin representation)

| Field | Type | Constraints / behavior |
|---|---|---|
| `id` | string | UUID identifier; server-generated. |
| `name` | string | Trimmed length 1–100 inclusive; only Unicode letters, numbers, spaces, hyphen, apostrophe, period, ampersand, and parentheses. |
| `price` | number | Configured currency amount; finite, strictly greater than 0, at most two fractional digits. |
| `quantityInStock` | integer | Minimum 0. |
| `category` | `Category` | Required category reference. |
| `expirationDate` | string or null | Optional calendar date, exact `YYYY-MM-DD`; valid calendar date when present. |
| `stockStatus` | enum | Read-only: `Out of Stock` for 0; `Running Low` for 1–10; `Available` for 11 or greater. |
| `expired` | boolean | Read-only computed flag; false without an expiration date; becomes true at 00:00 on the calendar day after expiration. Independent of stock status. |
| `version` | integer | Read-only optimistic-lock version. |
| `lastModified` | string | Read-only ISO 8601 date-time with timezone; generated and committed with successful writes. |

### 5.2 Public catalog product

`CatalogProduct` contains `id`, `name`, `price`, `category`, and `stockStatus`. It does not expose the Admin inventory list, expiration metadata, `expired`, or `version`. The catalog query MUST exclude expired products before returning any result.

### 5.3 Category

`Category` contains `id` (server-generated UUID string) and `name`. Category names are trimmed, non-empty, unique case-insensitively, and at most 50 characters after trimming.

### 5.4 Request DTOs

- `ProductCreateRequest`: required `name`, `price`, `quantityInStock`, `categoryId`; optional nullable `expirationDate`. Clients MUST NOT send calculated or server-managed properties.
- `ProductUpdateRequest`: all product input fields plus required `version` from the last read. `expirationDate` is required but nullable so the client can clear it.
- `CategoryCreateRequest`: required `name`, validated after trimming.

### 5.5 Collection DTOs

- `ProductCollection`: `items` of full Admin `Product` and `totalItems`.
- `CategoryCollection`: `items` of `Category` and `totalItems`.
- `CatalogPage`: `items`, `page`, `pageSize`, `totalItems`, `totalPages`, `snapshotToken`, `appliedFilters` (including optional `search`), and nullable `emptyState`. `pageSize` is at most 20. `emptyState` is set for a zero-result filtered request as described above.

## 6. Unified Error Model

All non-2xx responses use `application/json` and the `ApiError` schema. The model exposes stable codes and safe client-facing messages only. It MUST NOT expose stack traces, database/network internals, protected-resource existence to unauthorized callers, or implementation-specific exception text.

| HTTP status | `code` | Usage |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Invalid field or query value. Includes `errors[]` with field and message. |
| 401 | `AUTHENTICATION_REQUIRED` | Missing or invalid bearer credentials. |
| 403 | `ACCESS_DENIED` | Authenticated identity lacks Admin role; response does not reveal protected resource existence. |
| 404 | `PRODUCT_NOT_FOUND` | Admin attempted to update/delete a product permanently deleted or otherwise missing. `detail`: `Product no longer exists. Refresh the inventory and try again.` |
| 404 | `RESOURCE_NOT_FOUND` | Other requested resource not found. |
| 409 | `VERSION_CONFLICT` | Product version is stale. `detail`: `Product was changed by another Admin. Refresh the product and review the current values.` |
| 409 | `CATEGORY_IN_USE` | Category deletion blocked. Includes integer `affectedProductCount`; instructs Admin to reassign products. |
| 409 | `CATEGORY_NAME_EXISTS` | Category name already exists, compared case-insensitively. |
| 409 | `IDEMPOTENCY_KEY_REUSE` | Create idempotency key was reused with a different request body. |
| 503 | `PERSISTENCE_UNAVAILABLE` | Write could not be committed because persistence/network service is unavailable. States update was not saved; no internal details. |

`ApiError` fields: `code` (stable machine-readable string), `title` (short safe summary), `status` (HTTP status), `detail` (safe message), optional `errors` (field validation details), and optional `affectedProductCount` (category-in-use conflict only).

## 7. Requirement Traceability and SDD Alignment

- Product and validation contract: `SPEC-001`, `FEATURE-001`, `TEST-001`, `VERIFICATION-001`.
- Stock calculations: `SPEC-002`, `FEATURE-002`, `TEST-002`, `VERIFICATION-001`.
- Category operations: `SPEC-003`, `FEATURE-003`, `TEST-003`.
- Guest catalog: `SPEC-004`, `FEATURE-004`, `TEST-004`, `VERIFICATION-002`.
- Authentication boundary: `SPEC-005`, `FEATURE-005`, `TEST-005`, `VERIFICATION-003`.
- Persistence and optimistic locking: `SPEC-006`, `FEATURE-006`, `TEST-006`, `VERIFICATION-003`.
- API contract review should pass the SRS baseline gate `GATE-001` before implementation. No server implementation is included in this design deliverable.

## Section 8: Positive Verification Scenarios

1. **Guest catalog listing** — `listCatalogProducts` returns a page of at most 20 eligible products in the default or requested sort order; expired products do not appear (REQ-F-018–REQ-F-019, REQ-F-038–REQ-F-039).
2. **Catalog search and filters** — `listCatalogProducts` accepts a trimmed, case-insensitive name substring plus Category and Stock Status filters; expired products remain excluded (REQ-F-020–REQ-F-024).
3. **Filtered empty state** — A Category or Stock Status filter with zero matches returns no items and `emptyState.message` equal to `No products match the selected filters.`, with `clearFiltersAvailable: true` (REQ-F-028).
4. **Category creation** — `createCategory` accepts a valid unique trimmed name and returns the persisted Category; `listAdminCategories` shows it (REQ-F-032–REQ-F-033).
5. **Product creation and computed fields** — `createProduct` with quantity 12 and no expiration date returns `stockStatus: Available`, `expired: false`, a new `version`, and ISO 8601 `lastModified` (REQ-F-001, REQ-F-006–REQ-F-009, REQ-F-011–REQ-F-012, REQ-F-042, REQ-NF-010).
6. **Optimistic-lock product update** — `getInventoryProduct` returns the current version; `updateProduct` with that version persists the change, increments the version, and returns the recomputed Stock Status and updated `lastModified` (REQ-F-002, REQ-F-009, REQ-F-040, REQ-F-042).
7. **Permanent deletion** — `deleteProduct` returns 204; subsequent Admin inventory and Guest catalog reads do not include the deleted product (REQ-F-003–REQ-F-004).
8. **Stock-status threshold boundaries** — Admin product writes with `quantityInStock` values 0, 1, 10, and 11 return `stockStatus` values `Out of Stock`, `Running Low`, `Running Low`, and `Available`, respectively (REQ-F-006–REQ-F-008).
9. **Expiration midnight boundary** — With the configured system timezone, an Admin product read reports `expired: false` throughout its `expirationDate`, then `expired: true` at 00:00 the following day. The transition does not change `stockStatus`; from that instant the product is absent from Guest catalog results, including search and filtered results (REQ-F-013–REQ-F-015, REQ-F-019–REQ-F-021).
10. **Multi-page catalog navigation** — With 21 eligible products and `pageSize=20`, `listCatalogProducts` returns 20 items on page 1 and 1 on page 2. Page navigation retains the active filters and sort and uses the same `snapshotToken`; equal primary sort values retain a deterministic `productId` tie-break order across pages (REQ-F-038–REQ-F-039, REQ-NF-008).
11. **Idempotency replay** — Repeating `createProduct` or `createCategory` with the same `Idempotency-Key` and identical request body returns the original result and creates no duplicate resource (REQ-NF-006).
12. **Accepted price and cleared expiration date** — `createProduct` or `updateProduct` with price `0.01` is accepted when the remaining fields are valid. An `updateProduct` request with `expirationDate: null` succeeds and returns `expired: false` (REQ-F-012, REQ-F-030–REQ-F-031).

## Section 9: Negative Verification Scenarios

1. **Unauthorized Admin operations** — Missing/invalid credentials receive 401; authenticated non-Admin credentials receive 403 on protected operations, with no protected data disclosure or mutation (REQ-F-041, REQ-NF-009).
2. **Invalid catalog query** — Invalid page/page-size values or an unsupported sort value return 400 (REQ-F-038–REQ-F-039).
3. **Invalid product fields and boundary values** — Product create/update requests with price `0.00` or `2.555`, or expiration date `2026-02-30`, return 400 and are not persisted; the impossible calendar date is rejected rather than normalized (REQ-F-030–REQ-F-031, REQ-NF-005). Invalid name or negative quantity also returns 400 (REQ-F-005, REQ-F-029, REQ-NF-004).
4. **Missing Idempotency-Key** — A create/update request whose OpenAPI operation requires `Idempotency-Key` but omits it returns 400 and does not apply the write (REQ-NF-006).
5. **Stale product version** — `updateProduct` with an outdated version returns 409 `VERSION_CONFLICT` and does not overwrite the current product (REQ-F-040, REQ-NF-007).
6. **Missing or deleted product** — Updating or deleting a product already removed by another session returns 404 `PRODUCT_NOT_FOUND` with the defined actionable message (REQ-F-035).
7. **Duplicate category name** — `createCategory` with a case-insensitive duplicate returns 409 `CATEGORY_NAME_EXISTS` and creates no duplicate (REQ-F-033).
8. **Category in use** — `deleteCategory` for a category assigned to active products returns 409 `CATEGORY_IN_USE` with `affectedProductCount`; category and products remain unchanged (REQ-F-034).
9. **Persistence unavailable** — An inventory write that cannot commit returns 503 `PERSISTENCE_UNAVAILABLE`, reports that it was not saved, and leaves persisted state unchanged (REQ-F-036, REQ-NF-006).
10. **Idempotency key reused with a different body** — Reusing a create request's `Idempotency-Key` with a different body returns 409 `IDEMPOTENCY_KEY_REUSE`; the original resource remains unchanged and no second resource is created (REQ-NF-006).
11. **Non-existent category reference** — An otherwise valid `createProduct` or `updateProduct` request with a `categoryId` that does not identify an existing category returns 404 `RESOURCE_NOT_FOUND`; the create is not persisted and the existing product remains unchanged (REQ-F-032).

## Section 10: API-GATE Decision Record

**Decision:** `GO`
**Scope:** REST contract documentation and mock verification only; this is not approval of a server implementation.

| # | Gate criterion | Evidence / result | Status |
|---:|---|---|---|
| 1 | OpenAPI 3.0.3 document parses and passes structural validation. | `openapi-spec-validator spec/openapi.yaml` passed. | PASS |
| 2 | Redocly CLI lint reports zero errors and zero warnings. | `redocly lint spec/openapi.yaml` passed with no errors or warnings. | PASS |
| 3 | Prism mock server is verified at `http://127.0.0.1:4010`. | Confirmed Prism CLI process; `GET /catalog/products` and `GET /catalog/categories` each returned HTTP 200. | PASS |
| 4 | Every OpenAPI operation has an `operationId` and explicit requirement references. | Ten operations are defined; IDs and REQ references appear in the Section 4 operation table. | PASS |
| 5 | Requirement traceability includes every SRS functional and non-functional requirement. | The SRS Initial Traceability Matrix maps REQ-F-001–REQ-F-042 and REQ-NF-001–REQ-NF-010 to API operations, marking REQ-F-027 as an exclusion constraint. | PASS |
| 6 | Product and Category schemas represent SRS field constraints. | Name, price, quantity, category, expiration-date, and category-name rules are specified in the schemas and design. | PASS |
| 7 | Computed and concurrency metadata are represented consistently. | `stockStatus`, `expired`, `version`, and ISO 8601 `lastModified` are defined in the Product response contract. | PASS |
| 8 | Required error outcomes are represented without internal-detail leakage. | Validation, authorization, missing-resource, version conflict, category-in-use, and persistence errors use `ApiError`; `affectedProductCount` is defined for category conflicts. | PASS |
| 9 | Guest and Admin access boundaries are explicit. | Guest catalog operations are public; every `/admin` operation requires Admin bearer authorization. | PASS |
| 10 | REQ-F-027 exclusions are respected. | No operation is defined for carts, checkout, payments, suppliers, registration, or multiple inventory locations. | PASS |

**Final status: `GO`** — the documented API contract meets the listed gate criteria for the contract/mock stage. Server implementation and later SDD gates remain subject to their own review and verification.

# Addendum 002: Lightweight Single-Page Web UI

**Status:** Controlled requirement addition
**Scope:** A static browser interface for the existing Guest catalog and Admin inventory REST APIs. This addendum does not introduce customer accounts or functionality excluded by REQ-F-027, including shopping carts, checkout, or payments.

## REQ-F-044: Lightweight Single-Page Web UI for Guest Catalog and Admin Inventory

1. `GET /` and `GET /ui` shall serve the same static HTML interface from `static/index.html` with the response content type `text/html; charset=utf-8`. Serving the interface shall not require Admin authorization.

2. The browser interface shall interact exclusively with the existing REST API paths under `/catalog/*` and `/admin/*`; it shall not implement inventory or catalog persistence or business rules in the browser.

3. The Guest catalog view shall:
   - list products using `GET /catalog/products`;
   - allow filtering by `categoryId`, `stockStatus`, and `search`;
   - allow selecting `sort`, `page`, and `pageSize`;
   - render the API empty-state message when no products match.

4. The Admin inventory view shall allow an Admin to enter a Bearer token and use it for authenticated requests to the existing Admin API. It shall support creating categories with `POST /admin/categories`, creating products with `POST /admin/products`, updating products with `PUT /admin/products/{id}`, and deleting products with `DELETE /admin/products/{id}`.

5. For create and update requests where the existing REST contract requires `Idempotency-Key`, the interface shall generate and send a key automatically. Product deletion shall follow the existing `DELETE /admin/products/{id}` contract.

6. The Admin view shall display the server-provided `daysUntilExpiration` and `expired` values and allow filtering the inventory using `expiringWithinDays`.

7. The static HTML interface shall not contain or expose server secrets or an Admin Bearer token. Admin authorization shall continue to be enforced by the existing Admin API; serving the UI shall not grant access to Admin operations.

## Acceptance Criteria

- Both `GET /` and `GET /ui` return status `200`, `text/html; charset=utf-8`, and the same static interface without requiring an `Authorization` header.
- The HTML contains Guest catalog and Admin inventory controls bound to the existing API operations and parameters specified above.
- When the catalog API returns its empty state, the Guest view renders its message.
- Admin actions use the entered Bearer token for API calls; the HTML source does not include the configured server token or a hard-coded Admin credential.
- The interface displays `daysUntilExpiration` and `expired` from Admin product responses and sends `expiringWithinDays` when that filter is selected.
- The interface generates an `Idempotency-Key` for category/product creation and product update requests that require it in the REST contract.
- No routes or behavior prohibited by REQ-F-027 are introduced.

## BDD Scenarios

### Public routes serve the interface without Admin authorization

```gherkin
Scenario Outline: Guest loads the static interface
  When a Guest requests <path> without an Authorization header
  Then the response status shall be 200
  And the response content type shall be "text/html; charset=utf-8"
  And the response body shall contain the Guest catalog and Admin inventory interface

Examples:
  | path |
  | /    |
  | /ui  |
```

### Guest browses and filters the catalog

```gherkin
Scenario: Guest filters the catalog and sees the API empty state
  Given the Guest catalog view is open
  When the Guest selects categoryId, stockStatus, search, sort, page, or pageSize
  Then the interface shall request GET /catalog/products with the selected values
  And when the API returns an emptyState, the interface shall render its message
```

### Admin manages inventory through the existing API

```gherkin
Scenario: Admin creates and updates inventory from the interface
  Given the Admin enters a valid Bearer token
  When the Admin creates a category or product, or updates a product
  Then the interface shall call the corresponding existing /admin API operation
  And shall generate an Idempotency-Key where required by that operation
  And shall display daysUntilExpiration and expired from Admin product responses
  When the Admin selects an expiration window
  Then the interface shall send expiringWithinDays to GET /admin/products
```

### Static source does not disclose credentials

```gherkin
Scenario: Guest retrieves the static interface
  When a Guest retrieves the interface source
  Then the source shall not contain a server secret or Admin Bearer token
  And Admin API authorization shall remain enforced by the API
```

## Traceability

- **Requirement:** REQ-F-044
- **Controlled addendum:** Addendum 002
- **Acceptance test:** TEST-009 in `tests/test_09_addendum_web_ui.py`
- **API contract:** Existing operations documented in `spec/openapi.yaml`; no REST operation is added by this addendum.
- **Implementation:** Deferred during the Red phase; do not create `static/` or modify `src/`.

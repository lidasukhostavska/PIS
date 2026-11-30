# End-User Guide

This guide covers the controls in the static Web UI at `http://127.0.0.1:8000/`.
The interface communicates with the Store Inventory API; changes are validated
and saved by the server. For deployment and API examples, see the
[README](../README.md) and [REST API Guide](rest-api-guide.md).

## Open the interface

Start the application, then open the Web UI. The **Guest Catalog** tab is
available without signing in. The **Admin Inventory** tab is also visible to
Guests, but its protected actions require the configured Admin Bearer token.

The UI does not provide shopping carts, checkout, payments, customer accounts,
supplier management, or multi-location inventory.

## Guest Catalog

The catalog loads when the page opens. Product cards show the product name,
category, price, quantity range, and calculated stock-status badge. Expired
products are excluded by the API.

### Search and filter

1. Choose a category, or leave **Category** set to **All categories**.
2. Choose a stock status, or leave **Stock status** set to **All stock
   statuses**.
3. Enter all or part of a product name in **Search products**. Search is
   case-insensitive.
4. Choose a sort order:
   - `nameAsc` — Name, A to Z
   - `nameDesc` — Name, Z to A
   - `priceAsc` — Price, low to high
   - `priceDesc` — Price, high to low
5. Select **Apply filters** to load the results.

The available stock statuses are:

| Status | Quantity in stock |
|---|---:|
| `Out of Stock` | `0` |
| `Running Low` | `1`–`10` |
| `Available` | `11` or more |

Stock status is calculated by the server and is independent of expiration.

### Pages and empty results

Select **Items per page** to show 10 or 20 products. Use **Previous** and
**Next** to navigate; the page label shows the current page and total pages.
When changing filters or page size, the UI starts a fresh catalog retrieval.
While paging through the same result set, it reuses the API's snapshot token.

If a selected category or stock-status filter has no matches, the catalog shows:

> No products match the selected filters.

To clear that state, set the category and stock status back to their “All”
choices, clear the search field if needed, and select **Apply filters**. If the
catalog is empty without those filters, check the product count and search
term; the API empty-state banner is specifically associated with Category or
Stock Status filtering.

## Admin Inventory

### Sign in and load inventory

1. Select **Admin Inventory**.
2. Enter the Admin Bearer token in the password field.
3. Select **Load inventory**.

For local development, the default token is `dev-admin-token` unless the
server's `ADMIN_BEARER_TOKEN` environment variable overrides it. The field is
not prefilled, and the page does not store the token. If the server token is
changed, enter the matching value here.

Loading inventory also loads Admin category choices for the product form.
Select **Refresh inventory** to reload products and categories.

### Create a category

Use **Create a category** and enter a trimmed name of 1–50 characters. Category
names must be unique without regard to case. The UI displays server validation
or conflict messages in the Admin notice area.

The current Web UI does not include a category-delete control. To delete a
category, use Swagger UI at `/docs` or call
`DELETE /admin/categories/{categoryId}` with the Admin Bearer token. A category
assigned to products cannot be deleted: the API returns `409 CATEGORY_IN_USE`
and reports `affectedProductCount`. Reassign or remove those products before
retrying.

### Create a product

Use **Create a product** and provide:

- **Product name:** 1–100 allowed characters after trimming.
- **Price:** Greater than zero, with no more than two decimal places.
- **Quantity:** Whole number zero or greater.
- **Category:** Select an existing Admin category.
- **Expiration date:** Optional valid calendar date.

Select **Create product**. The UI automatically adds an `Idempotency-Key` to
the request; repeated submissions of the same request are protected from
creating duplicates.

### Edit a product and resolve version conflicts

Select **Edit** in the product row. The form is populated with the product's
current values, including its `version`; that version is sent with the update.
Change the fields and select **Save changes**. Use **Cancel edit** to leave
edit mode without saving.

The server uses optimistic locking. If another Admin saved a newer version
first, the update returns `409 VERSION_CONFLICT` instead of overwriting that
change. Reload the inventory, select **Edit** again to load the latest version,
review the current values, and retry. The UI generates the required
`Idempotency-Key` automatically for the update.

### Delete a product

Select **Delete** in the product row and confirm the permanent deletion. A
successful deletion removes the product from inventory and the Guest catalog.
If another session already deleted it, reload the inventory before continuing.

### Stock and expiration indicators

After a successful create or update, the server recalculates `stockStatus` from
the quantity:

- `0` → `Out of Stock`
- `1`–`10` → `Running Low`
- `11` or more → `Available`

In the Admin table, **Days left** shows `daysUntilExpiration`: a positive
calendar-day count before expiration, `0` on the expiration date, a negative
value after that date, or `-` when no expiration date is set. The **Expired**
column shows the server's `expired` flag. Products remain visible to Admins
after expiration, but the Guest catalog excludes them.

To limit the table, enter an integer from `0` to `365` in **Expiring within
days**, then select **Load inventory** or **Refresh inventory**. The filter
includes non-expired products expiring today through that many days ahead,
inclusive. Leave the field blank to show the full inventory.

## Troubleshooting

### HTTP 401 Unauthorized — `AUTHENTICATION_REQUIRED`

The token is missing or does not match the server configuration. Re-enter the
token without the `Bearer ` prefix; the UI adds that prefix itself. For the
local default, use `dev-admin-token` unless `ADMIN_BEARER_TOKEN` was overridden.
If you changed the environment variable, restart the server and use the new
value. Catalog browsing does not require a token.

### HTTP 400 — `VALIDATION_ERROR`

Review the server message and field name in the notice. Common causes include:

- Empty, too-long, or unsupported product/category names.
- A price that is zero, negative, or has more than two decimal places.
- A negative or fractional quantity.
- A malformed or impossible expiration date.
- A missing/invalid category selection.
- `expiringWithinDays` outside the inclusive `0`–`365` range.

Correct the field and submit again. A rejected request does not save invalid
inventory data.

### HTTP 409 — `VERSION_CONFLICT`

Another Admin changed the product after the current form was loaded. Refresh
inventory, edit the product again to obtain its current `version`, review the
latest values, and retry the update.

### HTTP 409 — `CATEGORY_IN_USE`

The category is still assigned to one or more products. The API reports the
number of affected products. Reassign or delete those products before deleting
the category.

### Other common responses

- `409 CATEGORY_NAME_EXISTS`: choose a category name that is unique regardless
  of letter case.
- `409 IDEMPOTENCY_KEY_REUSE`: start a new operation with a new request key.
  The Web UI creates keys automatically.
- `404 PRODUCT_NOT_FOUND`: another session may have deleted the product; reload
  inventory.
- `503 PERSISTENCE_UNAVAILABLE`: the update was not saved. Wait for the
  database/service to recover, then reload inventory before retrying.


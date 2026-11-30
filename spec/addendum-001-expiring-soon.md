# Addendum 001: Admin Expiring-Soon Filter and Remaining Days Indicator

**Status:** Controlled requirement addition  
**Scope:** Admin product representations and inventory listing only. This addendum does not introduce shopping, checkout, payment, supplier, registration, or multi-location functionality excluded by REQ-F-027.

## REQ-F-043: Admin Expiring-Soon Filter and Remaining Days Indicator

1. Every Admin `Product` representation shall include the read-only computed field `daysUntilExpiration`, with type `integer | null`. The value shall be calculated from the current calendar date in the configured `system_timezone`:
   - `null` when `expirationDate` is `null`;
   - `0` on the `expirationDate`;
   - a positive number of calendar days before the `expirationDate`;
   - a negative number of calendar days after the `expirationDate`.

2. `GET /admin/products` shall accept an optional integer query parameter `expiringWithinDays`. Values from `0` through `365`, inclusive, are valid. When supplied, the endpoint shall return only products for which `expired` is `false`, `expirationDate` is present, and the number of calendar days from today in `system_timezone` to `expirationDate` is between `0` and `expiringWithinDays`, inclusive. When omitted, the endpoint shall retain its existing complete-inventory behavior.

3. If `expiringWithinDays` is less than `0`, greater than `365`, or is not an integer, the system shall return `400 VALIDATION_ERROR` and shall not alter inventory.

4. The Guest `CatalogProduct` representation shall remain unchanged. Guests shall not receive `daysUntilExpiration`.

## Acceptance Criteria

- Admin product responses expose `daysUntilExpiration` as a read-only value computed using `system_timezone`.
- The value is `null` without an expiration date, `3` when three calendar days remain, `0` on the expiration date, and `-1` at midnight on the following local date.
- With `expiringWithinDays=3`, the Admin inventory list includes non-expired products expiring today through three days from today, and excludes products expiring four or more days later, already expired products, and products without an expiration date.
- Invalid values below `0`, above `365`, or non-integer values return `400 VALIDATION_ERROR`.
- Guest catalog responses do not expose `daysUntilExpiration`.
- No functionality excluded by REQ-F-027 is added.

## BDD Scenarios

### Remaining days follow the configured local calendar date

```gherkin
Scenario: Admin reads the remaining days until expiration
  Given the configured system timezone is "Europe/Kyiv"
  And today in that timezone is 2026-06-12
  And an Admin product has expirationDate "2026-06-15"
  When the Admin reads the product
  Then daysUntilExpiration shall be 3
  When today in that timezone becomes 2026-06-15
  Then daysUntilExpiration shall be 0
  When the local time becomes 2026-06-16 00:00
  Then daysUntilExpiration shall be -1
  And a product without expirationDate shall have daysUntilExpiration null
```

### Admin filters inventory by an inclusive expiration window

```gherkin
Scenario: Admin lists products expiring within three days
  Given today in the configured system timezone is 2026-06-12
  And products expire today, in 3 days, in 4 days, yesterday, or have no expiration date
  When the Admin requests GET /admin/products?expiringWithinDays=3
  Then only non-expired products expiring today through 3 days from today shall be returned
```

### Invalid expiration windows are rejected

```gherkin
Scenario Outline: Admin supplies an out-of-range expiration window
  When the Admin requests GET /admin/products?expiringWithinDays=<value>
  Then the system shall return 400 VALIDATION_ERROR
  And inventory shall remain unchanged

Examples:
  | value |
  | -1    |
  | 366   |
```

### Guest product representation does not expose remaining days

```gherkin
Scenario: Guest views a public catalog product
  Given a product with an expiration date is eligible for the Public Catalog
  When a Guest requests GET /catalog/products
  Then the returned CatalogProduct shall not contain daysUntilExpiration
```

## Traceability

- **Requirement:** REQ-F-043
- **API operation:** `listInventoryProducts` and Admin Product reads
- **Acceptance test:** TEST-008 in `tests/test_08_addendum_expiring_soon.py`
- **Implementation:** Deferred; production code is intentionally unchanged during this Red phase.

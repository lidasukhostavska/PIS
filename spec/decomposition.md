
## SDD Management-Unit Breakdown

| Ticket ID / Key | Title | Type | Covered Requirements (Source IDs) | Brief Description |
|---|---|---|---|---|
| `SPEC-001` | Define domain model and product lifecycle | `type:specification` | REQ-F-001–REQ-F-005, REQ-F-011–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-042, REQ-NF-002–REQ-NF-005, REQ-NF-010 | Specify Product, Category, quantity, Stock Status, Expiration Date, Expired Flag, validation constraints, and modification metadata. Define the valid create, update, and delete lifecycle without introducing shopping, checkout, or supplier functionality. |
| `SPEC-002` | Specify stock-status calculation rules | `type:specification` | REQ-F-006–REQ-F-010, REQ-NF-002 | Define the calculated states `Out of Stock`, `Running Low`, and `Available`, including thresholds, recalculation timing, and independence from expiration state. |
| `SPEC-003` | Specify category lifecycle and constraints | `type:specification` | REQ-F-032–REQ-F-034, REQ-NF-007 | Define Admin-managed categories, category validation, case-insensitive uniqueness, creation rules, product assignment, and deletion blocking when active products use a category. |
| `SPEC-004` | Specify public catalog behavior | `type:specification` | REQ-F-018–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008 | Define Guest catalog visibility, expired-product exclusion, Category and Stock Status filters, empty-state behavior, 20-item pagination, navigation, sorting, default order, and deterministic tie-breaking. |
| `SPEC-005` | Specify Admin access and authorization boundary | `type:specification` | REQ-F-025–REQ-F-027, REQ-F-041, REQ-NF-009 | Define the distinction between Guest catalog access and authenticated Admin inventory access. Specify protection of Admin URLs and inventory-management API operations and preserve explicit scope exclusions. |
| `SPEC-006` | Specify persistence, failure, and concurrency semantics | `type:specification` | REQ-F-035–REQ-F-037, REQ-F-040, REQ-NF-003, REQ-NF-006–REQ-NF-007 | Define missing-record behavior, database/network failure behavior, atomic updates, optimistic locking, stale-update conflict handling, and preservation of the last successfully persisted state. |
| `TEST-001` | Design product validation and lifecycle tests | `type:test` | REQ-F-001–REQ-F-005, REQ-F-011–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-042, REQ-NF-004–REQ-NF-005, REQ-NF-010 | Create test cases for product creation, update, deletion, required fields, Product Name, Price, Expiration Date, expiration transitions, invalid-input rejection, and `Last Modified` behavior. |
| `TEST-002` | Design stock-status tests | `type:test` | REQ-F-006–REQ-F-010, REQ-NF-002 | Cover boundary quantities `0`, `1`, `10`, and `11`, recalculation after updates, persistence of quantity plus Stock Status, and independence from Expired Flag. |
| `TEST-003` | Design category-management tests | `type:test` | REQ-F-032–REQ-F-034, REQ-NF-007 | Test category creation, trimming, empty and over-length names, case-insensitive duplicates, assignment to products, and deletion rejection when active products remain assigned. |
| `TEST-004` | Design Guest catalog tests | `type:test` | REQ-F-018–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008 | Test catalog visibility, exclusion of expired products, filters, empty results, filter reset, pagination boundaries, sorting persistence, tie-breaking, and response-time criteria. |
| `TEST-005` | Design authorization and scope tests | `type:test` | REQ-F-025–REQ-F-027, REQ-F-041, REQ-NF-009 | Test authenticated Admin access, Guest denial through direct URLs and APIs, prevention of unauthorized mutations, public catalog availability, and absence of excluded shopping or supplier functionality. |
| `TEST-006` | Design failure and concurrency tests | `type:test` | REQ-F-035–REQ-F-037, REQ-F-040, REQ-NF-003, REQ-NF-006–REQ-NF-007 | Test stale deleted records, database/network failures, atomicity, optimistic-lock conflicts, conflict messages, retry behavior, and preservation of committed data. |
| `FEATURE-001` | Implement product inventory management | `type:feature` | REQ-F-001–REQ-F-005, REQ-F-011–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-042 | Implement Admin product create, read, update, and permanent delete behavior, field validation, expiration computation, expired warnings, and system-generated `Last Modified` metadata. |
| `FEATURE-002` | Implement stock-status computation | `type:feature` | REQ-F-006–REQ-F-010, REQ-NF-002 | Implement Stock Status calculation and immediate recalculation after successful quantity changes, with atomic persistence of quantity and derived status. |
| `FEATURE-003` | Implement category management | `type:feature` | REQ-F-032–REQ-F-034, REQ-NF-007 | Implement Admin category creation, validation, selection, uniqueness enforcement, and safe deletion rules for categories assigned to active products. |
| `FEATURE-004` | Implement Guest catalog, filtering, pagination, and sorting | `type:feature` | REQ-F-018–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008 | Implement the public catalog with non-expired visibility, Category and Stock Status filters, empty state and reset action, 20-item pagination, navigation controls, and supported sort orders. |
| `FEATURE-005` | Implement Admin authentication and authorization | `type:feature` | REQ-F-025–REQ-F-027, REQ-F-041, REQ-NF-009 | Protect the Admin Inventory Panel and inventory APIs with Admin authentication and authorization while retaining Guest access to the Public Catalog and respecting excluded functionality. |
| `FEATURE-006` | Implement atomic persistence and optimistic locking | `type:feature` | REQ-F-035–REQ-F-037, REQ-F-040, REQ-NF-003, REQ-NF-006–REQ-NF-007 | Implement missing-record responses, persistence-failure handling, atomic product updates, optimistic locking, stale-update conflict warnings, and safe retries without partial writes. |
| `VERIFICATION-001` | Verify product and stock implementation | `type:verification` | REQ-F-001–REQ-F-017, REQ-F-029–REQ-F-031, REQ-F-042, REQ-NF-002–REQ-NF-005, REQ-NF-010 | Execute the product, expiration, validation, stock-status, persistence, and modification-metadata tests against the implemented behavior. |
| `VERIFICATION-002` | Verify catalog behavior and performance | `type:verification` | REQ-F-018–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008 | Verify filtering, expired-product exclusion, empty states, reset behavior, pagination, sorting, stable navigation, and the 2-second catalog response requirement. |
| `VERIFICATION-003` | Verify security, failure, and concurrency behavior | `type:verification` | REQ-F-025–REQ-F-027, REQ-F-035–REQ-F-041, REQ-NF-003, REQ-NF-006–REQ-NF-009 | Verify Admin authorization, direct URL/API denial, scope boundaries, missing-record handling, persistence failures, atomicity, optimistic locking, and conflict preservation. |
| `VALIDATION-001` | Validate SRS coverage and traceability | `type:validation` | REQ-F-001–REQ-F-042, REQ-NF-001–REQ-NF-010 | Confirm that every SRS requirement has an implementation owner, test coverage, acceptance evidence, and traceability entry, with no undocumented functionality added. |
| `DOCUMENTATION-001` | Document operational behavior and constraints | `type:documentation` | REQ-F-004, REQ-F-010–REQ-F-017, REQ-F-025–REQ-F-031, REQ-F-034–REQ-F-042, REQ-NF-006–REQ-NF-010 | Document Admin/Guest boundaries, expiration and deletion behavior, empty states, validation errors, conflict messages, authorization failures, persistence failures, pagination/sorting rules, and modification metadata. |
| `GATE-001` | Approve domain and API specification baseline | `type:gate` | REQ-F-001–REQ-F-042, REQ-NF-001–REQ-NF-010 | Block feature implementation until the domain model, validation rules, catalog contract, authorization boundary, persistence semantics, concurrency policy, and scope exclusions are approved. |
| `GATE-002` | Approve test readiness | `type:gate` | REQ-F-001–REQ-F-042, REQ-NF-001–REQ-NF-010 | Block verification until all requirements have executable or reviewable acceptance tests, including negative paths, timing targets, concurrency cases, and security cases. |
| `GATE-003` | Approve release readiness | `type:gate` | REQ-F-001–REQ-F-042, REQ-NF-001–REQ-NF-010 | Permit release only after verification and validation show that all requirements pass, no unauthorized inventory access is possible, and excluded functionality has not been introduced. |

## Proposed Ticket Dependencies

| Dependent Ticket | Depends On | Dependency Reason |
|---|---|---|
| `SPEC-002` | `SPEC-001` | Stock Status depends on the Product and quantity model. |
| `SPEC-003` | `SPEC-001` | Category rules depend on the Product-to-Category relationship. |
| `SPEC-004` | `SPEC-001`, `SPEC-002` | Catalog filtering, expiration exclusion, sorting, and pagination depend on product and derived Stock Status definitions. |
| `SPEC-005` | `SPEC-001` | Access rules must identify protected inventory resources and public catalog resources. |
| `SPEC-006` | `SPEC-001`, `SPEC-002`, `SPEC-003` | Persistence and concurrency rules apply to products, categories, and derived Stock Status. |
| `TEST-001` | `SPEC-001` | Product tests require the approved product lifecycle and validation contract. |
| `TEST-002` | `SPEC-002` | Stock tests require approved calculation boundaries and transition semantics. |
| `TEST-003` | `SPEC-003` | Category tests require approved category lifecycle rules. |
| `TEST-004` | `SPEC-004` | Catalog tests require approved filtering, pagination, sorting, and empty-state behavior. |
| `TEST-005` | `SPEC-005` | Security and scope tests require approved authorization boundaries. |
| `TEST-006` | `SPEC-006` | Failure and concurrency tests require approved atomicity and locking semantics. |
| `FEATURE-001` | `SPEC-001`, `TEST-001`, `GATE-001` | Product implementation is blocked until its specification and test design are approved. |
| `FEATURE-002` | `SPEC-002`, `TEST-002`, `GATE-001` | Stock-status implementation requires the approved calculation contract and tests. |
| `FEATURE-003` | `SPEC-003`, `TEST-003`, `GATE-001` | Category implementation requires approved lifecycle rules and tests. |
| `FEATURE-004` | `SPEC-004`, `TEST-004`, `FEATURE-001`, `FEATURE-002`, `GATE-001` | Catalog behavior depends on product data and derived Stock Status. |
| `FEATURE-005` | `SPEC-005`, `TEST-005`, `GATE-001` | Authorization implementation requires the approved access contract and security tests. |
| `FEATURE-006` | `SPEC-006`, `TEST-006`, `FEATURE-001`, `FEATURE-002`, `FEATURE-003`, `GATE-001` | Atomic persistence and concurrency behavior span product, stock, and category operations. |
| `VERIFICATION-001` | `FEATURE-001`, `FEATURE-002`, `TEST-001`, `TEST-002`, `GATE-002` | Verification requires implemented product/stock functionality and approved tests. |
| `VERIFICATION-002` | `FEATURE-004`, `TEST-004`, `GATE-002` | Catalog verification requires the catalog implementation and test suite. |
| `VERIFICATION-003` | `FEATURE-005`, `FEATURE-006`, `TEST-005`, `TEST-006`, `GATE-002` | Security, failure, and concurrency verification requires their implementations and tests. |
| `VALIDATION-001` | `VERIFICATION-001`, `VERIFICATION-002`, `VERIFICATION-003`, `DOCUMENTATION-001` | Requirements validation requires verification evidence and documented operational behavior. |
| `DOCUMENTATION-001` | `SPEC-001`–`SPEC-006` | Documentation should reflect the approved specifications. |
| `GATE-001` | `SPEC-001`–`SPEC-006` | Specification baseline gate can only be approved after all domain, catalog, authorization, and persistence specifications are defined. |
| `GATE-002` | `TEST-001`–`TEST-006`, `SPEC-001`–`SPEC-006` | Test readiness requires complete specifications and test coverage. |
| `GATE-003` | `VERIFICATION-001`–`VERIFICATION-003`, `VALIDATION-001`, `DOCUMENTATION-001` | Release approval requires passing verification, SRS validation, and operational documentation. |

## Dependency Flow

```text
SPEC-001
  ├── SPEC-002 ── TEST-002 ── FEATURE-002
  ├── SPEC-003 ── TEST-003 ── FEATURE-003
  ├── SPEC-004 ── TEST-004 ── FEATURE-004
  ├── SPEC-005 ── TEST-005 ── FEATURE-005
  ├── SPEC-006 ── TEST-006 ── FEATURE-006
  └── TEST-001 ────────────── FEATURE-001

SPEC-* + TEST-* ── GATE-001 ── FEATURE-*
TEST-* + SPEC-* ── GATE-002 ── VERIFICATION-*
FEATURE-* ──────────────────── VERIFICATION-*
VERIFICATION-* + DOCUMENTATION-001
              └────────────── VALIDATION-001
VERIFICATION-* + VALIDATION-001 + DOCUMENTATION-001
              └────────────── GATE-003
```


## Human vs Coding Agent Roles

| Task / Phase Type | Primary Owner | Responsibilities & Boundaries |
|---|---|---|
| Initial requirement decomposition & draft schedule | Coding Agent (GitHub Copilot) | Proposes initial ticket breakdown based on SRS requirement IDs, dependencies, and rough effort estimates without inventing out-of-scope features. |
| Specifications (`SPEC-*`) & Documentation (`DOCUMENTATION-*`) | Collaborative (Agent drafts -> Human reviews) | Agent drafts structured descriptions from `srs.md`; student verifies alignment with domain rules and exclusion of out-of-scope features (`REQ-F-027`). |
| Test design (`TEST-*`) | Collaborative (Agent drafts -> Human validates) | Agent creates test cases; student cross-checks them against BDD scenarios from Lab #2 to prevent correlated code/test errors. |
| Feature implementation (`FEATURE-*`) | Mostly Agent (under Human oversight) | Agent generates implementation code for approved specs; student inspects high-risk logic (`REQ-F-014` expiration midnight rule, `REQ-F-040` optimistic locking, `REQ-F-041` Admin authorization). |
| Verification (`VERIFICATION-*`) | Collaborative (Agent runs -> Human evaluates) | Agent runs test suites; student checks outputs, edge cases, and failure/conflict behavior. |
| Intent validation, Traceability sign-off & Gate decisions (`GATE-*`, `PLAN-GATE`) | Human Only | Final approval, `GO` / `REVISE` gate decisions, and risk sign-off are never delegated to the agent. |

## Controlled Addendum Work Units

These tickets extend the original decomposition for the controlled requirements
in Addenda 001 and 002. They do not add functionality beyond those addenda.

| Ticket ID / Key | Title | Type | Covered Requirements | Brief Description |
|---|---|---|---|---|
| `SPEC-007` | Specify expiring-soon inventory behavior | `type:specification` | REQ-F-043 | Specify Admin-only `daysUntilExpiration` and the inclusive `expiringWithinDays` filter. |
| `SPEC-008` | Specify the lightweight Web UI | `type:specification` | REQ-F-044 | Specify the public static interface and its use of existing Guest and Admin REST operations. |
| `TEST-008` | Verify expiring-soon behavior | `type:test` | REQ-F-043 | Cover local-calendar remaining days, expiration-window filtering, invalid bounds, and Guest field exclusion. |
| `TEST-009` | Verify the public Web UI | `type:test` | REQ-F-044 | Cover public HTML routes, required Guest/Admin bindings, and absence of embedded credentials. |
| `FEATURE-007` | Implement expiring-soon inventory behavior | `type:feature` | REQ-F-043 | Implement the Admin computed field and bounded inventory filter. |
| `FEATURE-008` | Implement the static Web UI | `type:feature` | REQ-F-044 | Implement the Guest and Admin interface using only the existing REST API. |
| `VERIFICATION-004` | Verify controlled addenda | `type:verification` | REQ-F-043–REQ-F-044 | Execute TEST-008 and TEST-009 and inspect the Addendum 001/002 contract boundaries. |
| `DOCUMENTATION-002` | Document operational and user workflows | `type:documentation` | REQ-F-043–REQ-F-044 | Maintain the deployment, REST, end-user, and generated API documentation. |

### Traceability Ticket Aliases

The matrix uses `T-*` aliases as compact requirement-domain group keys. Each
alias resolves to the existing SDD ticket IDs listed here; the SDD ticket IDs
remain authoritative for planning and execution.

| Matrix Alias | Requirement Area | Existing Decomposition Tickets |
|---|---|---|
| `T-001` | Product lifecycle, validation, expiration, and modification metadata | `SPEC-001`, `TEST-001`, `FEATURE-001`, `VERIFICATION-001`, `DOCUMENTATION-001` |
| `T-002` | Stock-status calculation and consistency | `SPEC-002`, `TEST-002`, `FEATURE-002`, `VERIFICATION-001` |
| `T-003` | Category lifecycle and constraints | `SPEC-003`, `TEST-003`, `FEATURE-003`, `VERIFICATION-003`, `DOCUMENTATION-001` |
| `T-004` | Guest catalog, filtering, empty states, sorting, and pagination | `SPEC-004`, `TEST-004`, `FEATURE-004`, `VERIFICATION-002`, `DOCUMENTATION-001` |
| `T-005` | Guest/Admin access boundary and excluded scope | `SPEC-005`, `TEST-005`, `FEATURE-005`, `VERIFICATION-003`, `DOCUMENTATION-001` |
| `T-006` | Persistence failures, atomicity, and concurrency | `SPEC-006`, `TEST-006`, `FEATURE-006`, `VERIFICATION-003`, `DOCUMENTATION-001` |
| `T-007` | Addendum 001 expiring-soon behavior | `SPEC-007`, `TEST-008`, `FEATURE-007`, `VERIFICATION-004`, `DOCUMENTATION-002` |
| `T-008` | Addendum 002 Web UI | `SPEC-008`, `TEST-009`, `FEATURE-008`, `VERIFICATION-004`, `DOCUMENTATION-002` |

### Addendum Dependencies

| Dependent Ticket | Depends On | Dependency Reason |
|---|---|---|
| `TEST-008` | `SPEC-007` | Acceptance tests follow the approved expiring-soon contract. |
| `FEATURE-007` | `SPEC-007`, `TEST-008`, `GATE-001` | Implementation follows the controlled requirement and its tests. |
| `TEST-009` | `SPEC-008` | UI acceptance tests follow the approved Web UI contract. |
| `FEATURE-008` | `SPEC-008`, `TEST-009`, `FEATURE-004`, `FEATURE-005`, `GATE-001` | UI behavior depends on the existing catalog and Admin authorization. |
| `VERIFICATION-004` | `FEATURE-007`, `FEATURE-008`, `TEST-008`, `TEST-009`, `GATE-002` | Addendum verification requires both implementations and test suites. |
| `DOCUMENTATION-002` | `SPEC-007`, `SPEC-008`, `FEATURE-007`, `FEATURE-008` | User-facing and API documentation must match the implemented addenda. |
## Phased implementation plan

Estimates are in **working days** for one primary implementer, with approved ticket descriptions and dependencies treated as the baseline. Parallel-ready tasks can shorten elapsed time if work is split across people; review queues can extend it.

| Phase | Tickets and dependencies | Estimated duration |
|---|---|---:|
| **1. Establish the specification baseline** | `SPEC-001` first. Then `SPEC-002` and `SPEC-003` depend on it; `SPEC-004` depends on `SPEC-001` and `SPEC-002`; `SPEC-005` depends on `SPEC-001`; `SPEC-006` depends on `SPEC-001`–`SPEC-003`. Finish with **`GATE-001`**, which depends on all six specification tickets. | 1-2 days, including gate review |
| **2. Design tests and prepare documentation** | `TEST-001`–`TEST-006`, each after its corresponding specification ticket. **`GATE-002`** follows all tests and specifications. `DOCUMENTATION-001` can proceed alongside test design after `SPEC-001`–`SPEC-006` are defined. | 1-3 days; documentation about 1–2 days, partly parallel |
| **3. Implement foundational features** | After **`GATE-001`** and each feature’s related test ticket: `FEATURE-001` product management, `FEATURE-002` stock status, `FEATURE-003` category management, and `FEATURE-005` Admin authorization. These can be developed in parallel where staffing allows. | 1-2 days |
| **4. Implement integrated inventory and catalog behavior** | `FEATURE-004` depends on `FEATURE-001`, `FEATURE-002`, `SPEC-004`, and `TEST-004`. `FEATURE-006` depends on `FEATURE-001`–`FEATURE-003`, `SPEC-006`, and `TEST-006`. | 2-3 days |
| **5. Verify the implementation** | After the relevant features and **`GATE-002`**: `VERIFICATION-001` verifies product/stock behavior; `VERIFICATION-002` verifies the Guest catalog; `VERIFICATION-003` verifies security, failure, and concurrency behavior. These verification tickets can run in parallel. | 2–4 days |
| **6. Validate and release** | `VALIDATION-001` follows all three verification tickets and `DOCUMENTATION-001`. Finish with **`GATE-003`**, the human release-readiness decision. | 1–2 days |

**Overall planning estimate:** roughly **10-12 working days** for one primary implementer, with some overlap between test design, documentation, and implementation. The range allows for integration and review time, not just coding.

## Critical path

The longest likely path runs through the public catalog and its dependencies:

```text
SPEC-001 → SPEC-002 → SPEC-004 → TEST-004
      → GATE-001 → FEATURE-001 + FEATURE-002 → FEATURE-004
      → GATE-002 → VERIFICATION-002
      → VALIDATION-001 → GATE-003
```

There is a second important branch for persistence and concurrency:

```text
SPEC-001 → SPEC-002 + SPEC-003 → SPEC-006 → TEST-006
      → GATE-001 → FEATURE-001 + FEATURE-002 + FEATURE-003
      → FEATURE-006 → VERIFICATION-003
      → VALIDATION-001 → GATE-003
```

Both verification branches converge at `VALIDATION-001`; delays in either can delay release.

## Review and gate bottlenecks

- **`GATE-001` is the main implementation-start bottleneck:** all specification tickets must be complete and approved before feature work begins.
- **`GATE-002` blocks verification:** complete test design and specification coverage are required before verification can start, though implementation may proceed once its own dependencies and `GATE-001` are satisfied.
- **Human review is required throughout:** the decomposition assigns specification review collaboratively and gate decisions to a human. Reserve time for decisions and revisions, especially at `GATE-001` and `GATE-003`.
- Allow extra review attention for expiration timing (**REQ-F-014**), optimistic locking (**REQ-F-040**), and Admin authorization (**REQ-F-041**), which the decomposition identifies as high-risk areas.


## Human Effort & Throughput Bottleneck Estimate

Although GitHub Copilot generates boilerplate code and tests rapidly, human review, BDD cross-checking, and gate decisions remain the primary throughput constraint:

- **Specification review & `GATE-001` approval (`SPEC-001`–`SPEC-006`):** ~4 hours
- **Test review against Lab #2 BDD scenarios & `GATE-002` approval (`TEST-001`–`TEST-006`):** ~3 hours
- **Critical code review & debugging (`REQ-F-014` expiration, `REQ-F-040` optimistic locking, `REQ-F-041` Admin auth):** ~6 hours
- **Final verification audit, traceability check & `GATE-003` release decision:** ~3 hours
- **Total estimated human effort:** **~16 hours** (~2 full working days of active review and decision-making)

## Risk Register

Priority reflects the combined likelihood and impact before mitigation: **High** requires explicit review and verification before the relevant gate; **Medium** requires planned controls and normal verification.

| ID | Category | Description | Manifestation | Potential Impact | Detection Method | Prevention / Mitigation | Severity / Priority |
|---|---|---|---|---|---|---|---|
| RSK-01 | Domain / Date-time | Expiration behavior at midnight may vary if the system timezone or date boundary is interpreted differently. (REQ-F-013, REQ-F-014, REQ-F-017) | A product is marked expired early or late, especially across a date or timezone boundary. | Expired products may be incorrectly visible or hidden in the Guest catalog; Admin warnings may be wrong. | Boundary tests immediately before and at 00:00 on the day after expiry; review behavior across the configured system timezone. | Human reviewer confirms the date/time basis in the specification; implement the same date rule consistently and test boundary dates, leap dates, and reevaluation without editing. | High / High |
| RSK-02 | Technical / Concurrency | Simultaneous updates to the same product may not enforce optimistic locking. (REQ-F-040, REQ-NF-007) | A stale Admin save silently overwrites a newer quantity or other product fields. | Inventory is lost or inconsistent, including an incorrect Stock Status. | Run concurrent-edit tests with two Admin sessions and verify the stale save is rejected and committed values remain unchanged. | Use the product version/modification state on updates; make the compare-and-update atomic; verify conflict handling in `TEST-006` and `VERIFICATION-003`. | High / High |
| RSK-03 | Security / Authorization | Admin-only inventory access may be enforced only in the UI or inconsistently across API operations. (REQ-F-041, REQ-NF-009) | A Guest or unauthorized user accesses inventory through a direct URL or calls a protected API. | Unauthorized disclosure or modification/deletion of inventory and categories. | Attempt direct UI and API access for unauthenticated and non-Admin identities; verify no protected data is returned and no state changes. | Enforce authorization at the server/API boundary for every management operation; include negative access tests and human security review before release. | High / High |
| RSK-04 | Scope / Project | Explicitly excluded functionality may be added during implementation or generated code changes. (REQ-F-027) | Shopping cart, checkout, payment, supplier management, registration, or multi-location inventory appears in UI, API, or data model. | Unapproved scope growth, wasted effort, and divergence from the SRS and project plan. | Review feature diffs, screens, API routes, and traceability against REQ-F-027 at specification and release gates. | Keep requirements as the implementation boundary; reject untraced features; use `TEST-005`, `VERIFICATION-003`, and human gate review to check exclusions. | Medium / Medium |
| RSK-05 | Data Integrity / Validation | Validation rules for names, prices, dates, quantities, and categories may differ between UI and persistence boundaries. (REQ-F-005, REQ-F-029–REQ-F-033, REQ-NF-004–REQ-NF-005) | Invalid or inconsistent values are accepted by one path, such as an API or update form, despite UI validation. | Corrupt product/category data, failed operations, or inconsistent catalog display. | Run boundary and negative-value tests against create and update paths and verify invalid values are not persisted. | Apply the same constraints at both UI and persistence boundaries; use `TEST-001` and `TEST-003`; review edge cases such as whitespace, precision, impossible dates, and case-insensitive duplicates. | High / High |
| RSK-06 | Technical / Reliability | Database or network failure may cause an update to appear successful, partially persist, or lose recoverable Admin input. (REQ-F-035–REQ-F-037, REQ-NF-003, REQ-NF-006) | UI shows success after a failed write, or quantity and Stock Status / other fields diverge. | Lost inventory changes, partial records, or misleading operator feedback. | Inject persistence and connection failures; compare all persisted fields before and after; verify explicit failure feedback and retry behavior. | Persist product fields and derived Stock Status atomically; report failures without success-shaped responses; preserve unsaved input where possible; exercise `TEST-006`. | High / High |
| RSK-07 | Catalog / Performance | Filtering, expiration exclusion, sorting, and pagination may be applied in the wrong order or produce unstable results. (REQ-F-019–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008) | Expired products appear, pages repeat/skip products, sort resets unexpectedly, empty state is wrong, or response time exceeds 2 seconds. | Incorrect public catalog results and degraded Guest experience. | Test combined filters/sorts/pages with expired and equal-key products; measure response time under normal operating conditions. | Define and test the processing order (exclude expired, filter, sort, then paginate); use deterministic tie-breaking; verify empty and boundary-page behavior with `TEST-004`. | High / High |
| RSK-08 | AI / Requirement Interpretation | A coding agent may misunderstand requirement wording, omit a condition, or implement an unstated assumption. | Generated behavior differs from SRS—for example treating expiration as inclusive/exclusive incorrectly or allowing category deletion while in use. | Requirement non-conformance, rework, or a defect that reaches release. | Human review compares generated specifications, code, and test cases directly against the source requirement IDs and BDD scenarios. | Provide the relevant SRS and approved ticket context; require traceable changes; ask for explicit assumptions rather than accepting inferred behavior; have a human approve specifications and high-risk code. | High / High |
| RSK-09 | AI / Test Independence | The same agent or prompt may generate implementation and tests from the same mistaken interpretation. | Tests pass while both code and tests share the same omission or incorrect boundary. | False confidence and undetected requirement violations. | Independently derive test cases from SRS/BDD; human cross-checks tests against requirements and manually reviews edge-case coverage. | Separate test design/review from implementation where practical; base tests on source requirements rather than generated code; retain adversarial/negative tests for critical rules. | High / High |
| RSK-10 | AI / Non-determinism | Agent output may vary between runs or include unrequested changes, inconsistent conventions, or flaky tests. | Repeated generation changes behavior or unrelated files; test outcomes vary without code changes. | Unreviewed regressions, noisy diffs, and uncertain implementation state. | Inspect each diff; rerun focused and relevant regression tests; check repeatability of tests and generated results. | Keep tasks bounded; constrain changes to ticket scope; use version control and reproducible test commands; reject unrequested changes and require review for each accepted result. | Medium / Medium |
| RSK-11 | AI / Context Staleness | The agent may work from outdated SRS, decomposition, traceability, or plan content after revisions. | Tickets, tests, or code refer to superseded rules or mismatched IDs. | Implementation and verification become inconsistent with the approved baseline. | Check requirement IDs and ticket mapping against current `spec/srs.md` and `spec/decomposition.md` at task start and during review. | Treat current repository documents as source of truth; provide the relevant current sections for each task; revalidate assumptions after document changes; keep the traceability matrix synchronized. | Medium / Medium |
| RSK-12 | Process / Human Oversight | Human review or gate decisions may be skipped, rushed, or treated as a formality because agent output appears complete. | `GATE-001`, `GATE-002`, or `GATE-003` proceeds without checking requirement coverage, security, or high-risk behavior. | Critical defects or scope errors reach later phases or release. | Gate checklist records reviewer, evidence, unresolved risks, and explicit GO/REVISE decision; audit evidence for high-control requirements. | Preserve human-only gate decisions as specified in the decomposition; schedule review time; block progression when evidence is missing or unresolved high risks remain. | High / High |

## High-Control Requirements

The following requirements need extra verification and explicit human review because their failure could cause incorrect inventory state, unauthorized access, or a major breach of scope:

| Requirement(s) | Control Focus | Additional Review / Verification |
|---|---|---|
| REQ-F-013, REQ-F-014, REQ-F-017 | Product validity through the expiration date, midnight transition, and automatic reevaluation. | Human confirmation of the timezone/date basis; boundary tests immediately before and at the expiry transition, including leap/calendar cases. |
| REQ-F-027 | Exclusion of shopping, checkout, payment, supplier management, registration, and multi-location inventory. | Review product scope, UI, API, and data model at `GATE-001` and `GATE-003`; verify no excluded functionality was introduced. |
| REQ-F-035–REQ-F-037, REQ-NF-003, REQ-NF-006 | Missing records, failure transparency, atomic persistence, and durable confirmed updates. | Failure injection, stale-record scenarios, persistence inspection, and confirmation that failed writes neither partially apply nor report success. |
| REQ-F-040, REQ-NF-007 | Optimistic locking and deterministic concurrent updates. | Two-session concurrent-update tests; verify stale writes are rejected and the winning update plus Stock Status remains intact. |
| REQ-F-041, REQ-NF-009 | Admin authentication and authorization on direct UI and API access. | Human security review and negative tests for Guest, unauthenticated, and non-Admin access to every management operation. |
| REQ-F-005, REQ-F-029–REQ-F-034, REQ-NF-004–REQ-NF-005 | Validation and category constraints at all write boundaries. | Test invalid, boundary, and duplicate values on both create and update paths; verify no invalid data persists. |
| REQ-F-019–REQ-F-024, REQ-F-028, REQ-F-038–REQ-F-039, REQ-NF-001, REQ-NF-008 | Expired-product exclusion, filters, empty states, sorting, pagination, stable results, and response time. | Combined-condition catalog tests, page-boundary and tie cases, and measured response time against the 2-second target. |
| REQ-F-042, REQ-NF-010 | System-generated `Last Modified` metadata and transaction consistency. | Verify timestamp format/timezone and that it changes only on a successfully committed create/update, not on rejected or failed operations. |

`GATE-001` should review the specification and unresolved assumptions for these controls; `GATE-002` should confirm their test coverage; and `GATE-003` should require verification evidence and human sign-off before release.
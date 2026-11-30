# Documentation Verification Report

## Scope and Method

This report records the documentation and traceability verification for
Laboratory Work #6, Steps 8–12. The review compared the deployment and user
guides with runtime configuration, routes, OpenAPI definitions, Python module
documentation, automated tests, and the HTML UI. No `src/` business logic was
changed.

The traceability audit was run against the requirement declarations in
`spec/srs.md` and the two addenda, `spec/decomposition.md`, all
`tests/test_*.py` modules, referenced Python files, Sphinx source pages, and
the actual `id` attributes in `static/index.html`.

## Verification Results

| Area | Verification evidence | Result |
|---|---|---|
| README setup/configuration | Checked documented prerequisites, install/start/test/lint/docs commands, and links against repository files. Compared the four environment-variable defaults with `src/core/config.py`. | Pass. Defaults match: `ADMIN_BEARER_TOKEN=dev-admin-token`, `SYSTEM_TIMEZONE=Europe/Kyiv`, `DATABASE_PATH=data/inventory.sqlite3`, and `PRODUCT_NAME_COLLATION=C`. |
| README URLs | Reviewed the Web UI (`http://127.0.0.1:8000/` and `/ui`) and Swagger UI (`http://127.0.0.1:8000/docs`) URLs. UI route tests exercise public `GET /` and `GET /ui`; API access is covered by the contract tests. | Pass. URL paths match the application routes; endpoints are served by a running local server when launched as documented. |
| REST API guide | Compared documented REST endpoints, authentication, headers, request/response fields, status/error behavior, and Addenda 001–002 with `spec/openapi.yaml`, `src/api/routes_admin.py`, `src/api/routes_catalog.py`, services, repositories, and schemas. The live contract test passed. | Pass. `GET /` and `/ui` are correctly documented as HTML routes excluded from the REST/OpenAPI schema. |
| Sphinx sources | Checked the `main`, `api`, `core`, `models`, `repositories`, and `services` module pages and the index toctree against source package/module names. | Pass. All referenced Python modules have Sphinx autodoc pages. |
| Sphinx HTML build | Executed `sphinx-build -b html docs/sphinx docs/generated-api`. | Pass. Build completed successfully without import errors. |
| User guide and UI | Compared workflow instructions with visible labels, client-side behavior, and IDs in `static/index.html`. JavaScript is embedded in the HTML; there is no separate `static/app.js`. | Pass with the UI limitations below documented accurately. |
| Addendum UI route behavior | `tests/test_09_addendum_web_ui.py` checks both public HTML routes, controls/API bindings, and that HTML does not expose a server token. | Pass. |
| OpenAPI and structured logging | `tests/test_07_contract_and_logging.py` checks live paths/operations/request contracts and safe structured action/error logging. | Pass. |

### Executed Verification Commands

| Command | Result |
|---|---|
| `ruff check src tests` | Pass — all checks passed. |
| `ruff format --check src tests` | Pass — 37 files already formatted. |
| `python -m pytest` | Pass — 79 tests passed. One Starlette deprecation warning was emitted by the installed TestClient/httpx integration. |
| `sphinx-build -b html docs/sphinx docs/generated-api` | Pass — build succeeded. |

## Traceability Matrix Audit

The audit validated requirement coverage and references in
[`traceability-matrix.md`](../spec/traceability-matrix.md). It checked all
54 expected requirements, ticket aliases, test-file/function references,
implementation module paths, UI IDs, Sphinx pages, and documentation files.

| Audit check | Result |
|---|---:|
| Requirements expected / present in sources | 54 / 54 |
| Requirement rows / unique requirement IDs | 54 / 54 |
| Broken or duplicate requirement IDs | 0 |
| Unmapped requirements | 0 |
| Referenced test functions checked | 93 |
| Test files referenced / discovered | 9 / 9 |
| Orphan test files | 0 |
| Invalid test function references | 0 |
| Implementation module paths checked / missing | 18 / 0 |
| UI element IDs checked / missing | 31 / 0 |
| Sphinx pages checked / missing | 6 / 0 |
| Broken ticket aliases | 0 |
| Invalid documentation-file references | 0 |

The SRS acceptance criteria are shared BDD scenarios rather than individually
numbered items. The matrix assigns `AC-F-001`–`AC-F-044` and
`AC-NF-001`–`AC-NF-010` as stable traceability keys, without changing
requirements. `T-001`–`T-008` are aliases for existing decomposition tickets;
the alias crosswalk is included in `spec/decomposition.md`.

## Discrepancies and Disposition

| Finding | Evidence and documentation disposition | Status |
|---|---|---|
| REQ-F-028 describes a “Clear filters” action. | `static/index.html` has no dedicated clear button. The User Guide now accurately explains the available reset: return category and stock filters to “All,” clear search if needed, and apply filters. | Documented; the literal dedicated-button requirement remains a UI implementation gap. |
| REQ-F-038 calls for page navigation. | The UI exposes Previous/Next and a current-page label, not direct page-number controls. The User Guide describes only the implemented navigation. | Documented; direct page-number navigation remains a UI implementation gap if required by the approved interpretation. |
| Category deletion has no Web UI control. | The REST endpoint exists; the User Guide directs Admins to Swagger/API and explains `409 CATEGORY_IN_USE`. Addendum 002 requires category creation but not a category-delete form. | Documented as API-only; no change required by Addendum 002. |
| Product-name symbol validation is server-side. | The product form applies required/max-length browser constraints; the API performs the allowed-symbol validation and returns an `ApiError` displayed in the Admin notice. The guide describes the constraint and server feedback rather than claiming a client-side symbol validator. | Documented; API remains authoritative. |
| JavaScript is not a separate `static/app.js`. | UI logic is inline in `static/index.html`; the matrix and documentation references were aligned to the actual file. | Resolved in documentation and traceability references. |
| Contract/logging test file was initially absent from matrix coverage. | The matrix now maps `tests/test_07_contract_and_logging.py` to authentication contract and safe failure/logging criteria. The rerun confirms all nine test files are referenced. | Resolved; zero orphan test files. |

## Overall Result

The documentation command checks, test suite, Sphinx build, and automated
traceability audit pass. All requirement IDs and references are mapped and
resolvable. The two noted catalog UI differences are explicitly recorded for
requirements-owner disposition; documentation describes current behavior and
does not claim those controls exist.

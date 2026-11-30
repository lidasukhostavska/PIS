# Coding Convention

## Base Style

| Rule | Convention |
|---|---|
| Python style | PEP 8 |
| Maximum line length | 88 characters |
| Indentation | Four spaces; do not use tabs |
| Quotes | Double quotes for strings |
| Imports | Absolute imports, grouped and sorted by Ruff |
| Type annotations | Explicit annotations for public functions and data attributes |
| Formatting and linting | Run `ruff format src tests` and `ruff check src tests` |

Ruff settings are maintained in the repository-level `ruff.toml`. Source changes
must preserve the REST contract, JSON field aliases, and domain rules in
`spec/srs.md`.

## Domain Naming

Use the SRS glossary as the source of truth for domain concepts. Python
identifiers use `PascalCase` for classes and `snake_case` for functions,
methods, variables, and Python attributes. API field aliases and header names
retain their exact contract spelling.

| Domain or contract term | Naming rule |
|---|---|
| `Product`, `CatalogProduct`, `Category` | Use these exact class names for their respective domain/API models. |
| `StockStatus` | Use for the calculated inventory status type. |
| `OutOfStock` | Python enum member `OUT_OF_STOCK`; wire value remains `Out of Stock`. |
| `LowStock` | Python enum member `LOW_STOCK`; wire value remains `Running Low`. |
| `Available` | Python enum member `AVAILABLE`; wire value remains `Available`. |
| `stockStatus` | Use `stock_status` internally and preserve `stockStatus` as the JSON alias. |
| `expirationDate` | Use `expiration_date` internally and preserve `expirationDate` as the JSON alias. |
| `daysUntilExpiration` | Use `days_until_expiration` internally and preserve `daysUntilExpiration` as the JSON alias. |
| `snapshotToken` | Use `snapshot_token` internally and preserve `snapshotToken` as the JSON alias. |
| `Idempotency-Key` | Preserve this exact HTTP header spelling; use `idempotency_key` in Python. |
| `ApiError` | Use this exact class name for the standard API error response. |

The stock-status enum member names are Python implementation names only. Their
wire values remain the SRS glossary values and must not be changed by internal
renaming.

## Docstring Standard

Use Google-style Python docstrings for modules, classes, and public functions
and methods. Write a concise summary first, followed by relevant detail. Include
type information in signatures, not repeated in prose. Document behavior and
domain constraints that are not obvious from the signature.

Use only the tags listed below. Include a section only when it adds information;
for example, omit `Returns:` for a function returning `None`. Document exceptions
that callers can reasonably handle, rather than implementation-only failures.

| Tag | Required content |
|---|---|
| `Args:` | Each relevant parameter and its meaning, including domain bounds or format constraints when applicable. |
| `Returns:` | The returned value and any meaningful domain or API semantics. |
| `Raises:` | Exceptions a caller may need to handle and the condition that raises each. |
| `Attributes:` | Public class or model attributes and any computed, read-only, or wire-contract behavior. |
| `Note:` | Important invariants, boundary behavior, security constraints, or other context that does not fit the sections above. |

Example:

```python
def find_product(product_id: str) -> Product:
    """Return one inventory product by its identifier.

    Args:
        product_id: Identifier of the product to retrieve.

    Returns:
        The stored product, with computed expiration state.

    Raises:
        ProductNotFoundError: If no product has the supplied identifier.
    """
```

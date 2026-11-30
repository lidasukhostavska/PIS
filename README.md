# Store Inventory and Public Catalog

A FastAPI application for managing a store's product inventory and serving a
public catalog. Admins can manage products and categories; Guests can browse,
search, filter, sort, and page through eligible products. A lightweight Web UI
uses the same REST API.

## Scope

The application follows REQ-F-027: it does **not** provide a shopping cart,
checkout, payment processing, supplier management, user registration, or
multi-location inventory.

## Prerequisites

- Python 3.10 or newer
- `pip`
- A virtual environment (recommended)

Run commands from the repository root. SQLite is included with Python; the
application creates the configured database file and parent directory as
needed.

## Install

### Windows PowerShell

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS or Linux

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Configuration

Settings are read from environment variables when the application starts. The
defaults below match `src/core/config.py`.

| Environment variable | Default | Purpose |
|---|---|---|
| `ADMIN_BEARER_TOKEN` | `dev-admin-token` | Bearer credential required by every `/admin/*` endpoint. Set a unique secret outside local development. |
| `SYSTEM_TIMEZONE` | `Europe/Kyiv` | IANA timezone used for expiration-date calculations and `daysUntilExpiration`. |
| `DATABASE_PATH` | `data/inventory.sqlite3` | SQLite database file path; a relative path is resolved from the working directory. |
| `PRODUCT_NAME_COLLATION` | `C` | Product-name collation selector used when sorting the Guest catalog. |

Example PowerShell configuration:

```powershell
$env:ADMIN_BEARER_TOKEN = "replace-with-a-private-token"
$env:SYSTEM_TIMEZONE = "Europe/Kyiv"
$env:DATABASE_PATH = "data/inventory.sqlite3"
$env:PRODUCT_NAME_COLLATION = "C"
```

Example macOS/Linux configuration:

```sh
export ADMIN_BEARER_TOKEN="replace-with-a-private-token"
export SYSTEM_TIMEZONE="Europe/Kyiv"
export DATABASE_PATH="data/inventory.sqlite3"
export PRODUCT_NAME_COLLATION="C"
```

The local default token is public and is not suitable for a deployed
environment. Configure a secret before exposing the application beyond a
trusted local machine. The Admin Web UI asks for the token and does not embed or
store it.

## Start the application

With the virtual environment active and configuration set, run:

```sh
uvicorn src.main:app --reload
```

Open:

- **Web UI:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/) (also
  [http://127.0.0.1:8000/ui](http://127.0.0.1:8000/ui))
- **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

The Guest catalog and static Web UI are public. Admin inventory and category
operations require the configured Bearer token. See the
[End-User Guide](docs/user-guide.md) for UI workflows and the
[REST API Guide](docs/rest-api-guide.md) for endpoint details and examples.

## Verification

Run the complete test suite:

```sh
python -m pytest
```

Run Ruff checks and formatting:

```sh
ruff check src tests
ruff format src tests
```

Build the API reference from source docstrings:

```sh
sphinx-build -b html docs/sphinx docs/generated-api
```

The generated site entry point is `docs/generated-api/index.html`. To create a
single-page version as well:

```sh
sphinx-build -b singlehtml docs/sphinx docs/generated-api-single
```

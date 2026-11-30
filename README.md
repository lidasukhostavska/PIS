# Store Inventory and Public Catalog

The application provides a public product catalog and an authenticated Admin inventory API, plus a lightweight browser interface.

## Run locally

Install the dependencies and start the FastAPI application:

```powershell
python -m pip install -r requirements.txt
$env:ADMIN_BEARER_TOKEN = Read-Host "Choose a local Admin token"
python -m uvicorn src.main:app --reload
```

Open the **Web UI** at [http://127.0.0.1:8000/](http://127.0.0.1:8000/) (also available at `/ui`) or use [Swagger UI](http://127.0.0.1:8000/docs) to explore the REST API.

For Admin actions in the Web UI, enter the same value configured in `ADMIN_BEARER_TOKEN`. The static page does not embed or persist the token.

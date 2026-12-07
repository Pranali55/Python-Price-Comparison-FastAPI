# Python Price Comparison Application

A FastAPI + PostgreSQL portfolio application that stores product offers and compares recorded prices across public product pages.

## Features
- Add a product label and a public product-page URL
- Extract product title and price from Product JSON-LD or Open Graph metadata
- Store offers and price-check history in PostgreSQL
- Display lowest recorded price first
- Refresh previously saved product source URLs
- Demo comparison data (no external website requests)
- REST API and browser dashboard
- Unit tests for metadata parsing, URL validation and API health

## Technology
Python 3.11+, FastAPI, SQLAlchemy 2, PostgreSQL, Psycopg 3, Requests, BeautifulSoup, Jinja2 and HTML/CSS/JavaScript.

## Windows setup (local Python + PostgreSQL)
1. Install Python 3.11+ and PostgreSQL 16.
2. During PostgreSQL setup, create a database named `price_comparison` and a user `priceapp` with a password of your choice. Example SQL (run in pgAdmin Query Tool while connected as a database administrator):

```sql
CREATE USER priceapp WITH PASSWORD 'change-this-password';
CREATE DATABASE price_comparison OWNER priceapp;
```

3. Extract this ZIP and open the project folder in VS Code.
4. In PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5. Set the connection string for the current PowerShell session (replace the password):

```powershell
$env:DATABASE_URL = "postgresql+psycopg://priceapp:change-this-password@localhost:5432/price_comparison"
```

6. Start the app:

```powershell
uvicorn app.main:app --reload
```

Open:
- Dashboard: http://127.0.0.1:8000
- Swagger API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## Easiest setup: Docker Desktop
If Docker Desktop is installed and running:

```powershell
docker compose up --build
```

The compose file starts PostgreSQL and the FastAPI app. Visit http://127.0.0.1:8000. Stop with `Ctrl+C`, or run `docker compose down`. Add `-v` to remove the database volume too (this permanently deletes demo data).

## Demo mode
Click **Load demo comparison** in the dashboard, or call:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/demo
```

Demo offers use reserved `.example` domains and are illustrative only; no real stores or current prices are represented.

## Add a product source
Use the dashboard form, or call:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/products `
  -ContentType "application/json" `
  -Body '{"name":"Product label","url":"https://permitted-store.example/product-page"}'
```

The target page must be public and must permit automated access. The scraper checks `robots.txt`, sends a descriptive User-Agent, enforces a timeout and response-size limit, and supports common Product JSON-LD and Open Graph metadata. Many stores use dynamic markup or restrict bots, so extraction is not guaranteed.

## API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/products` | List products and offers |
| POST | `/api/products` | Fetch and save a product offer |
| POST | `/api/products/{id}/refresh` | Refresh saved source URLs |
| DELETE | `/api/products/{id}` | Delete a product and its offers |
| POST | `/api/demo` | Load illustrative demo data |

## Tests
The tests use SQLite for API testing and mock-free HTML parser tests; they do not call real shopping websites.

```powershell
python -m unittest discover -s tests -v
```

Or:

```powershell
pytest -q
```

## GitHub upload
Create a new empty GitHub repository named `Python-Price-Comparison-FastAPI`. Do not initialize it with a README, license or .gitignore.

```powershell
git init
git add .
git commit -m "Initial commit: Python Price Comparison"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/Python-Price-Comparison-FastAPI.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username.

Suggested repository description:

> Python price comparison application built with FastAPI and PostgreSQL. Extracts product prices from permitted public product pages, stores offer history, and displays the lowest recorded offer through a web dashboard and REST API.

Suggested topics: `Python`, `FastAPI`, `PostgreSQL`, `SQLAlchemy`, `BeautifulSoup`, `Web-Scraping`, `Price-Comparison`, `REST-API`.

## Responsible scraping and security notes
- Scrape only websites you own or are authorized to access, and only where their terms and robots policy permit it.
- Respect rate limits. Do not use this project to bypass CAPTCHAs, logins, paywalls, bot controls or other access restrictions.
- The app rejects localhost and non-public IP addresses and checks robots.txt before fetching. These are safeguards, not a guarantee against every SSRF or DNS-rebinding scenario.
- Before production deployment, add a strict domain allowlist, outbound network controls, per-domain rate limiting, authentication, HTTPS, migrations, monitoring and secrets management.
- Price and availability are snapshots from the last successful fetch, not guaranteed live quotes.

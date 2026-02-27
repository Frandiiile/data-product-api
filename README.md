# Data Product API – Finance Analytics (FastAPI + PostgreSQL)

A production-style Data Product REST API exposing financial datasets from a mini Data Warehouse (star schema) stored in PostgreSQL.

This project demonstrates backend engineering, data engineering, and financial analytics in a clean, modular architecture with authentication, analytics endpoints, and automated tests.

---

## Overview

This API:

- Ingests market data (OHLCV) from an open-source provider
- Stores it in a PostgreSQL Data Warehouse (dim/fact schema)
- Exposes raw and analytics-ready endpoints
- Secures access with JWT authentication and RBAC
- Includes automated tests with an isolated test database

---

## Features

### Authentication & Security

- JWT Authentication (OAuth2 Password flow)
- Role-Based Access Control (admin / analyst / viewer)
- Protected endpoints using FastAPI dependencies
- Integrated Swagger OAuth2 login

### Data Warehouse Schema

Star schema design:

- `dim_date`
- `dim_ticker`
- `fact_daily_price`

### Raw Market Data

- OHLCV (Open, High, Low, Close, Volume)
- Filter by ticker and date range
- Pagination support

### Financial Analytics

- Daily percentage returns
- Log returns
- Simple Moving Averages (SMA)
- Rolling volatility
- Cumulative return
- Maximum drawdown
- Performance metrics

### Testing

- Pytest-based test suite
- In-memory SQLite test database
- Dependency overrides for DB isolation
- Coverage for auth and analytics endpoints

---

## Tech Stack

- FastAPI
- SQLAlchemy (sync)
- PostgreSQL
- Docker
- Poetry
- Pandas
- NumPy
- Pytest

---

## Project Structure

```
app/
  api/
    deps.py
    v1/endpoints/
  core/
    config.py
    security.py
  db/
    session.py
  etl/
    load_prices.py
  services/
    prices_service.py
tests/
sql/
docker-compose.yml
pyproject.toml
README.md
```

---

## Installation

### 1. Install dependencies

```bash
poetry install
```

### 2. Start PostgreSQL (Docker)

```bash
docker compose up -d
```

### 3. Create Data Warehouse tables (PowerShell)

```powershell
Get-Content .\sql\warehouse.sql | docker exec -i data_product_db psql -U postgres -d dataprod
```

### 4. Load finance data (ETL)

```bash
poetry run python app/etl/load_prices.py
```

This loads market data into the Data Warehouse.

### 5. Run the API

```bash
poetry run uvicorn app.main:app --reload
```

Swagger UI:

http://127.0.0.1:8000/docs

---

## Authentication Flow

1. `POST /api/v1/auth/register`
2. `POST /api/v1/auth/login`
3. Click **Authorize** in Swagger
4. Access protected endpoints

---

## API Endpoints

### Market Data

- `GET /api/v1/datasets/tickers`
- `GET /api/v1/datasets/prices?ticker=AAPL&start=2023-01-01&end=2023-12-31`

### Analytics

- `GET /api/v1/datasets/prices/returns?ticker=AAPL`
- `GET /api/v1/datasets/prices/indicators?ticker=AAPL&sma=20,50&vol=20`
- `GET /api/v1/datasets/prices/performance?ticker=AAPL`

---

## Running Tests

```bash
poetry run pytest -q
```

All tests run against an in-memory SQLite database to ensure isolation and reproducibility.

---

## Architectural Principles

- Separation of concerns (API / Services / DB / ETL)
- Stateless JWT authentication
- Dependency injection for database sessions
- Star schema modeling
- Server-side analytics computation
- JSON-safe output (NaN converted to None)

---

## Example Use Case

Retrieve AAPL performance over 2023:

```
GET /api/v1/datasets/prices/performance?ticker=AAPL&start=2023-01-01&end=2023-12-31
```

Returns:

- Cumulative return
- Maximum drawdown
- Performance time series

---

## Why This Project Matters

This project demonstrates:

- Backend engineering best practices
- Data pipeline design (ETL → DWH → API)
- Financial analytics implementation
- Secure REST API architecture
- Test-driven development

It simulates a real-world Data Product architecture suitable for finance or analytics environments.

---

## Future Improvements

- Beta and correlation vs benchmark
- Sharpe ratio with risk-free rate integration
- Caching layer (Redis)
- Async database support
- CI/CD pipeline
- Full Dockerized deployment
- Additional financial risk metrics
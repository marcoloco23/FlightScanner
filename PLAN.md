# FlightScanner — Modernization Plan

## Vision

Build a **state-of-the-art flight deal scanner** that continuously monitors flight
prices across multiple sources, alerts users to deals, and provides a clean interface
for exploring cheap flights. Think "Scott's Cheap Flights" meets modern engineering.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (htmx + Jinja2)             │
│         Lightweight, server-rendered, fast               │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────────┐
│                  FastAPI Backend                         │
│  ┌──────────┐ ┌──────────┐ ┌──────────────┐            │
│  │ Search   │ │ Alerts   │ │ Deal         │            │
│  │ API      │ │ Engine   │ │ Discovery    │            │
│  └────┬─────┘ └────┬─────┘ └──────┬───────┘            │
│       │             │              │                    │
│  ┌────▼─────────────▼──────────────▼───────┐            │
│  │         Flight Provider Layer           │            │
│  │  (Amadeus, Kiwi/Tequila, Serpapi)       │            │
│  └─────────────────────────────────────────┘            │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              PostgreSQL + Redis                         │
│   Prices, alerts, users │ Cache, rate limits, queues    │
└─────────────────────────────────────────────────────────┘
```

---

## Tech Stack (State of the Art, 2026)

| Layer              | Choice                        | Why                                                    |
| ------------------ | ----------------------------- | ------------------------------------------------------ |
| Language           | **Python 3.12+**              | Async-first, modern type hints, fastest CPython ever   |
| Package manager    | **uv**                        | 10-100x faster than pip, lockfile support, replaces venv + pip + pip-tools |
| Project config     | **pyproject.toml**            | Single source of truth (PEP 621)                       |
| Web framework      | **FastAPI 0.115+**            | Async, automatic OpenAPI docs, Pydantic v2 integration |
| Data validation    | **Pydantic v2**               | Rust-powered, 5-50x faster than v1                     |
| Database           | **PostgreSQL** via **SQLAlchemy 2.0** (async) | Typed ORM, async sessions, mature ecosystem  |
| Migrations         | **Alembic**                   | Standard for SQLAlchemy                                |
| Cache / Queue      | **Redis** via **redis-py**    | Price caching, rate limiting, background task queue     |
| Background tasks   | **ARQ** (async Redis queue)   | Lightweight, async-native, perfect for price scanning  |
| Frontend           | **Jinja2 + htmx + Tailwind CSS** | No JS build step, server-rendered, instant interactivity |
| HTTP client        | **httpx**                     | Async, HTTP/2, modern replacement for requests          |
| Linting            | **Ruff**                      | Replaces flake8 + isort + pyupgrade + 50 other tools   |
| Formatting         | **Ruff format**               | Drop-in Black replacement, 100x faster                 |
| Type checking      | **mypy** (strict mode)        | Catch bugs before runtime                              |
| Testing            | **pytest + pytest-asyncio + httpx** | Async test support, TestClient                   |
| CI/CD              | **GitHub Actions**            | Matrix testing, Docker build, deploy                   |
| Containerization   | **Docker** (multi-stage)      | Minimal production image with uv                       |
| Pre-commit         | **pre-commit** with ruff + mypy | Enforce quality on every commit                      |

---

## Flight Data Sources

| Provider           | Tier          | Use Case                                     |
| ------------------ | ------------- | -------------------------------------------- |
| **Amadeus**        | Free (500/mo) | Primary flight search — real GDS data         |
| **Kiwi Tequila**   | Free          | Deal discovery, "virtual interlining"          |
| **SerpAPI**        | Free (100/mo) | Google Flights scraping as fallback            |

All providers behind an **abstract `FlightProvider` protocol** so new sources
can be added without touching existing code.

---

## Project Structure

```
FlightScanner/
├── pyproject.toml              # All project config (deps, ruff, mypy, pytest)
├── uv.lock                     # Reproducible lockfile
├── Dockerfile                  # Multi-stage production build
├── docker-compose.yml          # Local dev (app + postgres + redis)
├── alembic.ini                 # Migration config
├── alembic/                    # Database migrations
│   └── versions/
├── src/
│   └── flightscanner/
│       ├── __init__.py
│       ├── app.py              # FastAPI app factory
│       ├── config.py           # Settings via pydantic-settings
│       ├── models/             # SQLAlchemy models
│       │   ├── __init__.py
│       │   ├── flight.py
│       │   ├── alert.py
│       │   └── user.py
│       ├── schemas/            # Pydantic request/response schemas
│       │   ├── __init__.py
│       │   ├── flight.py
│       │   └── alert.py
│       ├── providers/          # Flight data providers (pluggable)
│       │   ├── __init__.py
│       │   ├── base.py         # Protocol / ABC
│       │   ├── amadeus.py
│       │   ├── kiwi.py
│       │   └── serpapi.py
│       ├── services/           # Business logic
│       │   ├── __init__.py
│       │   ├── search.py       # Aggregate multi-provider search
│       │   ├── deals.py        # Deal detection logic
│       │   └── alerts.py       # Price alert management
│       ├── api/                # FastAPI routers
│       │   ├── __init__.py
│       │   ├── flights.py
│       │   ├── alerts.py
│       │   └── health.py
│       ├── workers/            # Background tasks (ARQ)
│       │   ├── __init__.py
│       │   └── scanner.py      # Periodic price scanning
│       ├── templates/          # Jinja2 HTML templates
│       │   ├── base.html
│       │   ├── index.html
│       │   ├── search.html
│       │   └── alerts.html
│       ├── static/             # Tailwind CSS output, favicon
│       │   └── css/
│       └── db.py               # Async engine + session factory
├── tests/
│   ├── conftest.py             # Shared fixtures (async client, db)
│   ├── test_api/
│   │   ├── test_flights.py
│   │   └── test_alerts.py
│   ├── test_providers/
│   │   ├── test_amadeus.py
│   │   └── test_kiwi.py
│   └── test_services/
│       ├── test_search.py
│       └── test_deals.py
├── .github/
│   └── workflows/
│       └── ci.yml              # Lint + type-check + test + Docker build
├── .pre-commit-config.yaml
├── .env.example                # Template for local env vars
├── .gitignore
└── .python-version             # Pin Python 3.12
```

---

## Implementation Phases

### Phase 1: Foundation (Core Infrastructure)
1. Initialize project with `pyproject.toml` (uv, ruff, mypy, pytest config)
2. FastAPI app factory with health check endpoint
3. Pydantic settings (`config.py`) for all env-driven configuration
4. PostgreSQL async setup (SQLAlchemy 2.0 + Alembic)
5. Docker Compose for local dev (app + postgres + redis)
6. CI pipeline (GitHub Actions: lint, type-check, test)
7. Pre-commit hooks
8. `.gitignore`, `.env.example`, `.python-version`

### Phase 2: Flight Provider Layer
1. `FlightProvider` protocol (abstract interface)
2. Amadeus provider implementation (search, pricing)
3. Kiwi/Tequila provider implementation
4. Provider aggregation service (fan-out search, merge + deduplicate results)
5. Response caching with Redis (TTL-based)
6. Rate limiting per provider
7. Tests with mocked API responses

### Phase 3: Search API & Frontend
1. Flight search API endpoint (`POST /api/flights/search`)
2. Pydantic schemas for request/response
3. Jinja2 + htmx search page (origin, destination, dates, passengers)
4. Search results display with htmx partial updates
5. Tailwind CSS styling
6. Airport autocomplete (static IATA database or Amadeus locations API)
7. Flexible date search (±3 days grid)

### Phase 4: Deal Discovery & Alerts
1. SQLAlchemy models for alerts and price history
2. Background scanner worker (ARQ) — periodic price checks
3. Deal detection algorithm (historical price comparison, % below average)
4. Price alert CRUD API (`/api/alerts`)
5. Alert notification (email via SMTP or webhook)
6. Alerts management UI page
7. Price history charts (lightweight, server-rendered)

### Phase 5: Polish & Production Readiness
1. Multi-stage Dockerfile (uv-based, minimal image)
2. Structured logging (structlog)
3. Error handling middleware (consistent error responses)
4. Request ID tracing
5. OpenAPI documentation polish
6. Rate limiting on public endpoints
7. CORS configuration
8. Security headers

---

## Key Design Principles

1. **Provider-agnostic**: All flight data sources implement a common `Protocol`.
   Adding a new source = one new file, zero changes elsewhere.

2. **Async everywhere**: FastAPI, SQLAlchemy 2.0 async, httpx, ARQ — no blocking
   calls in the hot path.

3. **Type-safe**: Strict mypy, Pydantic v2 for all boundaries. Bugs caught at
   lint time, not runtime.

4. **No JS build step**: htmx + Jinja2 gives SPA-like interactivity with zero
   JavaScript bundling complexity. Tailwind via standalone CLI.

5. **12-factor app**: All config via environment variables, stateless app tier,
   backing services as attached resources.

6. **Test pyramid**: Unit tests for services/providers (mocked), integration
   tests for API endpoints (TestClient), no flaky E2E tests.

7. **Minimal dependencies**: Every dependency earns its place. No utility
   libraries for things the stdlib handles.

---

## Non-Goals (Intentionally Out of Scope)

- User authentication (keep it simple — single-user or API-key based)
- Payment processing
- Booking (we find deals, we don't sell tickets)
- Mobile app (responsive web is sufficient)
- Kubernetes / cloud-native deployment (Docker Compose is enough)

# Demo Log Management - Backend

This is the FastAPI backend for the Demo Log Management System. It serves as the core API for log ingestion, search, statistics, and alerting.

## Features

- **REST API**: Built with FastAPI for high performance and asynchronous request handling.
- **Log Ingestion**: API endpoints for receiving log events (integrates with Vector).
- **Search & Stats**: Endpoints to query logs and generate dashboard statistics.
- **Background Tasks**: 
  - **Alert Engine**: Evaluates alert rules periodically (every 60s).
  - **Data Retention**: Manages database partitions and cleans up old data (hourly).
  - **Threat Intelligence**: Updates threat intel feeds automatically.
- **Authentication & RBAC**: JWT-based authentication with role-based access control (Admin/Viewer).

## Tech Stack

- **Framework**: FastAPI (Python 3.13+)
- **Server**: Uvicorn
- **Database Driver**: `asyncpg` (Connection Pooling)
- **Migrations**: Alembic
- **Task Scheduler**: APScheduler (AsyncIOScheduler)
- **Data Validation**: Pydantic v2
- **Security**: JWT (`python-jose`), Password Hashing (`bcrypt`), Non-root container (`appuser`)

## Directory Structure

```
backend/
├── app/
│   ├── middleware/   # JWT Auth & Tenant isolation dependency
│   ├── models/       # Pydantic schemas (Ingest, Alert, Auth)
│   ├── routers/      # API Route Handlers (auth, logs, stats, alerts, ingest, admin)
│   ├── services/     # Business logic (Alert Engine, Retention, Threat Intel, Metrics)
│   ├── utils/        # Security, GeoIP & RDNS enrichment helpers
│   ├── config.py     # Centralized settings (pydantic-settings)
│   └── database.py   # asyncpg connection pool management
├── data/             # GeoLite2-City.mmdb (GeoIP Database)
├── alembic/          # Database migrations
├── main.py           # Application entrypoint & scheduler lifecycle
├── Dockerfile        # Hardened non-root container image
└── pyproject.toml    # Dependencies & project metadata
```

## Key Environment Variables

| Variable | Default | Description |
|---|---|---|
| `POSTGRES_HOST` | `localhost` | PostgreSQL host |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `POSTGRES_USER` | `log_management` | Database user |
| `POSTGRES_PASSWORD` | `change_me_in_production` | Database password |
| `POSTGRES_DB` | `log_management` | Database name |
| `SECRET_KEY` | `your-secret-key-min-32-chars` | JWT signature secret |
| `VECTOR_TOKEN` | `vector-secret-token` | Ingest authentication token |
| `ALLOWED_ORIGINS` | `http://localhost:3000,...` | CORS allowed origins |

## Development & Local Run

To run the backend standalone without Docker using `uv`:

```bash
# 1. Navigate to backend directory
cd backend

# 2. Install/sync dependencies (creates .venv automatically)
uv sync

# 3. Start local development server
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 4. Run tests
uv run pytest ../tests/ -v
```

Swagger API documentation is available at `http://localhost:8000/api/docs`.

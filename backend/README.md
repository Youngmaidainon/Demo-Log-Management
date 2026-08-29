# Demo Log Management — Backend API

> Asynchronous high-performance SIEM-lite REST API built with **FastAPI**, **asyncpg**, **Pydantic v2**, and **APScheduler**.

---

## Overview

The backend service serves as the core intelligence and storage interface for the Demo Log Management System. It coordinates high-throughput log ingestion, metadata normalization, full-text JSONB search queries, real-time alerting engine evaluation, and automated database partition retention.

```
[ Ingest Sources / Vector ] ──► POST /api/ingest/vector ──► [ Enrichment & Normalization ]
                                                                      │
[ Frontend React SPA ]     ──► REST Endpoints (Auth, Logs, Stats)   │
                                         ▲                           ▼
                                         └── [ asyncpg Pool ] ──► [ PostgreSQL 17 ]
                                                   ▲
[ APScheduler ] ───────────────────────────────────┘
  ├── Alert Engine (Every 60s)
  ├── 7-Day Partition Retention (Hourly)
  ├── Threat Intel Sync (Hourly)
  └── Ingest Metrics Flusher (Every 60s)
```

---

## Features

- ⚡ **High-Throughput Ingestion**: Batch normalization endpoint with bulk database operations via `asyncpg` copy/unroll.
- 🔍 **Dynamic Log Search**: Multi-field querying (IP, user, action, severity, source, time ranges) with GIN JSONB index acceleration.
- 📊 **Real-Time Analytics & Aggregations**: Pre-computed timeline distributions and Top-N widgets (Top IPs, Users, Sources, Event Types).
- 🚨 **Automated Alert Engine**: Background scheduler evaluating sliding-time window threshold rules with automatic incident escalation and notification webhooks.
- 🛡️ **Multi-Tenant RBAC**: JWT Bearer token authentication with tenant-level data isolation (`admin` vs `viewer`).
- 🌐 **GeoIP & rDNS Enrichment**: Offline GeoLite2-City MaxMind integration and asynchronous reverse DNS lookup.
- 🧹 **Automated Retention**: Hourly partitioning maintenance guaranteeing rolling 7-day retention with Dead Letter Queue (DLQ) support.
- 🔒 **Security Hardened**: Non-root container runtime (`appuser`), bcrypt password hashing, and strict CORS policies.

---

## Tech Stack

| Component | Technology | Version / Spec |
|---|---|---|
| **Language** | Python | 3.13+ |
| **Framework** | FastAPI | 0.136+ |
| **Package / Project Manager** | `uv` | Astrall uv |
| **ASGI Server** | Uvicorn (standard) | 0.49+ |
| **Database Driver** | `asyncpg` (Connection Pooling) | 0.30+ |
| **Schema & Validation** | Pydantic v2 / pydantic-settings | 2.13+ |
| **Background Scheduler** | APScheduler (AsyncIO) | 3.11+ |
| **Migrations** | Alembic | 1.18+ |
| **Security & Auth** | `python-jose` (JWT), `bcrypt` | Cryptography-backed |
| **Testing** | `pytest`, `pytest-asyncio`, `httpx` | Automated unit/integration tests |

---

## API Endpoints Reference

Interactive Swagger documentation is available at `/api/docs` and ReDoc at `/api/redoc`.

### Authentication & Tenant RBAC (`/api/auth`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/api/auth/login` | Authenticate with username/password and receive JWT token | No |
| `GET` | `/api/auth/me` | Retrieve profile and assigned role for current user | Bearer Token |
| `POST` | `/api/auth/refresh` | Refresh an active JWT session | Bearer Token |

### Log Ingestion (`/api/ingest`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/api/ingest` | Ingest single or batch log events (External API client) | Bearer Token |
| `POST` | `/api/ingest/vector` | Internal bulk ingestion endpoint optimized for Vector collector | Vector Secret Token |
| `POST` | `/api/ingest/metrics/vector` | Ingest internal Vector collector performance telemetry | Vector Secret Token |

### Log Search & Querying (`/api/logs`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/api/logs` | Search and filter logs with pagination, time window, and search keywords | Bearer Token |
| `GET` | `/api/logs/{id}` | Fetch detailed raw payload and enrichment metadata for single log event | Bearer Token |

### Dashboard Analytics (`/api/stats`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/api/stats/summary` | Global counts (total events, critical alerts, source distribution) | Bearer Token |
| `GET` | `/api/stats/timeline` | Time-series histogram bucketed by minutes/hours | Bearer Token |
| `GET` | `/api/stats/top-sources` | Top log ingestion sources | Bearer Token |
| `GET` | `/api/stats/top-ips` | Top source/destination IP addresses | Bearer Token |
| `GET` | `/api/stats/top-users` | Top active usernames involved in events | Bearer Token |
| `GET` | `/api/stats/top-events` | Top event types breakdown | Bearer Token |
| `GET` | `/api/stats/severity-breakdown` | Event counts grouped by severity level (1–5) | Bearer Token |

### Alert Management (`/api/alerts`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/api/alerts` | List triggered security alert incidents | Bearer Token |
| `POST` | `/api/alerts/{id}/ack` | Acknowledge an active security alert incident | Bearer Token |
| `POST` | `/api/alerts/{id}/resolve` | Mark an alert incident as resolved | Bearer Token |
| `GET` | `/api/alerts/rules` | List all configured detection alert rules | Bearer Token |
| `POST` | `/api/alerts/rules` | Create a new detection rule (threshold/sliding window) | Admin Role |
| `PUT` | `/api/alerts/rules/{id}` | Update existing detection rule parameters | Admin Role |
| `DELETE` | `/api/alerts/rules/{id}` | Delete detection rule | Admin Role |

### System & Administration (`/api/admin`, `/api/health`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/api/health` | Health check endpoint for container probes | No |
| `GET` | `/api/admin/tenants` | List all tenants and log distribution metrics | Admin Role |
| `GET` | `/api/admin/users` | List all system users and permissions | Admin Role |
| `GET` | `/api/admin/system-status` | System resource consumption and queue depth | Admin Role |

---

## Directory Structure

```
backend/
├── app/
│   ├── middleware/       # JWT Auth verification, tenant scoping & RBAC
│   ├── models/           # Pydantic schemas (Ingest, Alert, Auth, Stats)
│   ├── routers/          # Route handlers (auth, logs, stats, alerts, ingest, admin)
│   ├── services/         # Business logic (Alert Engine, Retention, Threat Intel, Metrics)
│   ├── utils/            # Password hashing, GeoIP & rDNS enrichment utilities
│   ├── config.py         # Type-safe configuration settings (pydantic-settings)
│   └── database.py       # asyncpg connection pool initialization and healthcheck
├── alembic/              # Database migration definitions and versions
├── data/                 # GeoLite2-City.mmdb (GeoIP lookup database)
├── main.py               # FastAPI application lifecycle and APScheduler setup
├── Dockerfile            # Multi-stage hardened non-root container image
├── pyproject.toml        # uv / PEP 621 dependencies specification
└── uv.lock               # Deterministic dependency lockfile
```

---

## Key Environment Variables

| Variable | Default Value | Description |
|---|---|---|
| `POSTGRES_HOST` | `localhost` | PostgreSQL database host |
| `POSTGRES_PORT` | `5432` | PostgreSQL database port |
| `POSTGRES_USER` | `log_management` | Database user username |
| `POSTGRES_PASSWORD` | `change_me_in_production` | Database user password |
| `POSTGRES_DB` | `log_management` | Primary database name |
| `SECRET_KEY` | `your-secret-key-min-32-chars` | Cryptographic secret key for signing JWT tokens |
| `VECTOR_TOKEN` | `vector-secret-token` | Shared secret token for Vector HTTP sink authentication |
| `ALLOWED_ORIGINS` | `http://localhost:3000,...` | Comma-separated CORS allowed origin list |
| `GEOIP_DB_PATH` | `data/GeoLite2-City.mmdb` | Path to offline MaxMind GeoIP MMDB database |

---

## Development & Local Testing (Using `uv`)

### 1. Install Dependencies
```bash
cd backend
uv sync
```

### 2. Start Standalone Development Server
```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Run Test Suite
```bash
# Run unit tests from the project root
uv run --project backend pytest ../tests/ -v
```

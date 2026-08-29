# Demo Log Management System

> **SIEM-lite** platform — multi-source log ingestion, centralized normalization, searchable storage, interactive dashboard, real-time alerting, and multi-tenant RBAC.

## Architecture

```
Log Sources → Ingest Layer → Normalize → PostgreSQL → FastAPI API → React Dashboard
```

| Layer | Technology | Purpose |
|---|---|---|
| **Ingest/Collector** | Vector | Edge ingestion (Syslog, HTTP, File batch) |
| **Storage** | PostgreSQL 17 + JSONB + GIN | Partitioned by day, 7-day retention + DLQ |
| **Backend API** | FastAPI (async) | REST endpoints, JWT auth, RBAC, Bulk Insert |
| **Frontend** | React + Recharts | Dashboard, log explorer, alert management |
| **Proxy** | Nginx | TLS termination, reverse proxy |
| **Deployment** | Docker Compose | Single-command appliance mode via Makefile |

## Data Sources (6 supported)

| Source | Protocol | Status |
|---|---|---|
| Firewall/Network | Vector Syslog UDP/TCP :514 | ✅ Live |
| HTTP API | Vector POST :8686 / FastAPI | ✅ Live |
| CrowdStrike | Sample JSON batch files | ✅ Live (batch) |
| AWS CloudTrail | Sample JSON batch files | ✅ Live (batch) |
| Microsoft 365 | Sample JSON batch files | ✅ Live (batch) |
| Microsoft AD/Windows | Sample JSON batch files | ✅ Live (batch) |

## Quick Start (Appliance Mode)

```bash
# 1. Clone and configure
git clone https://github.com/Youngmaidainon/Demo-Log-Management.git
cd Demo-Log-Management
make env

# 2. Start (one command)
make run

# 3. Access
Dashboard:  https://localhost
API Docs:   https://localhost/api/docs
Syslog:     localhost:514 (UDP/TCP)

# 4. Login: admin / admin
```

## Send Sample Data

```bash
# Send sample log data through all ingestion paths
make seed

# Start continuous log traffic simulator
make simulate

# Batch files (copy to vector container)
docker cp samples/aws_cloudtrail.json log_management-vector:/data/ingest/
docker cp samples/crowdstrike.json log_management-vector:/data/ingest/
docker cp samples/m365_audit.json log_management-vector:/data/ingest/
docker cp samples/ad_security_4625.json log_management-vector:/data/ingest/
docker cp samples/api_ingest.json log_management-vector:/data/ingest/
```

## Management Commands (`Makefile` / `run.sh`)

The project provides both `Makefile` and `run.sh` for convenient operations. Run `make help` or `./run.sh` to see available commands:

| Command (Make) | Command (Bash) | Description |
|---|---|---|
| `make help` | `./run.sh` | Show all available commands |
| `make certs` | `./run.sh certs` | Generate self-signed TLS certificates |
| `make env` | `./run.sh env` | Copy `.env.example` to `.env` |
| `make build` | `./run.sh build` | Build all Docker images |
| `make run` | `./run.sh run` | Start all services (build + detached) |
| `make down` | `./run.sh down` | Stop all services |
| `make restart` | `./run.sh restart` | Restart all services |
| `make logs` | `./run.sh logs` | Tail logs from all services |
| `make logs-backend` | `./run.sh logs-backend` | Tail backend logs only |
| `make logs-ingest` | `./run.sh logs-ingest` | Tail ingest logs only |
| `make seed` | `./run.sh seed` | Send sample log data through all ingestion paths |
| `make simulate` | `./run.sh simulate` | Start continuous log traffic simulator |
| `make test` | `./run.sh test` | Run all integration tests |
| `make status` | `./run.sh status` | Show status of all services |
| `make clean` | `./run.sh clean` | Remove all containers, images, volumes, and certs |

## Default Users

| Username | Password | Role | Tenant |
|---|---|---|---|
| admin | admin | Admin | * (all) |
| viewer_a | viewer | Viewer | demoA |
| viewer_b | viewer | Viewer | demoB |

## Features

- ✅ **Multi-source ingestion** — Syslog (UDP/TCP), HTTP JSON, file batch (JSON/CSV)
- ✅ **Centralized normalization** — All logs mapped to a unified schema
- ✅ **Searchable storage** — PostgreSQL + JSONB + GIN indexes, daily partitioning
- ✅ **Interactive dashboard** — Timeline chart, Top-N widgets (IPs, Users, Events)
- ✅ **Real-time alerting** — Configurable rules, background evaluation, webhook/email notifications
- ✅ **Multi-tenant RBAC** — Admin/Viewer roles, JWT authentication, tenant isolation
- ✅ **TLS/HTTPS** — Nginx with TLS 1.2+, self-signed certificates included
- ✅ **7-day retention** — Automatic partition management and cleanup
- ✅ **Docker Compose** — Single-command deployment

## Project Structure

```
├── backend/          # FastAPI backend (Python)
│   ├── app/          # Application modules
│   │   ├── routers/  # API endpoints
│   │   ├── services/ # Business logic
│   │   ├── models/   # Pydantic models
│   │   └── middleware/ # Auth & RBAC
│   └── main.py       # Application entry point
├── frontend/           # React frontend (Vite)
│   └── src/
│       ├── pages/    # Dashboard, Logs, Alerts, Settings
│       └── components/
├── nginx/            # Nginx configurations (Reverse Proxy, TLS)
├── ingest/           # Vector configuration for log collection
├── init/             # Database init scripts (schema, seeds, retention, DLQ)
├── samples/          # Sample log files and ingest scripts
├── tests/            # Test cases
├── docs/             # Documentation
├── docker-compose.yml
├── .env.example
└── Makefile
```

## Documentation

- [Architecture](docs/architecture.md)
- [Appliance Setup](docs/setup_appliance.md)
- [SaaS/Cloud Setup](docs/setup_saas.md)

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login` | Authenticate and get JWT |
| GET | `/api/auth/me` | Current user info |
| POST | `/api/ingest` | Ingest log events (Authenticated) |
| POST | `/api/ingest/vector` | Vector batch ingest (Internal) |
| GET | `/api/logs` | Search logs with filters |
| GET | `/api/stats/summary` | Dashboard summary |
| GET | `/api/stats/timeline` | Timeline data |
| GET | `/api/alerts` | List triggered alerts |
| POST | `/api/alerts/rules` | Create alert rule |
| GET | `/api/health` | Health check |

## License

MIT

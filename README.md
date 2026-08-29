# Demo Log Management System

> **SIEM-lite** platform — multi-source log ingestion, centralized normalization, searchable PostgreSQL JSONB storage, interactive SOC security dashboard, real-time alerting engine, and multi-tenant RBAC.

[![CI Pipeline](https://github.com/Youngmaidainon/Demo-Log-Management/actions/workflows/ci.yml/badge.svg)](https://github.com/Youngmaidainon/Demo-Log-Management/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.13+](https://img.shields.io/badge/Python-3.13+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![React: 19](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Vector](https://img.shields.io/badge/Vector-0.44+-F26E00.svg?logo=datadog&logoColor=white)](https://vector.dev/)
[![PostgreSQL: 17](https://img.shields.io/badge/PostgreSQL-17-336791.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

---

## Architecture

```
[ Log Sources ] ──► [ Vector Ingest Layer ] ──► [ FastAPI API ] ──► [ PostgreSQL 17 ]
  - Syslog (514)          - Normalization            - JWT & RBAC        - JSONB & GIN
  - HTTP JSON (8686)      - Batch Buffer             - Alert Engine      - Daily Partitions
  - Batch Watcher         - Metrics Sinks            - Retention         - DLQ Retention
                                                           │
                                                           ▼
                                                [ React 19 Dashboard ]
                                                  (Reverse Proxy via Nginx)
```

| Layer | Technology | Purpose |
|---|---|---|
| **Edge Ingestion** | [Vector](https://vector.dev/) 0.44+ | Edge collector (Syslog UDP/TCP, HTTP POST, File directory watcher) |
| **Storage & Database** | PostgreSQL 17 + JSONB + GIN | Daily partitioning, 7-day automated retention + Dead Letter Queue (DLQ) |
| **Backend API** | FastAPI (async) + `asyncpg` | High-speed async REST endpoints, RBAC, background alert engine, threat intel |
| **Frontend UI** | React 19 + Vite 8 + Recharts | Dark SOC dashboard, multi-field log explorer, alert manager, RBAC controls |
| **Reverse Proxy** | Nginx 1.27 Alpine | TLS termination (HTTPS), security headers, static asset serving |
| **IaC & Deployment** | Docker Compose / Terraform / Helm | Single-command appliance mode, AWS cloud provisioning, K8s orchestration |

---

## Data Sources (6 Supported Types)

| Source Category | Ingestion Protocol / Method | Supported Formats |
|---|---|---|
| **Firewall / Network** | Vector Syslog UDP/TCP `:514` | RFC 3164, RFC 5424, Raw text (Fortinet, Palo Alto, Cisco) |
| **HTTP Applications** | Vector HTTP `:8686` / FastAPI `:8000` | Single JSON event, JSON array batch |
| **AWS CloudTrail** | Vector Directory Batch Watcher | AWS Audit JSON logs (Console logins, IAM, S3 events) |
| **CrowdStrike Falcon** | Vector Directory Batch Watcher | EDR security incident JSON events |
| **Microsoft 365** | Vector Directory Batch Watcher | M365 Unified Audit Log JSON events |
| **Active Directory / Windows**| Vector Directory Batch Watcher | Windows Security Event Logs (Event ID 4625, 4624, etc.) |

---

## Deployment Options

### Option 1: Docker Compose (Appliance Mode)

The recommended single-command deployment for local evaluation or standalone on-premise appliances.

```bash
# 1. Clone the repository
git clone https://github.com/Youngmaidainon/Demo-Log-Management.git
cd Demo-Log-Management

# 2. Setup environment and spin up appliance (one command)
make all
# Or with Bash script: ./run.sh all

# 3. Access Services:
# Web Dashboard:  https://localhost
# API Docs:       https://localhost/api/docs
# Syslog:         localhost:514 (UDP/TCP)
```

### Option 2: AWS Cloud Appliance via Terraform (IaC)

Automated provisioning of VPC, Subnet, Security Groups, and EC2 Appliance on AWS:

```bash
cd terraform
terraform init
terraform apply -auto-approve
```
*See [terraform/README.md](terraform/README.md) for full configuration variables.*

### Option 3: Kubernetes via Helm Chart (IaC)

Cloud-native multi-replica deployment on Kubernetes clusters with cert-manager TLS:

```bash
helm upgrade --install log-management ./helm \
  --namespace log-management \
  --create-namespace \
  --set ingress.hosts[0].host=logs.yourdomain.com
```
*See [helm/README.md](helm/README.md) for full Helm values specification.*

---

## Default Credentials

| Username | Password | Role | Tenant Isolation Scope |
|---|---|---|---|
| `admin` | `admin` | Admin | Cross-tenant access (`*`) |
| `viewer_a` | `viewer` | Viewer | Isolated to `demoA` |
| `viewer_b` | `viewer` | Viewer | Isolated to `demoB` |

---

## Generating Sample Data

```bash
# 1. Send automated sample logs through all ingestion pathways
make seed

# 2. Start a continuous live log traffic simulator
make simulate

# 3. Ingest sample files manually via Vector container
docker cp samples/aws_cloudtrail.json log_management-vector:/data/ingest/
docker cp samples/crowdstrike.json log_management-vector:/data/ingest/
docker cp samples/m365_audit.json log_management-vector:/data/ingest/
docker cp samples/ad_security_4625.json log_management-vector:/data/ingest/
```

---

## Management Commands (`Makefile` / `run.sh`)

Both `Makefile` and `run.sh` provide unified management workflows:

| Make Command | Bash Command | Description |
|---|---|---|
| `make` / `make all` | `./run.sh all` | **All-in-one setup**: generates TLS certs, builds images, starts all containers |
| `make help` | `./run.sh help` | Display available commands |
| `make env` | `./run.sh env` | Initialize `.env` from template |
| `make certs` | `./run.sh certs` | Generate self-signed TLS certificates for HTTPS |
| `make build` | `./run.sh build` | Build Docker images for all services |
| `make run` | `./run.sh run` | Start all services in detached mode |
| `make down` | `./run.sh down` | Stop all services |
| `make restart` | `./run.sh restart` | Restart all services |
| `make logs` | `./run.sh logs` | Tail real-time logs from all services |
| `make status` | `./run.sh status` | Show container status and healthchecks |
| `make seed` | `./run.sh seed` | Ingest test logs across all pathways |
| `make test` | `./run.sh test` | Run automated backend unit tests using `uv` |
| `make clean` | `./run.sh clean` | Remove all containers, images, volumes, and certs |

---

## Project Structure

```
Demo-Log-Management/
├── backend/                  # FastAPI asynchronous backend application
│   ├── app/
│   │   ├── middleware/       # JWT Auth & Multi-tenant RBAC enforcement
│   │   ├── models/           # Pydantic schemas (Ingest, Alert, Auth, Stats)
│   │   ├── routers/          # API route handlers (auth, logs, stats, alerts, ingest, admin)
│   │   ├── services/         # Alert engine, retention manager, threat intel & metrics
│   │   ├── utils/            # GeoIP lookup, rDNS resolver, password hasher
│   │   ├── config.py         # Type-safe settings (pydantic-settings)
│   │   └── database.py       # asyncpg connection pool
│   ├── alembic/              # Database migration schemas
│   ├── data/                 # GeoIP mmdb database
│   ├── Dockerfile            # Hardened non-root Python 3.13 image
│   └── pyproject.toml        # Dependencies managed via uv
├── frontend/                 # React 19 + Vite 8 Single Page Application
│   ├── src/
│   │   ├── components/       # Layout, IngestionHealthPanel, reusable widgets
│   │   ├── context/          # AuthContext & tenant state
│   │   ├── pages/            # Dashboard, LogExplorer, Alerts, Settings, Login
│   │   └── index.css         # Dark theme SOC design system tokens
│   ├── Dockerfile            # Multi-stage build (Node 22 -> Nginx 1.27 Alpine)
│   └── package.json          # React 19, Recharts 3, Vite 8
├── ingest/                   # Edge ingestion collector
│   └── vector/vector.toml    # Vector configuration (Syslog, HTTP, File batch)
├── init/                     # PostgreSQL database init scripts (partitions, seeds, DLQ)
├── nginx/                    # Nginx reverse proxy configuration & TLS settings
├── samples/                  # Sample security logs & simulation scripts
├── tests/                    # Backend unit & integration test suite (pytest + uv)
├── terraform/                # AWS Cloud Appliance Infrastructure as Code (IaC)
├── helm/                     # Kubernetes Helm Chart for cloud-native deployment
├── docs/                     # Architecture & setup documentation
├── .github/workflows/ci.yml  # Automated GitHub Actions CI pipeline
├── docker-compose.yml        # Multi-container orchestration definition
├── Makefile                  # CLI operation automation
└── run.sh                    # Pure bash CLI operations runner
```

---

## Testing & CI/CD

Automated testing runs on every push and pull request via GitHub Actions:
- **Linting**: ESLint flat configuration for Frontend.
- **Unit Tests**: Pytest test suite executed via `uv` covering alerting engine logic, tenant isolation, and normalization utilities.

Run tests locally:
```bash
make test
# Or directly: uv run --project backend pytest tests/ -v
```

---

## API Endpoints Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/login` | Authenticate and obtain JWT Bearer token |
| `GET` | `/api/auth/me` | Current user profile and tenant scope |
| `POST` | `/api/ingest` | Ingest log events (External authenticated clients) |
| `POST` | `/api/ingest/vector` | Internal bulk ingest endpoint for Vector collector |
| `GET` | `/api/logs` | Search and filter logs with pagination |
| `GET` | `/api/logs/{id}` | Retrieve individual log event payload and metadata |
| `GET` | `/api/stats/summary` | Real-time global dashboard summary counts |
| `GET` | `/api/stats/timeline` | Time-series log volume histogram |
| `GET` | `/api/stats/top-sources` | Top log ingestion sources breakdown |
| `GET` | `/api/stats/top-ips` | Top source and destination IP addresses |
| `GET` | `/api/stats/top-users` | Top active usernames involved in events |
| `GET` | `/api/alerts` | List triggered security alerts |
| `POST` | `/api/alerts/rules` | Create custom alert rule (threshold / sliding window) |
| `GET` | `/api/health` | Service health status |

---

## Documentation

- 📐 [System Architecture Documentation](docs/architecture.md)
- 🖥️ [Appliance Setup Guide](docs/setup_appliance.md)
- ☁️ [SaaS / Cloud Setup Guide](docs/setup_saas.md)
- ☸️ [Kubernetes Helm Chart Guide](helm/README.md)
- 🏗️ [AWS Terraform Deployment Guide](terraform/README.md)
- ⚙️ [Backend API Guide](backend/README.md)
- 💻 [Frontend SPA Guide](frontend/README.md)
- 📥 [Vector Ingestion Guide](ingest/README.md)

---

## License

This project is licensed under the [MIT License](LICENSE).

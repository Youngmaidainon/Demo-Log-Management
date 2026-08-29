# System Architecture — Demo Log Management System

---

## 1. System Overview

This system is a **SIEM-lite** platform that collects logs from multiple sources, normalizes them into a centralized schema, stores them in a database, and provides dashboards, alerting, and multi-tenant RBAC.

The primary data flow is:

```
Log Sources → Ingest Layer → Normalize → Storage → API → UI
```

---

## 2. Layers and Responsibilities

### Layer 1 — Log Sources

The system must support six log sources, grouped by transmission method:

| Group              | Sources                                      | Protocol                  |
| ------------------ | -------------------------------------------- | ------------------------- |
| **Real-time Push** | Firewall, Network Router                     | Syslog UDP/TCP 514        |
| **HTTP Push**      | Custom Application, CrowdStrike Simulator    | HTTP POST JSON            |
| **File Batch**     | AWS CloudTrail, M365 Audit, AD/Windows Event | File Upload / Script Poll |

---

### Layer 2 — Ingest & Normalize Layer

A hybrid ingestion architecture using **Vector** as the front-line collector and **FastAPI** for normalization.

**Vector's Responsibilities:**
* Receive Syslog via UDP/TCP port 514
* Receive HTTP POST JSON on port 8686
* Watch for batch files (JSON) in `/data/ingest/`
* Perform light parsing (extract timestamp, add tags) and forward batched JSON to FastAPI `/api/ingest/vector`

**FastAPI / Python Responsibilities:**
* Map source-specific fields into the central schema
* Populate missing fields (tenant, severity)
* Perform GeoIP/RDNS/ThreatIntel enrichment
* Execute **Optimistic Bulk Inserts** into PostgreSQL with `event_hash`-based idempotency
* Fallback to a **Dead-Letter Queue (DLQ)** for malformed records to prevent partial batch drops and ensure zero semantic loss

---

### Layer 3 — Storage Layer

Stores normalized events and maintains indexes for fast searching.

**Primary Responsibilities:**

* Store events in JSONB format
* Create GIN indexes on key fields (`tenant`, `source`, `@timestamp`, `event_type`, `src_ip`, `user`)
* Maintain partitioning or retention policies for at least **7 days**
* Support multi-field filtering from API queries

---

### Layer 4 — Backend API Layer

Acts as the central communication layer for Frontend and external integrations.

**Core Endpoints:**

| Category  | Endpoint              | Description                             |
| --------- | --------------------- | --------------------------------------- |
| Ingest    | `POST /ingest`        | Receive log JSON from HTTP sources      |
| Query     | `GET /logs`           | Search logs with filters and pagination |
| Dashboard | `GET /stats/summary`  | Top IPs, Top Users, Event Type counts   |
| Dashboard | `GET /stats/timeline` | Event counts over time                  |
| Alert     | `GET /alerts`         | Retrieve triggered alerts               |
| Alert     | `POST /alerts/rules`  | Create alert rules                      |
| Auth      | `POST /auth/login`    | Obtain JWT token                        |
| Auth      | `GET /auth/me`        | Retrieve current user information       |

---

### Layer 5 — Alert Engine

Runs as a **background job** (e.g., utilizing `APScheduler`, `Celery`, or native Python `asyncio` tasks) that continuously evaluates alert conditions.

**Primary Responsibilities:**

* Execute periodic checks (e.g., every 1 minute) against configured rules
* Example rule: `login_failed > 5 times from the same IP within 5 minutes`
* When triggered → store alert in the database and send Webhook/Email notifications
* Display alerts in the UI with `read/unread` status

---

### Layer 6 — Auth & Multi-Tenant Layer

Works alongside the API Layer and Storage Layer.

**Primary Responsibilities:**

* Issue JWT tokens after successful authentication
* Require `Authorization: Bearer <token>` on all requests
* JWT payload contains `user_id`, `role`, and `tenant`
* **Admin** → can view and manage logs across all tenants
* **Viewer** → can only access logs belonging to their tenant
* Backend automatically enforces `WHERE tenant = jwt.tenant` filtering for Viewer users
* **Tenant Provisioning:** Schemas must be explicitly provisioned via `POST /api/admin/tenants`. Auto-creation during ingestion is disabled to prevent malicious or typo-driven schema sprawl, keeping infrastructure creation an auditable, admin-gated action.

---

### Layer 7 — Frontend / Dashboard Layer

Single Page Application used by end users.

**Main Pages:**

* **Login Page** — Accept credentials and store JWT in localStorage
* **Dashboard** — Timeline chart, Top-N widgets, Filter bar (tenant/source/time)
* **Log Explorer** — Log table with search, pagination, and filtering
* **Alert Page** — Triggered alerts with status badges
* **Settings** (Admin) — User management and alert rule administration

---

### Layer 8 — Reverse Proxy / Entry Point

Serves as the single entry point for the entire system.

**Primary Responsibilities:**

* Receive all HTTPS traffic (port 443) and terminate TLS
* Route `/api/*` → Backend
* Route `/*` → Frontend static files
* Receive Syslog traffic on port 514 (TCP/UDP) separately from HTTP traffic

---

## 3. Data Flow

### 3.1 Unified Edge Ingestion Flow

```
Firewall / App / Batch Files
    │
    │ Syslog (514) / HTTP (8686) / File Tail
    ▼
Vector Collector (light parse + tagging)
    │
    │ Batched JSON (HTTP Sink)
    ▼
FastAPI /api/ingest/vector (normalize & enrich)
    │
    │ Optimistic Bulk Insert (ON CONFLICT DO NOTHING)
    ├── [Success] ──> PostgreSQL (tenant logs table)
    │
    └── [Failure] ──> Row-by-Row Retry
                           ├── [Valid] ──> PostgreSQL (tenant logs table)
                           └── [Invalid] ──> PostgreSQL (public.logs_dlq)
```

### 3.4 Dashboard Query Flow

```
Browser (React)
    │
    │ GET /stats/summary?tenant=X&from=...
    ▼
Nginx → FastAPI
    │
    │ Query PostgreSQL with tenant filtering
    ▼
Response JSON → Render Chart
```

---

## 4. Deployment Architecture

### 4.1 Appliance Mode (Docker Compose)

```
┌─────────────────── Docker Compose (Single VM) ───────────────────┐
│                                                                    │
│   [nginx]  ←── HTTPS :443 / Syslog :514                          │
│      │                                                             │
│      ├──→ [frontend]   React static (served by nginx)            │
│      └──→ [backend]    FastAPI :8000                              │
│               │                                                    │
│               ├──→ [postgres]  PostgreSQL :5432                   │
│               └──→ [ingest]    Vector / Custom :514               │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

**Minimum Specification:** Ubuntu 22.04+, 4 vCPU, 8 GB RAM, 40 GB Disk

### 4.2 SaaS Mode (Cloud VM)

```
Internet
    │
    ▼
Cloud VM (Public IP + Domain)
    │
Nginx (HTTPS :443, TLS certificate)
    │
    ├── Frontend (React build)
    └── Backend (FastAPI)
             │
        PostgreSQL (internal)
```

---

## 5. Security Design

| Area            | Control                                                  |
| --------------- | -------------------------------------------------------- |
| Entry Point     | TLS 1.2+ on Nginx, HTTP → HTTPS redirect                 |
| API Security    | Rate limiting on Nginx/FastAPI to prevent abuse (e.g., brute-force on `/auth/login` and ingestion limits) |
| Authentication  | JWT (HS256), 8-hour expiration                           |
| Authorization   | Role-check middleware on all endpoints                   |
| Multi-Tenant    | `tenant` claim in JWT, enforced filtering on all queries |
| Database        | No public database exposure. Schema changes managed via Alembic (`uv run alembic upgrade head`) |
| Secrets         | Stored in `.env`, never committed to Git                 |
| Ingest Endpoint | Requires JWT or API Key, fully isolated inside Docker network (not exposed to host) |
| Port Exposure   | Only Nginx (80/443) is exposed to the host. Backend API and Vector ports are internal only |

---

## 6. Normalized Event Schema

The system uses a strictly typed JSON schema for all ingested events.

```json
{
  "@timestamp":    "RFC3339",
  "tenant":        "string",
  "source":        "firewall|crowdstrike|aws|m365|ad|api|network",
  "vendor":        "string",
  "product":       "string",
  "event_type":    "string",
  "event_subtype": "string",
  "severity":      "0–10 (int)",
  "action":        "allow|deny|create|delete|login|logout|alert",
  "src_ip":        "string",
  "src_port":      "int",
  "dst_ip":        "string",
  "dst_port":      "int",
  "protocol":      "string",
  "user":          "string",
  "host":          "string",
  "process":       "string",
  "url":           "string",
  "http_method":   "string",
  "status_code":   "int",
  "rule_name":     "string",
  "rule_id":       "string",
  "cloud":         { "account_id": "string", "region": "string", "service": "string" },
  "raw":           "object — original payload, unchanged",
  "_tags":         ["array of strings"]
}
```

---

## 7. Mermaid Architecture Diagram

```mermaid
flowchart TD
    subgraph CICD["🚀 CI/CD (Nice-to-have)"]
        GH["GitHub Actions\nBuild - Test - Deploy"]
    end

    DC["🐳 Docker Compose\nnginx - backend - frontend\npostgres - vector"]
    BROWSER["🌐 Browser / External Client"]

    GH -- "Deploy" --> DC

    subgraph SOURCES["🌐 Log Sources"]
        S1["Syslog\nUDP/TCP :514"]
        S2["HTTP POST\n/ingest"]
        S3["File Batch\nJSON"]
    end

    subgraph INGEST["⚙️ Ingest Layer"]
        V["Vector Collector\n(Port 514, 8686, File Watcher)"]
        I2["FastAPI /api/ingest/vector"]
        NORM["🔄 Normalize → Central Schema"]
        ENRICH["🔍 Enrichment\nGeoIP - ThreatIntel"]
        DLQ_ROUTER{"Insert Valid?"}
    end

    S1 --> V
    S2 --> V
    S3 --> V

    V -- "Batched JSON" --> I2
    I2 --> NORM
    NORM --> ENRICH
    ENRICH --> DLQ_ROUTER

### 3.5 Threat Intelligence Enrichment

Threat Intelligence enrichment was chosen to fetch compromised IP blocklists (e.g., EmergingThreats) because it provides immediate security relevance for a SIEM, directly addressing the detection of malicious actors, unlike basic GeoIP or reverse DNS.

    subgraph DB["🗄️ PostgreSQL 16"]
        PG["Table: logs\nJSONB + GIN Index\nsrc_ip - user - event_type - tenant"]
        PART["Partition by @timestamp\nRetention: DELETE > 7 days"]
        DLQ["Table: logs_dlq\nRaw Payload Preservation"]
    end

    DLQ_ROUTER -- "Yes (Bulk)" --> PG
    DLQ_ROUTER -- "No (Type Mismatch)" --> DLQ
    PG --> PART

    NGINX["🔒 Nginx\nTLS Termination"]

    BROWSER -- "HTTPS" --> NGINX
    DC -. "orchestrates" .-> NGINX

    subgraph FRONTEND["🖥️ React Frontend"]
        UI["Dashboard - Alert UI\nTimeline - TopN - Filter"]
    end

    subgraph BACKEND["🔧 FastAPI Backend"]
        API["REST API\n/search /alerts /dashboard"]
        ALERT["Alert Engine\nSQL Window Query"]
        AUTH["JWT Auth\nRBAC Middleware\nTenant Isolation"]
        WEBHOOK["Webhook / Email\nExternal Notification"]
    end

    NGINX -- "/ →" --> UI
    NGINX -- "/api →" --> API

    PG --> API
    PG --> ALERT
    API --> AUTH
    ALERT --> WEBHOOK
```

---

## 8. Tech Stack

```
| Layer | Choice | Notes |
|---|---|---|
| **Ingest/Collector** | Vector | Syslog + HTTP + File batch → normalize → forward |
| **Storage** | PostgreSQL + JSONB + GIN | Central log table; partitioned by day |
| **Backend API** | FastAPI (Python, async) | Ingest, search, auth, RBAC endpoints |
| **Frontend** | React + Chart library | Top N, Timeline, multi-tenant filter views |
| **Appliance** | Docker Compose | Ubuntu 22.04+, 4 vCPU, 8 GB RAM, 40 GB Disk — ports 80/443/514 |
| **SaaS** | Cloud VM/Container | Public HTTPS URL required |
<!-- Include rationale for technology selection (for architecture.md and demo usage) -->
```

---

## 9. System Observability (Self-Monitoring)

While this system collects logs from external sources, it must also monitor its own health and performance:

* **Application Logging:** Vector, FastAPI backend, and Ingest services log to `stdout`/`stderr`, which are captured by Docker's default JSON-file logging driver.
* **Metrics:** FastAPI and Vector expose `/metrics` endpoints for Prometheus scraping to monitor ingestion rates, queue depths, and API latency.
* **Healthchecks:** Docker Compose specifies `healthcheck` configurations for PostgreSQL (using `pg_isready`) and FastAPI (using a `/health` endpoint) to ensure proper container startup sequencing.

---

## 10. Backup & Disaster Recovery

* **Database Backups:** Use `pg_dump` via a scheduled cron job to export the PostgreSQL data. In Appliance mode, backups should be written to a mounted host volume.
* **Configuration:** Vector configurations, Nginx configurations, and Docker Compose files are version-controlled in Git.
* **Disaster Recovery:** Recovery involves pulling the repository, spinning up the Docker Compose stack, and restoring the `pg_dump` SQL file.

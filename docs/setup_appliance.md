# Appliance Mode — Setup Guide

## Prerequisites

- **OS:** Ubuntu 22.04+ (or any Linux/macOS/Windows with Docker)
- **Hardware:** 4 vCPU, 8 GB RAM, 40 GB Disk
- **Software:**
  - Docker Engine 24+
  - Docker Compose v2+
  - Git
  - (Optional) `make` for convenience commands

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/Youngmaidainon/Demo-Log-Management.git
cd Demo-Log-Management

# 2. Create environment file
make env
# Edit .env to change default passwords and JWT secret

# 3. Start all services
make run

# 4. Verify all services are running
make status
```

## What Gets Deployed

| Service    | Container Name      | Port(s)          | Description                      |
|------------|---------------------|------------------|----------------------------------|
| PostgreSQL | log_management-postgres    | 5432             | Database (internal)              |
| Backend    | log_management-backend     | 8000             | FastAPI API server               |
| Vector     | log_management-vector      | 514, 8686        | Ingestion (Syslog/HTTP/Batch)    |
| Frontend   | log_management-frontend    | 80 (internal)    | React SPA                        |
| Nginx      | log_management-nginx       | 80, 443          | Reverse proxy + TLS termination  |

## Access Points

| Service     | URL / Address                    |
|-------------|----------------------------------|
| Dashboard   | `https://localhost`              |
| API Docs    | `https://localhost/api/docs`     |
| Syslog      | `localhost:514` (UDP/TCP)        |

## Default Credentials

| Username   | Password | Role   | Tenant  |
|------------|----------|--------|---------|
| admin      | admin    | Admin  | * (all) |
| viewer_a   | viewer   | Viewer | demoA   |
| viewer_b   | viewer   | Viewer | demoB   |

> ⚠️ **Change default passwords immediately in production!**

## Send Sample Data

```bash
# Send syslog messages
make seed

# Alternatively, run individual scripts:
bash samples/send_syslog.sh
uv run python samples/post_logs.py

# Copy batch files for file watcher
docker cp samples/aws_cloudtrail.json log_management-vector:/data/ingest/
docker cp samples/m365_audit.json log_management-vector:/data/ingest/
docker cp samples/ad_security_4625.json log_management-vector:/data/ingest/
docker cp samples/crowdstrike.json log_management-vector:/data/ingest/
docker cp samples/api_ingest.json log_management-vector:/data/ingest/
```

## Useful Commands

```bash
# View all logs
make logs

# View backend logs only
make logs-backend

# Restart all services
make restart

# Stop everything
make down

# Stop and remove all data (clean slate)
make clean
```

## TLS Certificates

Self-signed certificates are generated automatically during the nginx container build. For production, mount your own certificates:

```yaml
# In docker-compose.yml, update the nginx volumes:
volumes:
  - /path/to/your/cert.crt:/etc/nginx/certs/server.crt:ro
  - /path/to/your/key.key:/etc/nginx/certs/server.key:ro
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 514 already in use | Stop local syslog: `sudo systemctl stop rsyslog` |
| Database not ready | Wait 10-15 seconds for PostgreSQL to initialize |
| Cannot access HTTPS | Accept self-signed certificate in browser |
| Backend crashes | Check logs: `docker compose logs backend` |

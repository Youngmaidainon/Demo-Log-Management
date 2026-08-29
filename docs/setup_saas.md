# SaaS / Cloud Mode — Setup Guide

## Overview

Deploying the Log Management System in SaaS mode exposes the platform over the Internet with valid TLS (HTTPS) for multi-tenant access and external log ingestion.

This guide provides two deployment options:
1. **Option 1 (Recommended / 100% Free):** Cloudflare Tunnel (Quick Tunnel or Named Tunnel) — Zero cost, automatic HTTPS certificate, no port forwarding or cloud VM required.
2. **Option 2:** Cloud Virtual Machine (Oracle Cloud Always Free / GCP / AWS) with Let's Encrypt.

---

## Option 1: Fast & Free SaaS Deployment via Cloudflare Tunnel

Use Cloudflare Tunnel to expose your local or VM appliance to a public HTTPS URL with automatic valid TLS certificates.

### Prerequisites
- Docker Engine & Docker Compose
- `cloudflared` CLI installed:
  - **Linux / macOS:** `brew install cloudflared` or `sudo apt-get install cloudflared`
  - **Windows (PowerShell):** `winget install --id Cloudflare.cloudflared` or download from [Cloudflare Releases](https://github.com/cloudflare/cloudflared/releases)

### Step 1: Start the Appliance Stack
```bash
# 1. Prepare environment and certificates
make env
make certs

# 2. Start all services
make run
```

### Step 2: Launch Quick Tunnel (Instant Public HTTPS URL)
Run `cloudflared` to route public HTTPS traffic to the local Nginx reverse proxy:

```bash
cloudflared tunnel --url https://localhost:443 --no-tls-verify
```

`cloudflared` outputs an instant public URL:
```text
+--------------------------------------------------------------------------------------------+
|  Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):  |
|  https://xxxx-xxxx-xxxx.trycloudflare.com                                                  |
+--------------------------------------------------------------------------------------------+
```

### Step 3: Access SaaS Dashboard & APIs
- **Web Dashboard:** `https://xxxx-xxxx-xxxx.trycloudflare.com`
- **API Docs (Swagger):** `https://xxxx-xxxx-xxxx.trycloudflare.com/api/docs`
- **Remote Ingestion (HTTPS):** `POST https://xxxx-xxxx-xxxx.trycloudflare.com/api/ingest`

---

## Option 2: Cloud Virtual Machine (Oracle / GCP / AWS)

For permanent 24/7 cloud hosting on Ubuntu 22.04+:

### 1. Host Requirements
- Minimum: 4 vCPU, 8 GB RAM, 40 GB SSD (e.g. Oracle Cloud Always Free `VM.Standard.A1.Flex`)
- A registered domain name pointing to the VM public IP.

### 2. TLS Certificates (Let's Encrypt)
```bash
sudo certbot certonly --standalone -d logs.yourdomain.com
```

Mount certificates in `docker-compose.yml`:
```yaml
nginx:
  volumes:
    - /etc/letsencrypt/live/logs.yourdomain.com/fullchain.pem:/etc/nginx/certs/server.crt:ro
    - /etc/letsencrypt/live/logs.yourdomain.com/privkey.pem:/etc/nginx/certs/server.key:ro
```

### 3. Start System
```bash
make run
```

---

## Security Hardening (SaaS Mode)

### 1. Ingestion Security
- **HTTPS API Ingest:** External sources send JSON logs to `POST /api/ingest` with `Authorization: Bearer <JWT>` or ingest API key.
- **Syslog (Port 514):** In SaaS mode, restrict Syslog UDP/TCP port 514 access to trusted source IPs using firewall rules (UFW / Cloud Security Groups).

### 2. Tenant Isolation
- Each tenant is partitioned and filtered in database queries.
- `Viewer` users are strictly scoped to their tenant ID (`demoA`, `demoB`).
- `Admin` accounts require strong passwords defined in `.env`.

---

## Useful Commands

| Action | Command |
|---|---|
| View real-time logs | `make logs` |
| View backend logs | `make logs-backend` |
| Seed sample logs | `make seed` |
| Run test suite | `make test` |
| Stop stack | `make down` |


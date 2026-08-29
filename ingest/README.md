# Ingest Layer — Vector Collector

> High-performance edge log collection and ingestion agent powered by **Vector** (Timber.io).

---

## Overview

Vector acts as the unified frontline collector for the Demo Log Management System. It listens for real-time network logs, accepts HTTP POST payloads, watches batch file directories, and securely streams batched data to the FastAPI normalization pipeline.

```
[ External Log Sources ]
       │
       ├── Syslog UDP/TCP :514 ────────► [ vector.sources.syslog_in ]
       ├── HTTP POST JSON :8686 ───────► [ vector.sources.http_in ]
       └── Batch Files (/data/ingest) ─► [ vector.sources.file_batch ]
                                                   │
                                                   ▼
                                     [ vector.transforms.light_parse ]
                                                   │
                                                   ▼
                                       [ vector.sinks.fastapi ]
                                                   │
                                                   ▼
                                        POST /api/ingest/vector
                                      (FastAPI Backend Pipeline)
```

---

## Ingest Channels & Ports

| Channel | Protocol / Port | Format | Use Case |
|---|---|---|---|
| **Syslog** | UDP & TCP `514` | RFC 3164 / RFC 5424 / Raw text | Firewalls (Fortinet, Palo Alto), Routers (Cisco) |
| **HTTP Ingest** | TCP `8686` | JSON / NDJSON | Applications, Microservices, Custom Agents |
| **File Batch** | Directory `/data/ingest/` | `.json`, `.ndjson`, `.log` | CloudTrail, CrowdStrike, M365, Windows Event exports |

---

## Testing Ingestion Channels

### 1. Test Syslog (UDP / TCP 514)
```bash
# Send UDP Syslog
echo '<134>1 2026-08-30T00:00:00Z firewall01 app - - [tenant="demoA"] ACCEPT src_ip=192.168.1.50 dst_ip=8.8.8.8 dst_port=443' | nc -u -w1 localhost 514

# Or using the helper script
bash samples/send_syslog.sh
```

### 2. Test HTTP Endpoint (Port 8686)
```bash
curl -X POST http://localhost:8686 \
  -H "Content-Type: application/json" \
  -d '[
    {
      "tenant": "demoA",
      "source": "api",
      "vendor": "custom_app",
      "event_type": "user_login",
      "severity": 3,
      "user": "alice",
      "src_ip": "10.0.0.15"
    }
  ]'
```

### 3. Test File Batch Watcher
```bash
# Copy sample JSON batch files into the Vector volume
docker cp samples/aws_cloudtrail.json log_management-vector:/data/ingest/
docker cp samples/crowdstrike.json log_management-vector:/data/ingest/
docker cp samples/m365_audit.json log_management-vector:/data/ingest/
docker cp samples/ad_security_4625.json log_management-vector:/data/ingest/
```

---

## Configuration (`vector/vector.toml`)

- **Buffer & Batching**: Batches up to 100 events or flushes every 5 seconds to reduce HTTP overhead.
- **Authentication**: Includes `Authorization: Bearer ${VECTOR_TOKEN}` in HTTP sink requests to authenticate with the backend API.
- **Health Telemetry**: Sinks internal Vector performance metrics to `/api/ingest/metrics/vector` periodically.

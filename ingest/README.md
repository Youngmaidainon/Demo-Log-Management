# Ingest Layer — Vector Collector

> High-performance edge log collection, parsing, and streaming pipeline powered by **Vector** (Datadog/Timber.io).

---

## Overview

Vector acts as the edge ingestion gateway for the Demo Log Management System. It simultaneously listens on standard network protocols, accepts application HTTP payloads, monitors batch file directories, enriches event metadata with Vector Remap Language (VRL), and streams batched arrays of logs to the FastAPI ingestion service.

```
[ External Log Sources ]
       │
       ├── Syslog UDP :514 ──────────► [ vector.sources.syslog_udp_input ]
       ├── Syslog TCP :514 ──────────► [ vector.sources.syslog_tcp_input ]
       ├── HTTP POST JSON :8686 ─────► [ vector.sources.http_input ]
       └── File Watcher (/data/ingest) ► [ vector.sources.file_input ]
                                                      │
                                                      ▼
                                       [ vector.transforms.light_parse ]
                                         (VRL JSON Parsing & Normalization)
                                                      │
                                                      ▼
                                         [ vector.sinks.fastapi_sink ]
                                           (Batched HTTP POST with Token)
                                                      │
                                                      ▼
                                           POST /api/ingest/vector
                                         (FastAPI Backend Pipeline)
```

---

## Supported Ingest Channels & Protocols

| Channel | Protocol & Port | Supported Payload Formats | Typical Use Cases |
|---|---|---|---|
| **Syslog (UDP)** | UDP `514` | RFC 3164 / RFC 5424 / Raw text | Firewalls (Fortinet, Palo Alto), Switches & Routers (Cisco) |
| **Syslog (TCP)** | TCP `514` | RFC 3164 / RFC 5424 / Raw text | Reliable appliance log delivery |
| **HTTP API** | TCP `8686` | JSON / NDJSON / JSON Arrays | Custom Microservices, Webhooks, Cloud Functions |
| **File Batch Watcher** | Local Directory `/data/ingest/` | `.json`, `.ndjson`, `.log` | CloudTrail dumps, CrowdStrike exports, M365 audit logs |

---

## Vector Configuration (`ingest/vector/vector.toml`)

### 1. Transforms (VRL)
- **JSON Parsing**: Attempts automatic JSON extraction for raw string inputs.
- **Timestamp Standardization**: Preserves original event `@timestamp` or defaults to current UTC time.
- **Tagging**: Adds source tagging for trace isolation.

### 2. Sinks & Buffering
- **Batching**: Flushes batches up to `100` events or every `5` seconds to minimize network connection overhead.
- **Authentication**: Injects `X-Vector-Token: ${VECTOR_TOKEN}` header to authenticate requests with the backend.
- **Telemetry Sinks**: Streams internal Vector performance metrics (`internal_metrics`) to `/api/ingest/metrics/vector` for dashboard observability.

---

## Testing & Verification

### 1. Test Syslog (UDP / TCP 514)
```bash
# Send UDP Syslog test event
echo '<134>1 2026-08-30T00:00:00Z firewall01 app - - [tenant="demoA"] ACCEPT src_ip=192.168.1.50 dst_ip=8.8.8.8 dst_port=443' | nc -u -w1 localhost 514

# Or run the included test script
bash samples/send_syslog.sh
```

### 2. Test HTTP Server (Port 8686)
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
      "src_ip": "10.0.0.15",
      "message": "User login success"
    }
  ]'
```

### 3. Test File Batch Watcher
Copy sample security logs directly into the running Vector container's ingest directory:
```bash
# AWS CloudTrail
docker cp samples/aws_cloudtrail.json log_management-vector:/data/ingest/

# CrowdStrike Falcon EDR
docker cp samples/crowdstrike.json log_management-vector:/data/ingest/

# Microsoft 365 Audit Logs
docker cp samples/m365_audit.json log_management-vector:/data/ingest/

# Windows Active Directory Event 4625 (Failed Logon)
docker cp samples/ad_security_4625.json log_management-vector:/data/ingest/
```

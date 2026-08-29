# Demo Log Management — Kubernetes Helm Chart (IaC)

> Production-ready Kubernetes Helm chart for deploying the **Demo Log Management SIEM-lite System**.

---

## Architecture Overview

In a Kubernetes environment, the system is deployed as cloud-native microservices:

```
[ Ingress Controller (Nginx + TLS) ]
         │
         ├─── /api/* ──► [ Backend Service :8000 ] ──► [ PostgreSQL ]
         │                     (FastAPI Replicas)
         │
         └─── /* ─────► [ Frontend Service :80 ]
                               (React SPA Replicas)
```

- **Backend Deployment**: Stateless FastAPI pods running as non-root user (`UID 10001`), with liveness & readiness probes and configurable horizontal replicas.
- **Frontend Deployment**: High-performance Nginx Alpine web server serving compiled React 19 SPA assets.
- **Ingress with TLS**: Automatic SSL/TLS certificate provisioning and termination via `cert-manager` Let's Encrypt cluster issuer.
- **PostgreSQL Database**: Configurable integrated PostgreSQL chart or external cloud database (AWS RDS, GCP Cloud SQL).

---

## Prerequisites

- Kubernetes cluster `v1.24+`
- Helm `v3.8.0+`
- Ingress Controller installed (e.g. `ingress-nginx`)
- Optional: `cert-manager` for automated TLS certificate management

---

## Quick Start

### 1. Install or Upgrade the Chart

```bash
# Add namespace and install chart
helm upgrade --install log-management ./helm \
  --namespace log-management \
  --create-namespace \
  --set ingress.hosts[0].host=logs.yourdomain.com \
  --set ingress.tls[0].hosts[0]=logs.yourdomain.com \
  --set ingress.tls[0].secretName=log-management-tls
```

### 2. Custom Values Deployment

Create a custom values file `custom-values.yaml`:

```yaml
replicaCount:
  backend: 3
  frontend: 2

image:
  backend:
    repository: your-registry.com/log-management-backend
    tag: v1.0.0
  frontend:
    repository: your-registry.com/log-management-frontend
    tag: v1.0.0

ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/proxy-body-size: "50m"
  hosts:
    - host: logs.yourcompany.internal
      paths:
        - path: /api
          pathType: Prefix
          service: backend
        - path: /
          pathType: Prefix
          service: frontend
  tls:
    - secretName: logs-tls-cert
      hosts:
        - logs.yourcompany.internal

resources:
  backend:
    limits:
      cpu: 2000m
      memory: 2Gi
    requests:
      cpu: 500m
      memory: 512Mi
```

Deploy with custom values:

```bash
helm upgrade --install log-management ./helm -f custom-values.yaml -n log-management --create-namespace
```

---

## Configuration Reference

| Parameter | Description | Default |
|---|---|---|
| `global.environment` | Global environment label | `production` |
| `replicaCount.backend` | Number of backend FastAPI pods | `2` |
| `replicaCount.frontend` | Number of frontend React pods | `2` |
| `replicaCount.vector` | Number of Vector collector pods | `2` |
| `image.backend.repository` | Backend container image repository | `demo-log-management-backend` |
| `image.backend.tag` | Backend container image tag | `latest` |
| `image.backend.pullPolicy` | Backend image pull policy | `IfNotPresent` |
| `image.frontend.repository` | Frontend container image repository | `demo-log-management-frontend` |
| `image.frontend.tag` | Frontend container image tag | `latest` |
| `image.frontend.pullPolicy` | Frontend image pull policy | `IfNotPresent` |
| `service.backend.type` | Backend Service type | `ClusterIP` |
| `service.backend.port` | Backend Service port | `8000` |
| `service.frontend.type` | Frontend Service type | `ClusterIP` |
| `service.frontend.port` | Frontend Service port | `80` |
| `service.syslog.type` | Syslog Service type | `LoadBalancer` |
| `service.syslog.port` | Syslog Service port | `514` |
| `ingress.enabled` | Enable Kubernetes Ingress | `true` |
| `ingress.className` | Ingress class name | `nginx` |
| `ingress.annotations` | Ingress annotations (cert-manager, limits) | `{...}` |
| `ingress.hosts` | List of host rules and route mappings | `[...]` |
| `ingress.tls` | TLS secret certificates and host list | `[...]` |
| `postgresql.enabled` | Deploy PostgreSQL subchart | `true` |
| `postgresql.auth.username` | PostgreSQL username | `log_management` |
| `postgresql.auth.database` | PostgreSQL database name | `log_management` |
| `resources.backend` | Backend resource requests and limits | `cpu: 250m-1000m, mem: 256Mi-1Gi` |
| `resources.frontend` | Frontend resource requests and limits | `cpu: 50m-200m, mem: 64Mi-256Mi` |

---

## Verification & Health Check

Check deployment status and pod health:

```bash
# Check all resources in namespace
kubectl get all -n log-management

# Inspect backend logs
kubectl logs -l app=log-management-backend -n log-management -f

# Verify ingress status
kubectl get ingress -n log-management
```

---

## Uninstall

To remove the deployment and all associated Kubernetes resources:

```bash
helm uninstall log-management -n log-management
```

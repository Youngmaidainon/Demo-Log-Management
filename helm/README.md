# Helm Chart — Cloud Native Kubernetes Deployment (IaC)

Production Kubernetes Helm chart for deploying the **Demo Log Management SIEM-lite System**.

## Install Chart

```bash
# 1. Install/upgrade via Helm
helm upgrade --install log-management ./helm \
  --namespace log-management \
  --create-namespace \
  --set ingress.hosts[0].host=log-management.yourdomain.com
```

## Features
- Scalable backend and frontend replicas
- Ingress with automatic TLS termination (cert-manager)
- Health and readiness probes
- Non-root container security context (`runAsUser: 10001`)

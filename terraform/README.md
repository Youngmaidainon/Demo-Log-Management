# Demo Log Management — AWS Terraform Module (IaC)

> Automated Infrastructure as Code (IaC) for deploying the **Demo Log Management SIEM-lite System** in AWS (Single-Instance Cloud Appliance Mode).

---

## Architecture Overview

This module automates the end-to-end cloud provisioning of a dedicated, hardened Log Management Appliance on AWS:

```
[ Internet ]
     │
     ▼
[ AWS Internet Gateway ]
     │
     ▼
[ VPC: 10.0.0.0/16 ── Public Subnet: 10.0.1.0/24 ]
     │
     ▼
[ Security Group: log-management-sg ]
  ├── Inbound 443 TCP   ──► Web Dashboard & REST API
  ├── Inbound 80 TCP    ──► HTTP to HTTPS redirect
  ├── Inbound 514 UDP   ──► Syslog Ingestion (UDP)
  ├── Inbound 514 TCP   ──► Syslog Ingestion (TCP)
  └── Inbound 8686 TCP  ──► Vector HTTP Ingest Endpoint
     │
     ▼
[ EC2 Appliance Instance (Ubuntu 24.04 LTS / t3.xlarge / gp3 40GB Encrypted) ]
  └── Automated cloud-init bootstrap:
        1. Installs Docker Engine & Compose plugin
        2. Clones Demo-Log-Management repository
        3. Executes `./run.sh all` (TLS cert generation + all services startup)
```

---

## Prerequisites

1. [Terraform >= 1.5.0](https://www.terraform.io/downloads.html) installed locally.
2. [AWS CLI](https://aws.amazon.com/cli/) installed and authenticated:
   ```bash
   aws configure
   ```
3. An active AWS account with permissions to create VPC, Subnets, Internet Gateways, Route Tables, Security Groups, and EC2 instances.

---

## Quick Start

### 1. Initialize Working Directory
```bash
cd terraform
terraform init
```

### 2. Review Execution Plan
```bash
terraform plan
```

### 3. Deploy Cloud Appliance
```bash
terraform apply -auto-approve
```

### 4. Access the Appliance
Once Terraform finishes, it prints the outputs:
```bash
Outputs:

api_docs_url = "https://3.0.123.45/api/docs"
appliance_public_ip = "3.0.123.45"
dashboard_url = "https://3.0.123.45"
syslog_endpoint = "3.0.123.45:514"
```

> **Note**: Allow 1–2 minutes after `terraform apply` completes for cloud-init to finish pulling container images and initializing the services.

---

## Configuration Variables

You can customize variables via a `terraform.tfvars` file or `-var` command-line flags:

| Variable | Description | Type | Default |
|---|---|---|---|
| `aws_region` | AWS region for provisioning resources | `string` | `ap-southeast-1` |
| `environment` | Environment tag (e.g. `demo`, `staging`, `prod`) | `string` | `demo` |
| `instance_type` | EC2 instance size (meets >= 4 vCPU, 8GB RAM requirement) | `string` | `t3.xlarge` |
| `ami_id` | Custom AMI ID (auto-discovers latest Ubuntu 24.04 LTS if empty) | `string` | `""` |
| `allowed_syslog_cidr` | Allowed CIDR blocks for Syslog traffic (port 514 UDP/TCP) | `list(string)` | `["0.0.0.0/0"]` |
| `allowed_ingest_cidr` | Allowed CIDR blocks for Vector HTTP traffic (port 8686) | `list(string)` | `["0.0.0.0/0"]` |

### Example `terraform.tfvars`

```hcl
aws_region          = "us-east-1"
environment         = "production"
instance_type       = "t3.2xlarge"
allowed_syslog_cidr = ["192.168.0.0/16", "10.0.0.0/8"]
allowed_ingest_cidr = ["192.168.0.0/16"]
```

---

## Module Outputs

| Output Name | Description | Example |
|---|---|---|
| `appliance_public_ip` | Public IPv4 address assigned to the EC2 appliance | `3.0.123.45` |
| `dashboard_url` | Direct HTTPS URL for the Web UI | `https://3.0.123.45` |
| `api_docs_url` | Swagger interactive API documentation URL | `https://3.0.123.45/api/docs` |
| `syslog_endpoint` | Syslog collector target endpoint | `3.0.123.45:514` |

---

## Clean Up / Destroy

To tear down all provisioned AWS resources and avoid ongoing cloud costs:

```bash
terraform destroy -auto-approve
```

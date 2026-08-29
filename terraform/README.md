# Terraform — Cloud Appliance Deployment (IaC)

This Terraform module automates the provisioning and deployment of the **Demo Log Management System** in AWS (Single-Instance Cloud Appliance Mode).

## Prerequisites

- [Terraform >= 1.5.0](https://www.terraform.io/downloads.html)
- Configured AWS Credentials (`aws configure`)

## Quick Deploy

```bash
# 1. Initialize Terraform
terraform init

# 2. Plan deployment
terraform plan

# 3. Apply and spin up appliance
terraform apply -auto-approve
```

## Outputs

Once deployment finishes, Terraform outputs the live URLs:
- `dashboard_url`: Web Dashboard (HTTPS)
- `api_docs_url`: Swagger API Documentation
- `syslog_endpoint`: Syslog Collector Ingestion

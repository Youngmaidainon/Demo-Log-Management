variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "ap-southeast-1"
}

variable "environment" {
  description = "Environment name (e.g. prod, staging, demo)"
  type        = string
  default     = "demo"
}

variable "instance_type" {
  description = "EC2 instance size (meets >= 4 vCPU, 8GB RAM requirement)"
  type        = string
  default     = "t3.xlarge"
}

variable "ami_id" {
  description = "Custom AMI ID (optional, auto-discovers Ubuntu 24.04 LTS if empty)"
  type        = string
  default     = ""
}

variable "allowed_syslog_cidr" {
  description = "Allowed CIDR blocks for Syslog traffic"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "allowed_ingest_cidr" {
  description = "Allowed CIDR blocks for HTTP Ingest traffic"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

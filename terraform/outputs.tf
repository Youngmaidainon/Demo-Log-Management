output "appliance_public_ip" {
  description = "Public IP address of the Log Management Appliance"
  value       = aws_instance.appliance.public_ip
}

output "dashboard_url" {
  description = "URL to access the HTTPS Web Dashboard"
  value       = "https://${aws_instance.appliance.public_ip}"
}

output "api_docs_url" {
  description = "URL to access the FastAPI Documentation"
  value       = "https://${aws_instance.appliance.public_ip}/api/docs"
}

output "syslog_endpoint" {
  description = "Syslog ingestion endpoint (UDP/TCP:514)"
  value       = "${aws_instance.appliance.public_ip}:514"
}

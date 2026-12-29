output "config_path" {
  description = "Path of the generated config file."
  value       = local_file.config.filename
}

output "replicas" {
  value = var.replicas
}

output "api_token" {
  value     = var.api_token
  sensitive = true
}

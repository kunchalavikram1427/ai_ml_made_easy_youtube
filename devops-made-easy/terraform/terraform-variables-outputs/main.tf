terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
  }
}

resource "local_file" "config" {
  filename = "${path.module}/out/${var.environment}.env"
  content  = <<-EOT
    APP_NAME=${var.app_name}
    ENVIRONMENT=${var.environment}
    REPLICAS=${var.replicas}
  EOT
}

resource "local_sensitive_file" "token" {
  filename        = "${path.module}/out/${var.environment}.token"
  content         = var.api_token
  file_permission = "0600"
}

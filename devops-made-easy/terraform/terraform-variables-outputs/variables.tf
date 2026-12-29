variable "app_name" {
  type        = string
  description = "Name of the app, written into the config file."
}

variable "environment" {
  type        = string
  description = "Which environment this config is for."
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "The environment must be dev, staging or prod."
  }
}

variable "replicas" {
  type        = number
  description = "How many copies of the app to run."
  default     = 1
}

variable "api_token" {
  type        = string
  description = "Token the app uses. Set it with TF_VAR_api_token, never in a file."
  sensitive   = true
}

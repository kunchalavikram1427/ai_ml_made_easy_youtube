terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
  }
}

resource "random_pet" "server" {
  length = 2
}

moved {
  from = random_pet.name
  to   = random_pet.server
}

resource "random_password" "db" {
  length  = 20
  special = false
}

resource "local_file" "readme" {
  filename = "${path.module}/server.txt"
  content  = "Server name: ${random_pet.server.id}\n"
}

output "db_password" {
  value     = random_password.db.result
  sensitive = true
}

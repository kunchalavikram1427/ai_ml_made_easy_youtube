terraform {
  backend "pg" {}

  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }
}

resource "random_pet" "env" {
  length = 2
}

output "env_name" {
  value = random_pet.env.id
}

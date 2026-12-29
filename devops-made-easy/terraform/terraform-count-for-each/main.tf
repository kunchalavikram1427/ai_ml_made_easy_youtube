terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
  }
}

variable "users" {
  type    = list(string)
  default = ["alice", "bob", "carol"]
}

resource "local_file" "user" {
  for_each = toset(var.users)
  filename = "${path.module}/users/${each.key}.txt"
  content  = "User: ${each.value}\n"
}

moved {
  from = local_file.user[0]
  to   = local_file.user["alice"]
}

moved {
  from = local_file.user[1]
  to   = local_file.user["bob"]
}

moved {
  from = local_file.user[2]
  to   = local_file.user["carol"]
}

output "files" {
  value = [for f in local_file.user : f.filename]
}

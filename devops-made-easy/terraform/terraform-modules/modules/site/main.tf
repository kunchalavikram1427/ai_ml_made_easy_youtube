terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = ">= 2.9"
    }
  }
}

resource "local_file" "index" {
  filename = "${path.root}/sites/${var.name}/index.html"
  content  = "<h1>${var.title}</h1>\n<p>Built with Terraform</p>\n"
}

resource "local_file" "config" {
  filename = "${path.root}/sites/${var.name}/site.conf"
  content  = "listen ${var.port}\nroot sites/${var.name}\n"
}

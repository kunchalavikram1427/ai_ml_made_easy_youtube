terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
  }
}

module "blog" {
  source = "./modules/site"
  name   = "blog"
  title  = "DME blog"
}

module "docs" {
  source = "./modules/site"
  name   = "docs"
  title  = "DME docs"
  port   = 8081
}

output "blog_index" {
  value = module.blog.index_path
}

output "docs_url" {
  value = module.docs.url
}

module "shop" {
  source = "./modules/site"
  name   = "shop"
  title  = "DME shop"
}

output "shop_file" {
  value = module.shop.index_path
}

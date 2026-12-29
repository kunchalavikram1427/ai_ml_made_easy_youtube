output "index_path" {
  description = "Path of the generated home page."
  value       = local_file.index.filename
}

output "url" {
  description = "Local URL the site would answer on."
  value       = "http://localhost:${var.port}"
}

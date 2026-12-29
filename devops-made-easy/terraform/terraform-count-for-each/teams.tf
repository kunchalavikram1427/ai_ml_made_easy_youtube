variable "teams" {
  type = map(string)
  default = {
    web = "nginx"
    api = "node"
  }
}

resource "local_file" "team" {
  for_each = var.teams
  filename = "${path.module}/teams/${each.key}.txt"
  content  = "Team ${each.key} runs ${each.value}\n"
}

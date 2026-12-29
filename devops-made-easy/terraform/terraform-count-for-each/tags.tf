resource "random_pet" "tag" {
  for_each = toset(var.users)
}

resource "local_file" "tag" {
  for_each = random_pet.tag
  filename = "${path.module}/tags/${each.key}.txt"
  content  = "${each.value.id}\n"
}

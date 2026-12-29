resource "terraform_data" "app" {
  input = "app talks to ${terraform_data.db.id}"
}

resource "terraform_data" "db" {
  input = "db for the app"
}

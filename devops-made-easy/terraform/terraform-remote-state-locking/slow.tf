resource "terraform_data" "slow" {
  input = "v1"

  provisioner "local-exec" {
    command = "sleep 20"
  }
}

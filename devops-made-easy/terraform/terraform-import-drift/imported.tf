resource "docker_network" "app" {
  name = "dme-terraform-net"
}

resource "docker_volume" "data" {
  name = "dme-terraform-data"
}

resource "docker_image" "nginx" {
  name         = "nginx:1.30.9-alpine"
  keep_locally = true
}

resource "docker_container" "web" {
  name    = "dme-terraform-web"
  image   = docker_image.nginx.image_id
  restart = "no"

  networks_advanced {
    name = docker_network.app.name
  }

  volumes {
    volume_name    = docker_volume.data.name
    container_path = "/usr/share/nginx/html"
  }

  ports {
    internal = 80
    external = 18080
    ip       = "127.0.0.1"
  }
}

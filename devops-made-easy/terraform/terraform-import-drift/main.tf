terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.7"
    }
  }
}

provider "docker" {}

import {
  to = docker_network.app
  id = "dme-terraform-net"
}

import {
  to = docker_volume.data
  id = "dme-terraform-data"
}

variable "name" {
  type        = string
  description = "Short name of the site. Used as its folder name."
}

variable "title" {
  type        = string
  description = "Heading shown on the home page."
}

variable "port" {
  type        = number
  description = "Port the site would listen on."
  default     = 8080
}

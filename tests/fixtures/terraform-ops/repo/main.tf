terraform {
  required_version = ">= 1.9"
}

variable "certificate_version" {
  type = string
}

variable "origin_host" {
  type = string
}

module "edge" {
  source              = "./modules/edge"
  certificate_version = var.certificate_version
  origin_host         = var.origin_host
}

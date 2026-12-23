variable "certificate_version" {
  type = string
  validation {
    condition     = length(var.certificate_version) > 0
    error_message = "Set the serial number of the certificate."
  }
}

variable "origin_host" {
  type = string
  validation {
    condition     = endswith(var.origin_host, ".example")
    error_message = "The origin must be one of our own hosts."
  }
}

resource "terraform_data" "listener" {
  input = {
    certificate = var.certificate_version
    origin      = var.origin_host
  }
}

moved {
  from = terraform_data.edge
  to   = terraform_data.listener
}

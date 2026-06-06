variable "region" {
  type    = string
  default = "us-east-1"
}

variable "cluster_name" {
  type    = string
  default = "epochalquant-business"
}

variable "cluster_version" {
  type    = string
  default = "1.30"
}

variable "vpc_cidr" {
  type    = string
  default = "10.60.0.0/16"
}

# Node group sizing for the shared business-tier cluster. Tenants are isolated
# by namespace on these nodes; bump for nodegroup/cluster-isolation tiers.
variable "node_instance_types" {
  type    = list(string)
  default = ["m6i.xlarge"]
}
variable "node_min" {
  type    = number
  default = 2
}
variable "node_max" {
  type    = number
  default = 10
}
variable "node_desired" {
  type    = number
  default = 3
}

variable "tags" {
  type = map(string)
  default = {
    Project = "epochalquant"
    Tier    = "business"
  }
}

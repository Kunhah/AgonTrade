variable "cluster_name" {
  description = "Name prefix for all cluster resources."
  type        = string
  default     = "eq-dedicated"
}

variable "location" {
  description = "Hetzner location (fsn1 Falkenstein, nbg1 Nuremberg, hel1 Helsinki, ash Ashburn, hil Hillsboro)."
  type        = string
  default     = "fsn1"
}

variable "network_zone" {
  description = "Hetzner network zone matching the location (eu-central for fsn1/nbg1/hel1)."
  type        = string
  default     = "eu-central"
}

variable "control_plane_type" {
  description = "Server type for the k3s control plane. cpx31 = 4 vCPU / 8 GB."
  type        = string
  default     = "cpx31"
}

variable "worker_type" {
  description = "Server type for workers. cpx41 = 8 vCPU / 16 GB — fits one tenant namespace per docs/CAPACITY_REPORT.md sizing with headroom."
  type        = string
  default     = "cpx41"
}

variable "worker_count" {
  description = "Number of worker nodes. Start with 2; add one per ~2 dedicated tenants."
  type        = number
  default     = 2
}

variable "ssh_public_key" {
  description = "SSH public key installed on all nodes (ops access)."
  type        = string
}

variable "allowed_admin_cidrs" {
  description = "CIDRs allowed to reach SSH (22) and the k8s API (6443). Lock to office/VPN egress IPs."
  type        = list(string)
  default     = []
}

variable "k3s_channel" {
  description = "k3s release channel (pin a specific vX.Y.Z+k3s1 for real deployments)."
  type        = string
  default     = "stable"
}

# Hetzner Cloud k3s cluster — the dedicated-tenant substrate chosen 2026-07-03
# (replaces the AWS EKS plan in ../eks-cluster for new tenants; see
# docs/HETZNER_DEDICATED_INFRA.md). Scaffolding: validated, never applied.

terraform {
  required_version = ">= 1.5"

  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.45"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "hcloud" {
  # Export HCLOUD_TOKEN (read+write project token) instead of hardcoding.
}

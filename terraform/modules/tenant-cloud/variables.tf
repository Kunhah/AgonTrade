variable "tenant_id" {
  type        = string
  description = "DNS-safe tenant id; namespace name + resource prefix."
  validation {
    condition     = can(regex("^[a-z0-9]([-a-z0-9]{0,38}[a-z0-9])?$", var.tenant_id))
    error_message = "tenant_id must be a DNS-safe label (lowercase alnum + hyphen)."
  }
}

variable "domain" {
  type        = string
  description = "Public hostname for the tenant (e.g. trade.acme.example.com)."
}

variable "route53_zone_id" {
  type        = string
  description = "Hosted zone the tenant domain lives in (for ACM DNS validation)."
}

# --- Networking (from the shared EKS cluster) ---
variable "vpc_id" { type = string }
variable "private_subnet_ids" { type = list(string) }

# IRSA wiring — from the shared cluster's OIDC provider.
variable "eks_oidc_provider_arn" { type = string }
variable "eks_oidc_provider_url" {
  type        = string
  description = "OIDC issuer URL without the https:// prefix."
}
variable "cluster_security_group_id" {
  type        = string
  description = "EKS node/cluster SG allowed to reach RDS/ElastiCache."
}

variable "k8s_namespace" {
  type        = string
  description = "Namespace the tenant runs in (== tenant_id by convention)."
  default     = null
}
variable "k8s_service_account" {
  type        = string
  description = "ServiceAccount name the app pods use. Defaults to <id>-app."
  default     = null
}

# --- Data layer toggles (mirror the Helm data.* values) ---
variable "create_rds" {
  type    = bool
  default = true
}
variable "rds_instance_class" {
  type    = string
  default = "db.t4g.small"
}
variable "rds_allocated_storage" {
  type    = number
  default = 20
}
variable "rds_multi_az" {
  type    = bool
  default = true
}
variable "postgres_database" {
  type    = string
  default = "epochalquant"
}
variable "postgres_username" {
  type    = string
  default = "epochalquant"
}

variable "create_elasticache" {
  type    = bool
  default = true
}
variable "elasticache_node_type" {
  type    = string
  default = "cache.t4g.small"
}

# --- Optional secret values (left empty -> placeholder, fill out-of-band) ---
variable "billing_stripe" {
  type    = bool
  default = true
}
variable "feature_telegram" {
  type    = bool
  default = false
}
variable "feature_discord" {
  type    = bool
  default = false
}

variable "secret_prefix" {
  type        = string
  description = "Secrets Manager path prefix: <prefix>/<tenant_id>/<KEY>."
  default     = "epochalquant"
}

variable "tags" {
  type    = map(string)
  default = {}
}

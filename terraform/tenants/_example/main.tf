# Per-tenant cloud resources. Copy this directory to terraform/tenants/<id>/,
# edit the locals + backend, then `terraform apply`. Outputs feed
# tenants/<id>/tenant.yaml (the Helm values) via scripts/provision_tenant.sh.

terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = { source = "hashicorp/aws", version = ">= 5.0" }
  }
  # Use a real remote backend in practice (S3 + DynamoDB lock), one key/tenant.
  # backend "s3" {
  #   bucket = "epochalquant-tfstate"
  #   key    = "tenants/acme-corp.tfstate"
  #   region = "us-east-1"
  # }
}

locals {
  tenant_id       = "acme-corp"
  domain          = "trade.acme.example.com"
  route53_zone_id = "ZXXXXXXXXXXXXX" # the hosted zone for example.com
}

# Read the shared cluster's outputs. Point this at wherever that state lives.
data "terraform_remote_state" "cluster" {
  backend = "local"
  config = {
    path = "../../shared/eks-cluster/terraform.tfstate"
  }
}

provider "aws" {
  region = data.terraform_remote_state.cluster.outputs.region
}

module "tenant" {
  source = "../../modules/tenant-cloud"

  tenant_id       = local.tenant_id
  domain          = local.domain
  route53_zone_id = local.route53_zone_id

  vpc_id                    = data.terraform_remote_state.cluster.outputs.vpc_id
  private_subnet_ids        = data.terraform_remote_state.cluster.outputs.private_subnet_ids
  eks_oidc_provider_arn     = data.terraform_remote_state.cluster.outputs.eks_oidc_provider_arn
  eks_oidc_provider_url     = data.terraform_remote_state.cluster.outputs.eks_oidc_provider_url
  cluster_security_group_id = data.terraform_remote_state.cluster.outputs.cluster_security_group_id

  # Mirror the data.* choices from tenants/<id>/tenant.yaml.
  create_rds         = true
  create_elasticache = true
  billing_stripe     = true
  feature_telegram   = false
  feature_discord    = false
}

# Surface the module outputs so provision_tenant.sh can patch tenant.yaml.
output "rds_endpoint" { value = module.tenant.rds_endpoint }
output "elasticache_endpoint" { value = module.tenant.elasticache_endpoint }
output "acm_certificate_arn" { value = module.tenant.acm_certificate_arn }
output "irsa_role_arn" { value = module.tenant.irsa_role_arn }
output "secret_prefix" { value = module.tenant.secret_prefix }
output "secrets_needing_values" { value = module.tenant.secrets_needing_values }

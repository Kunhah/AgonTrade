# Wire these into each tenant-cloud module invocation (terraform/tenants/<id>).

output "region" {
  value = var.region
}

output "cluster_name" {
  value = module.eks.cluster_name
}

output "cluster_endpoint" {
  value = module.eks.cluster_endpoint
}

output "vpc_id" {
  value = module.vpc.vpc_id
}

output "private_subnet_ids" {
  value = module.vpc.private_subnets
}

output "eks_oidc_provider_arn" {
  value = module.eks.oidc_provider_arn
}

output "eks_oidc_provider_url" {
  description = "OIDC issuer URL without https:// (for IRSA trust conditions)."
  value       = replace(module.eks.cluster_oidc_issuer_url, "https://", "")
}

output "cluster_security_group_id" {
  description = "Node SG; tenant RDS/ElastiCache SGs allow ingress from this."
  value       = module.eks.node_security_group_id
}

# These outputs feed straight into tenants/<id>/tenant.yaml (the Helm values).
# scripts/provision_tenant.sh reads them via `terraform output -json`.

output "tenant_id" {
  value = var.tenant_id
}

output "kms_key_arn" {
  value = aws_kms_key.tenant.arn
}

output "irsa_role_arn" {
  description = "-> tenant.yaml serviceAccount.roleArn"
  value       = aws_iam_role.irsa.arn
}

output "acm_certificate_arn" {
  description = "-> tenant.yaml ingress.certificateArn"
  value       = aws_acm_certificate_validation.this.certificate_arn
}

output "rds_endpoint" {
  description = "-> tenant.yaml endpoints.postgresHost"
  value       = try(aws_db_instance.this[0].address, "")
}

output "elasticache_endpoint" {
  description = "-> tenant.yaml endpoints.cacheHost"
  value       = try(aws_elasticache_replication_group.cache[0].primary_endpoint_address, "")
}

output "secret_prefix" {
  description = "Secrets Manager path: <prefix>/<KEY>"
  value       = local.pfx
}

output "secrets_needing_values" {
  description = "Secret keys created empty — fill before that feature works."
  value       = [for k, v in local.all_secrets : k if v == ""]
}

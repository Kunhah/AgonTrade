locals {
  ns  = coalesce(var.k8s_namespace, var.tenant_id)
  sa  = coalesce(var.k8s_service_account, "${var.tenant_id}-app")
  pfx = "${var.secret_prefix}/${var.tenant_id}"
  tags = merge(var.tags, {
    "epochalquant.io/tenant" = var.tenant_id
    "ManagedBy"              = "terraform"
  })
}

# -----------------------------------------------------------------------------
# Per-tenant KMS key — backs the tenant's MASTER_ENCRYPTION_KEY envelope and
# encrypts its Secrets Manager + RDS storage. One key per tenant = isolated
# blast radius (docs/BUSINESS_TIER_INFRA.md §8).
# -----------------------------------------------------------------------------
resource "aws_kms_key" "tenant" {
  description             = "EpochalQuant tenant ${var.tenant_id}"
  deletion_window_in_days = 30
  enable_key_rotation     = true
  tags                    = local.tags
}

resource "aws_kms_alias" "tenant" {
  name          = "alias/epochalquant-${var.tenant_id}"
  target_key_id = aws_kms_key.tenant.key_id
}

# -----------------------------------------------------------------------------
# RDS PostgreSQL (managed). TLS enforced app-side via DATABASE_SSLMODE=verify-full.
# -----------------------------------------------------------------------------
resource "aws_db_subnet_group" "this" {
  count      = var.create_rds ? 1 : 0
  name       = "eq-${var.tenant_id}"
  subnet_ids = var.private_subnet_ids
  tags       = local.tags
}

resource "aws_security_group" "rds" {
  count       = var.create_rds ? 1 : 0
  name        = "eq-${var.tenant_id}-rds"
  description = "Postgres access from the EKS cluster only"
  vpc_id      = var.vpc_id
  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [var.cluster_security_group_id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_db_instance" "this" {
  count                     = var.create_rds ? 1 : 0
  identifier                = "eq-${var.tenant_id}"
  engine                    = "postgres"
  engine_version            = "16"
  instance_class            = var.rds_instance_class
  allocated_storage         = var.rds_allocated_storage
  storage_encrypted         = true
  kms_key_id                = aws_kms_key.tenant.arn
  db_name                   = var.postgres_database
  username                  = var.postgres_username
  password                  = random_password.pg.result
  multi_az                  = var.rds_multi_az
  db_subnet_group_name      = aws_db_subnet_group.this[0].name
  vpc_security_group_ids    = [aws_security_group.rds[0].id]
  backup_retention_period   = 7
  deletion_protection       = true
  skip_final_snapshot       = false
  final_snapshot_identifier = "eq-${var.tenant_id}-final"
  apply_immediately         = false
  tags                      = local.tags
}

# -----------------------------------------------------------------------------
# ElastiCache (evictable cache). Trade-critical stream stays in-cluster (Helm).
# -----------------------------------------------------------------------------
resource "aws_security_group" "cache" {
  count       = var.create_elasticache ? 1 : 0
  name        = "eq-${var.tenant_id}-cache"
  description = "Valkey/Redis cache access from the EKS cluster only"
  vpc_id      = var.vpc_id
  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [var.cluster_security_group_id]
  }
  tags = local.tags
}

resource "aws_elasticache_subnet_group" "this" {
  count      = var.create_elasticache ? 1 : 0
  name       = "eq-${var.tenant_id}"
  subnet_ids = var.private_subnet_ids
}

resource "aws_elasticache_replication_group" "cache" {
  count                      = var.create_elasticache ? 1 : 0
  replication_group_id       = "eq-${var.tenant_id}"
  description                = "EpochalQuant ${var.tenant_id} cache"
  engine                     = "redis"
  node_type                  = var.elasticache_node_type
  num_cache_clusters         = 2
  automatic_failover_enabled = true
  multi_az_enabled           = true
  port                       = 6379
  subnet_group_name          = aws_elasticache_subnet_group.this[0].name
  security_group_ids         = [aws_security_group.cache[0].id]
  at_rest_encryption_enabled = true
  transit_encryption_enabled = false
  # allkeys-lru: evictable cache semantics (sessions, hot lookups).
  parameter_group_name = "default.redis7"
  tags                 = local.tags
}

# -----------------------------------------------------------------------------
# ACM certificate for the tenant domain (DNS-validated via Route53). The ALB
# created by the Helm Ingress references this ARN.
# -----------------------------------------------------------------------------
resource "aws_acm_certificate" "this" {
  domain_name       = var.domain
  validation_method = "DNS"
  tags              = local.tags
  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_route53_record" "cert_validation" {
  for_each = {
    for dvo in aws_acm_certificate.this.domain_validation_options : dvo.domain_name => {
      name   = dvo.resource_record_name
      record = dvo.resource_record_value
      type   = dvo.resource_record_type
    }
  }
  zone_id = var.route53_zone_id
  name    = each.value.name
  type    = each.value.type
  records = [each.value.record]
  ttl     = 60
}

resource "aws_acm_certificate_validation" "this" {
  certificate_arn         = aws_acm_certificate.this.arn
  validation_record_fqdns = [for r in aws_route53_record.cert_validation : r.fqdn]
}

# -----------------------------------------------------------------------------
# IRSA: IAM role the tenant's pods assume, scoped to ONLY this tenant's KMS key
# and Secrets Manager path. RBAC + NetworkPolicy prevent cross-tenant reads.
# -----------------------------------------------------------------------------
data "aws_iam_policy_document" "assume" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [var.eks_oidc_provider_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "${var.eks_oidc_provider_url}:sub"
      values   = ["system:serviceaccount:${local.ns}:${local.sa}"]
    }
    condition {
      test     = "StringEquals"
      variable = "${var.eks_oidc_provider_url}:aud"
      values   = ["sts.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "irsa" {
  name               = "eq-${var.tenant_id}-app"
  assume_role_policy = data.aws_iam_policy_document.assume.json
  tags               = local.tags
}

data "aws_iam_policy_document" "perms" {
  statement {
    sid       = "TenantKms"
    effect    = "Allow"
    actions   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey", "kms:DescribeKey"]
    resources = [aws_kms_key.tenant.arn]
  }
  statement {
    sid       = "TenantSecrets"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
    resources = ["arn:aws:secretsmanager:*:*:secret:${local.pfx}/*"]
  }
}

resource "aws_iam_role_policy" "perms" {
  name   = "eq-${var.tenant_id}-app"
  role   = aws_iam_role.irsa.id
  policy = data.aws_iam_policy_document.perms.json
}

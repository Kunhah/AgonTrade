# -----------------------------------------------------------------------------
# Secret generation. Every value is generated per-tenant and stored only in
# Secrets Manager (KMS-encrypted with the tenant key). Nothing is rendered into
# a manifest or image. ExternalSecrets syncs these into the namespace.
#
# Stripe/Resend/Telegram/Discord values are app-provided credentials, NOT
# generatable — they are created as empty placeholders here and must be filled
# out-of-band (CLI/console) before that feature works. Marked clearly below.
# -----------------------------------------------------------------------------

# 32-byte key, base64-encoded -> MASTER_ENCRYPTION_KEY.
resource "random_id" "master_key" {
  byte_length = 32
}

# High-entropy symmetric JWT secrets (64+ chars).
resource "random_password" "jwt_secret" {
  length  = 64
  special = false
}
resource "random_password" "jwt_access" {
  length  = 64
  special = false
}
resource "random_password" "jwt_refresh" {
  length  = 64
  special = false
}
resource "random_password" "jwt_public" {
  length  = 64
  special = false
}

# RDS master password.
resource "random_password" "pg" {
  length  = 32
  special = false
}

locals {
  database_url = var.create_rds ? format(
    "postgresql://%s:%s@%s:5432/%s?sslmode=verify-full",
    var.postgres_username,
    random_password.pg.result,
    try(aws_db_instance.this[0].address, ""),
    var.postgres_database,
  ) : ""

  # key name -> value. "" => created empty (fill out-of-band).
  generated = {
    MASTER_ENCRYPTION_KEY = random_id.master_key.b64_std
    JWT_SECRET            = random_password.jwt_secret.result
    JWT_ACCESS_SECRET     = random_password.jwt_access.result
    JWT_REFRESH_SECRET    = random_password.jwt_refresh.result
    JWT_PUBLIC_SECRET     = random_password.jwt_public.result
  }

  placeholders = merge(
    { RESEND_API_KEY = "" },
    var.create_rds ? { DATABASE_URL = local.database_url } : {},
    var.billing_stripe ? { STRIPE_SECRET_KEY = "", STRIPE_WEBHOOK_SECRET = "" } : {},
    var.feature_telegram ? { TELOXIDE_TOKEN = "" } : {},
    var.feature_discord ? { DISCORD_TOKEN = "" } : {},
  )

  all_secrets = merge(local.generated, local.placeholders)
}

resource "aws_secretsmanager_secret" "this" {
  for_each   = local.all_secrets
  name       = "${local.pfx}/${each.key}"
  kms_key_id = aws_kms_key.tenant.arn
  tags       = local.tags
}

resource "aws_secretsmanager_secret_version" "this" {
  # Only write a version for values we actually have. Placeholders that are ""
  # are skipped so they show as "needs a value" rather than an empty secret.
  for_each      = { for k, v in local.all_secrets : k => v if v != "" }
  secret_id     = aws_secretsmanager_secret.this[each.key].id
  secret_string = each.value
}

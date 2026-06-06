#!/usr/bin/env bash
# Provision (or update) one business-tier tenant end-to-end.
#
#   scripts/provision_tenant.sh <tenant-id> [image-tag]
#
# Flow (BUSINESS_TIER_INFRA.md §7):
#   1. terraform apply  -> tenant cloud resources (KMS, RDS, ElastiCache,
#                          Secrets Manager, IRSA, ACM)
#   2. read outputs     -> patch tenants/<id>/tenant.yaml endpoints/ARNs
#   3. helm upgrade     -> namespace, quotas, NetworkPolicies, ExternalSecrets,
#                          all workloads, HPAs, Ingress
#   4. smoke check      -> /health on the tenant domain
#
# Idempotent: safe to re-run. Requires: terraform, helm, kubectl, aws, jq, yq.
set -euo pipefail

TENANT="${1:?usage: provision_tenant.sh <tenant-id> [image-tag]}"
IMAGE_TAG="${2:-}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="$ROOT_DIR/terraform/tenants/$TENANT"
VALUES="$ROOT_DIR/tenants/$TENANT/tenant.yaml"
CHART="$ROOT_DIR/charts/epochalquant"

for bin in terraform helm kubectl aws jq yq; do
  command -v "$bin" >/dev/null || { echo "ERROR: missing required tool: $bin" >&2; exit 1; }
done
[[ -d "$TF_DIR" ]]   || { echo "ERROR: no terraform dir: $TF_DIR (copy terraform/tenants/_example)"  >&2; exit 1; }
[[ -f "$VALUES" ]]   || { echo "ERROR: no values file: $VALUES (copy tenants/_example)"               >&2; exit 1; }

echo "==> [1/4] terraform apply ($TENANT)"
terraform -chdir="$TF_DIR" init -input=false
terraform -chdir="$TF_DIR" apply -input=false -auto-approve

echo "==> [2/4] patch $VALUES from terraform outputs"
out="$(terraform -chdir="$TF_DIR" output -json)"
get() { jq -r ".${1}.value // \"\"" <<<"$out"; }

yq -i "
  .endpoints.postgresHost   = \"$(get rds_endpoint)\" |
  .endpoints.cacheHost      = \"$(get elasticache_endpoint)\" |
  .ingress.certificateArn   = \"$(get acm_certificate_arn)\" |
  .serviceAccount.roleArn   = \"$(get irsa_role_arn)\"
" "$VALUES"
[[ -n "$IMAGE_TAG" ]] && yq -i ".image.tag = \"$IMAGE_TAG\"" "$VALUES"

missing="$(jq -r '.secrets_needing_values.value[]? ' <<<"$out" || true)"
if [[ -n "$missing" ]]; then
  echo "    NOTE: these secrets are created empty and must be set before the"
  echo "    matching feature works (aws secretsmanager put-secret-value):"
  prefix="$(get secret_prefix)"
  while read -r k; do [[ -n "$k" ]] && echo "      - $prefix/$k"; done <<<"$missing"
fi

echo "==> [3/4] helm upgrade --install $TENANT"
helm upgrade --install "$TENANT" "$CHART" \
  --namespace "$TENANT" --create-namespace \
  -f "$VALUES" --wait --timeout 15m

echo "==> [4/4] smoke check"
kubectl -n "$TENANT" rollout status deploy/epochalquant-backend --timeout=5m
domain="$(yq -r '.tenant.domain' "$VALUES")"
echo "    GET https://$domain/health"
if curl -fsS --max-time 10 "https://$domain/health" >/dev/null; then
  echo "    OK"
else
  echo "    WARN: /health not reachable yet (DNS/ALB may still be propagating)."
  echo "    Point $domain at the ALB:"
  kubectl -n "$TENANT" get ingress epochalquant -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'; echo
fi

echo "==> done: tenant '$TENANT'"

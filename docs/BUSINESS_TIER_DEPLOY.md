# Business Tier — Deploy Runbook

> **SUBSTRATE PIVOT (2026-07-03):** new dedicated tenants deploy on Hetzner
> k3s — use [`HETZNER_DEDICATED_INFRA.md`](HETZNER_DEDICATED_INFRA.md) instead
> of this AWS runbook. This file stays as the EKS fallback path.

Hands-on companion to [`BUSINESS_TIER_INFRA.md`](BUSINESS_TIER_INFRA.md) (the
design). This is how you actually stand up the shared EKS cluster once, then
add tenants. Everything here is **scaffolding** — nothing has been applied to a
real AWS account yet.

## Layout

```
charts/epochalquant/          Helm chart — one release == one tenant namespace
  values.yaml                   defaults
  values.schema.json            validates each tenant.yaml
  templates/                    namespace, quota, netpol, ESO secret, backend,
                                frontend, agent, bots, cassandra, valkey-cache,
                                valkey-stream, ingress, migrate-job
terraform/
  shared/eks-cluster/          the ONE shared cluster: VPC, EKS, addons,
                                ALB controller, External Secrets, metrics-server
  modules/tenant-cloud/        per-tenant: KMS, RDS, ElastiCache, Secrets
                                Manager, IRSA role, ACM cert
  tenants/_example/            copy per tenant -> calls tenant-cloud module
tenants/_example/tenant.yaml   copy per tenant -> the Helm values for that tenant
scripts/provision_tenant.sh    terraform apply -> patch values -> helm -> smoke
```

## Prerequisites

- `terraform >= 1.5`, `helm >= 3.12`, `kubectl`, `aws` CLI (authenticated),
  `jq`, `yq`.
- A Route53 hosted zone for the tenant domains.
- Docker images pushed to `docker.io/kunhah/epochalquant-*` at a known tag
  (built by [`scripts/publish_images.sh`](scripts/publish_images.sh) — the
  `${timestamp}-${sha}` tag is what you pin in `tenant.yaml`).

## One-time: the shared cluster

```bash
cd terraform/shared/eks-cluster
terraform init
terraform apply              # VPC + EKS + addons + controllers (~15-20 min)
aws eks update-kubeconfig --name epochalquant-business --region us-east-1
```

This creates the cluster, the `gp3` default StorageClass, the AWS Load Balancer
Controller, metrics-server (HPA), and External Secrets Operator with the
`aws-secrets-manager` ClusterSecretStore the tenant chart references.

## Per tenant

```bash
# 1. Define the tenant
cp -r tenants/_example            tenants/acme-corp
cp -r terraform/tenants/_example  terraform/tenants/acme-corp
#    edit tenants/acme-corp/tenant.yaml         (id, domain, sizing, features)
#    edit terraform/tenants/acme-corp/main.tf   (tenant_id, domain, zone, backend)

# 2. Provision everything (idempotent)
scripts/provision_tenant.sh acme-corp 20260603-deadbeef
```

`provision_tenant.sh`:
1. `terraform apply` the tenant's cloud resources,
2. patches `tenants/acme-corp/tenant.yaml` with the RDS/cache endpoints, ACM
   ARN, and IRSA role ARN from Terraform outputs,
3. `helm upgrade --install` the namespace + workloads,
4. smoke-checks `https://<domain>/health`.

It prints any secrets that were created **empty** (Stripe/Resend/Telegram
tokens — app credentials Terraform can't generate). Fill them before that
feature works:

```bash
aws secretsmanager put-secret-value \
  --secret-id epochalquant/acme-corp/STRIPE_SECRET_KEY --secret-string 'sk_live_...'
```

Finally, point the tenant domain at the ALB (CNAME/alias to the Ingress
hostname shown by the script).

## De-provision

```bash
helm uninstall acme-corp -n acme-corp
# export a final backup first; RDS has deletion_protection + final snapshot
terraform -chdir=terraform/tenants/acme-corp destroy
```

## What's validated vs not

- ✅ `helm lint` + `helm template` render cleanly (25 objects, correct
  conditionals); rendered YAML parses.
- ✅ `terraform validate` passes for the module, shared cluster, and tenant
  example; `terraform fmt` clean.
- ❌ **Not** applied against real AWS — no live cluster, RDS, or cost incurred
  yet. Numbers in the design doc are planning estimates.
- ❌ Migration Job is opt-in and has no command wired (backend self-migrates on
  boot); set `config.migrateCommand` only if you add an explicit migrate CLI.
- ❌ Amazon Keyspaces path is deferred (self-managed Cassandra for tenant #1);
  see `BUSINESS_TIER_INFRA.md` §5/§11.

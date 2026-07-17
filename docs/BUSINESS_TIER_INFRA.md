# Business Tier — Dedicated Single-Tenant Infrastructure on AWS EKS

> **SUBSTRATE PIVOT (2026-07-03):** dedicated Enterprise tenants will run on a
> **k3s cluster on Hetzner Cloud**, not EKS — see
> [`HETZNER_DEDICATED_INFRA.md`](HETZNER_DEDICATED_INFRA.md) and
> [`terraform/shared/hetzner-cluster/`](terraform/shared/hetzner-cluster/).
> The architecture below (namespace-per-tenant isolation, Helm chart, sizing,
> secrets rationale) still applies; only the AWS-specific pieces (EKS, KMS,
> RDS/ElastiCache, ALB/ACM, IRSA) are replaced per the table in that doc.

**Status:** Design / plan for review. No infrastructure is provisioned by this
document. **Phase 0 scaffolding has since landed** — see
[`BUSINESS_TIER_DEPLOY.md`](BUSINESS_TIER_DEPLOY.md) for the runbook and
[`charts/epochalquant/`](charts/epochalquant/) + [`terraform/`](terraform/) for
the Helm chart and Terraform modules (lint/validate green, not yet applied to
AWS).
**Decision inputs (locked 2026-06-03):** Business tier = **dedicated
single-tenant stack per customer**; target platform = **AWS EKS (managed
Kubernetes)**; this deliverable = **architecture + plan** before any IaC is
committed.
**Related:** [`OPERATIONS.md`](OPERATIONS.md) (current single-VPS runbook),
[`CAPACITY_REPORT.md`](CAPACITY_REPORT.md) (sizing), [`COMMERCIAL_READINESS.md`](COMMERCIAL_READINESS.md)
(security/billing gates), [`k8s/epochalquant.yaml`](k8s/epochalquant.yaml) +
[`k8s/valkey-stream.yaml`](k8s/valkey-stream.yaml) (starter manifests).

---

## 1. Goal

Make it **repeatable and cheap-in-effort** to stand up an isolated, dedicated
EpochalQuant deployment for a single business customer, so "custom infra" is a
parameterized provisioning step — not a bespoke engineering project each time.

A business-tier tenant gets:

- Its **own isolated stack** (backend, frontend, agent, bots, and data layer)
  with no shared blast radius with other tenants or the shared SaaS platform.
- Its **own encryption key** (`MASTER_ENCRYPTION_KEY`), backed by AWS KMS —
  this directly closes the *"single global master key / no per-tenant keys"*
  weakness flagged in [`COMMERCIAL_READINESS.md`](COMMERCIAL_READINESS.md) §1
  for the customers that matter most.
- Its **own subdomain + TLS**, its **own egress identity** (relevant to the
  Binance per-IP WS limit — see §6), and **independent scaling/backup/restore**.

Non-goal for this phase: migrating the shared multi-tenant SaaS platform off
Dokploy. The shared platform stays where it is (`OPERATIONS.md`); EKS is the
substrate for **dedicated** tenants only. The two can coexist.

---

## 2. Why this is the right shape (and the tension to acknowledge)

[`OPERATIONS.md`](OPERATIONS.md) deliberately rejected Kubernetes for the shared
platform — and that was correct for one VPS serving many small tenants. The
business tier is the *opposite* workload: few tenants, each wanting isolation,
custom limits, and a contractual blast-radius boundary. That is exactly what
Kubernetes namespaces + Helm templating + per-tenant cloud resources are good
at. The decision to use EKS **here** does not reverse the decision to avoid it
**there**.

The code already supports the hard part: horizontal backend scale via HRW bot
distribution + `InstanceMembership` (per `CAPACITY_REPORT.md`). A single-tenant
stack is a *smaller* version of that, so we are not betting on unproven scaling
behavior.

---

## 3. Isolation model — namespace-per-tenant on a shared EKS cluster

Three isolation strengths, in increasing cost/operational weight:

| Model | Isolation | Cost/tenant | When |
| --- | --- | --- | --- |
| **Namespace-per-tenant** (one shared EKS cluster) | Logical: NetworkPolicy, ResourceQuota, RBAC, separate KMS key, separate DB | Low — shares control plane + node groups | **Default for business tier** |
| **Node-group-per-tenant** (taints/affinity, shared cluster) | + physical compute isolation (no noisy-neighbor, no shared kernel scheduling) | Medium | Tenants with perf SLAs or "no shared compute" clauses |
| **Cluster-per-tenant / account-per-tenant** | + control-plane + blast-radius + billing isolation | High ($75/mo control plane + ops) | Regulated tenants, "dedicated VPC/account" contractual requirements |

**Recommendation:** start with **namespace-per-tenant**, and make the Helm/IaC
parameterize the escalation to dedicated node group or dedicated cluster, so a
tenant can be *moved up* a tier without redesign. The provisioning pipeline (§7)
is identical at all three levels — only the `tenant.isolation` value changes.

Hard isolation primitives applied to every tenant namespace from day one (so
the weakest tier is still strong):

- **`ResourceQuota` + `LimitRange`** — caps CPU/mem/PVC per namespace.
- **`NetworkPolicy` default-deny** — tenant pods can talk only to their own
  namespace's services + explicit egress (Binance, RPC endpoints, Stripe,
  Resend, KMS). No cross-tenant traffic is possible.
- **Dedicated KMS key + IRSA role** scoped to that namespace's service account.
- **Separate data stores** (see §5) — never a shared keyspace/database.

---

## 4. Per-tenant stack — mapping today's compose to EKS

The full service set (from [`docker-compose.dokploy.yml`](docker-compose.dokploy.yml)
and [`k8s/epochalquant.yaml`](k8s/epochalquant.yaml)) is: `frontend`, `backend`,
`agent`, `telegram`, `discord`, plus data layer `postgres`, `cassandra`,
`valkey` (cache) and the `valkey-stream` Sentinel cluster.

| Service | EKS object | Notes for single-tenant |
| --- | --- | --- |
| `backend` | Deployment + HPA | 1→N replicas; HRW distributes bots. HPA on CPU (target ~60% per `CAPACITY_REPORT`). gRPC :5001 + HTTP :5000. |
| `frontend` | Deployment + HPA | Stateless; behind ALB ingress. |
| `agent` | Deployment | Single replica unless tenant needs more. |
| `telegram` / `discord` | Deployment (1 replica each) | Optional per tenant — many business tenants won't use the public bots. Make them **toggleable** in the Helm values. |
| `postgres` | **RDS PostgreSQL** (managed) | Don't run Postgres in-cluster for a paying tenant. RDS gives PITR, TLS, automated backups. Honors `DATABASE_SSLMODE=verify-full` (`docs/POSTGRES_TLS.md`). |
| `cassandra` | StatefulSet **or** Amazon Keyspaces | See §5 — this is the biggest open decision. |
| `valkey` (cache) | StatefulSet **or** ElastiCache | `allkeys-lru`, evictable. ElastiCache is the low-ops choice. |
| `valkey-stream` + sentinel | StatefulSet (3+3) | `noeviction`, trade-critical. Keep self-managed (`k8s/valkey-stream.yaml` already models this) **or** ElastiCache Redis with Multi-AZ + automatic failover. |

Hardening the starter manifests carries over here (these are gaps in the current
`k8s/` files, valid regardless of tenancy):

- Replace pinned `2026-02-05` image tags with the CI-produced
  `${timestamp}-${sha}` tags from [`scripts/publish_images.sh`](scripts/publish_images.sh).
- NodePort `30080` → **ALB Ingress** (AWS Load Balancer Controller) with
  ACM-managed TLS per tenant subdomain.
- Placeholder `kind: Secret` → **External Secrets Operator** pulling from AWS
  Secrets Manager, with the per-tenant KMS key (§8).
- Add `storageClassName: gp3` to every `volumeClaimTemplate` (EBS CSI driver).
- Set `ALLOWED_ORIGINS` / `APP_BASE_URL` to the tenant's real domain — this is
  the same class of bug as the `[[ws-origin-gate]]` 1006 issue: a missing live
  origin silently breaks `/ws`.

---

## 5. Data layer — the decision that drives cost and ops

Per tenant, three stores. For each, "managed AWS" vs "self-managed in-cluster":

### Postgres → **RDS** (decided)
Low row volume (tier lookups, billing). `db.t4g.small` Multi-AZ is plenty for a
single tenant. Managed PITR + TLS + the `verify-full` recipe already documented.
No reason to self-manage.

### Valkey cache → **ElastiCache** (recommended) or in-cluster StatefulSet
Cache is evictable; loss is harmless. ElastiCache removes ops. In-cluster is
cheaper for small tenants. **Lever:** Helm value `cache.mode: elasticache|incluster`.

### Valkey stream (trade-critical) → **keep the Sentinel StatefulSet** (recommended)
`k8s/valkey-stream.yaml` already encodes `noeviction` + `appendfsync always` +
Sentinel failover. This is the path that must not silently drop idempotency
keys / order intents. ElastiCache Redis Multi-AZ is a valid alternative but
changes the client-side discovery (Sentinel vs configuration endpoint) — keep
self-managed first to avoid re-validating the trade path.

### Cassandra → **the big fork** (needs a decision before IaC)

| Option | Pros | Cons |
| --- | --- | --- |
| **Self-managed StatefulSet** (as in `k8s/epochalquant.yaml`) | Identical to today; no code changes; cheapest | You own compaction, repair, tombstones (`CAPACITY_REPORT` §4), backups, node sizing per tenant |
| **Amazon Keyspaces** (managed Cassandra-compatible) | No ops, serverless scaling, IAM auth | Not 100% CQL-compatible (lightweight transactions, some `BATCH`, `TRUNCATE`, materialized views differ); per-request pricing can surprise; needs a compatibility audit of the bot's CQL |

**Recommendation:** for the **first** business tenant, run a **self-managed
Cassandra StatefulSet** (3 nodes, RF=3, anti-affinity across AZs) — zero code
risk, and the migration playbook already exists in `k8s/epochalquant.yaml`
(comment block, `sstableloader`). Run a **parallel Keyspaces compatibility
audit** of the backend's CQL as a fast-follow; if it passes, Keyspaces becomes
the low-ops default for tenant #2+. Don't block tenant #1 on it.

> A self-managed 3-node Cassandra per tenant is the single largest cost line
> (~3× the compute of everything else combined). For small business tenants,
> RF=3 single-AZ or even a 1-node Cassandra (matching today's single-VPS RF=1)
> may be acceptable contractually — make replica count a Helm value.

---

## 6. Networking, egress, and the Binance WS limit (don't miss this)

`CAPACITY_REPORT.md` flags: **Binance allows 1,024 WS connections per source
IP, not per backend.** Timeframe aggregation cuts each tenant to ~30–50 WS, so
dozens of tenants fit under one NAT egress IP. But for a *dedicated* tenant the
clean answer is a **dedicated egress identity**:

- Per-tenant **NAT Gateway** (or a small egress proxy) so each tenant has its
  own outbound IP toward Binance/exchange APIs. This isolates rate-limit blast
  radius and lets a tenant's exchange IP-allowlist point at a stable address.
- Cheaper shared alternative: one NAT, and rely on aggregation keeping the
  aggregate WS count well under 1,024. Document the tenant count ceiling.

Other networking:

- **ALB Ingress per tenant** (or one shared ALB with host-based routing) →
  `tenant.example.com`, ACM TLS, HTTP→HTTPS redirect (replaces the Traefik
  layer described in `OPERATIONS.md`'s defense diagram). Re-implement the
  per-IP rate limits there (ALB + WAF rate rules, or keep the in-app Governor
  limits in the frontend, which travel with the code).
- **NetworkPolicy default-deny** + explicit egress allowlist (Binance, chain
  RPCs, Stripe, Resend, KMS, Secrets Manager).

---

## 7. Provisioning flow — "make custom infra easier"

This is the actual product of the business tier: a **tenant = a values file +
one pipeline run**.

```
tenants/
  acme-corp/
    tenant.yaml          # the entire definition of this tenant
charts/
  epochalquant/          # one Helm chart, all services, templated
    values.schema.json   # validates every tenant.yaml
terraform/
  modules/
    tenant-cloud/        # RDS, KMS key, Secrets Manager, NAT, ACM cert, Route53
  shared/
    eks-cluster/         # the shared EKS cluster, node groups, controllers
```

A single `tenant.yaml` declares everything that varies:

```yaml
tenant:
  id: acme-corp
  domain: trade.acme.example.com
  isolation: namespace            # namespace | nodegroup | cluster
  region: us-east-1
sizing:
  backend: { minReplicas: 2, maxReplicas: 6 }
  cassandra: { replicas: 3, storage: 50Gi }
  egress: dedicated-nat           # dedicated-nat | shared-nat
data:
  postgres: rds                   # rds | incluster
  cache: elasticache              # elasticache | incluster
  stream: incluster-sentinel
features:
  telegram: false
  discord: false
billing: { stripe: true, crypto: false }
```

**Onboarding pipeline (idempotent, one command per tenant):**

1. `terraform apply -var-file=tenants/acme-corp/tenant.yaml` — creates the
   tenant's cloud resources (KMS key, RDS, Secrets Manager entries, NAT, ACM,
   Route53 record, IRSA role).
2. **Secret generation** — generate `MASTER_ENCRYPTION_KEY` (32-byte, KMS-
   encrypted), JWT keypair, exchange/Resend/Stripe secrets → AWS Secrets
   Manager under `epochalquant/acme-corp/*`. **Never** rendered into Git or an
   image (`COMMERCIAL_READINESS.md` §1/§5).
3. `helm upgrade --install acme-corp charts/epochalquant -f tenants/acme-corp/tenant.yaml`
   — creates the namespace, quotas, NetworkPolicies, ExternalSecrets, all
   Deployments/StatefulSets, HPAs, Ingress.
4. **Schema migration** — run the bot's `migrations/` against the tenant's
   fresh Cassandra + RDS (init Job in the chart).
5. **Smoke check** — `/health` on backend + frontend, one synthetic login,
   one `/ws` connect (catches the ALLOWED_ORIGINS class of bug).

De-provisioning is the reverse: `helm uninstall` + `terraform destroy
-var-file=…`, with a backup-export Job gated in front of it (never destroy a
tenant's data without an exported snapshot first — same rule as
`OPERATIONS.md`'s "look before you overwrite").

---

## 8. Secrets & encryption (closes a readiness gap)

Single-tenant makes per-tenant keys natural — turn that into the design:

- **One KMS CMK per tenant.** The tenant's `MASTER_ENCRYPTION_KEY` is generated
  per tenant and stored KMS-encrypted in Secrets Manager. A compromise of one
  tenant's key never touches another's customer exchange keys.
- **External Secrets Operator** syncs Secrets Manager → k8s Secret in the
  tenant namespace; pods read via env (as today). No plaintext in manifests,
  closing the `k8s/epochalquant.yaml` placeholder-secret warning.
- **IRSA**: the tenant's backend service account assumes an IAM role scoped to
  *only* that tenant's KMS key + Secrets Manager path. RBAC + NetworkPolicy
  prevent cross-namespace secret reads.
- Fast-follow (tracked in `COMMERCIAL_READINESS.md` §1): KMS-backed **envelope
  encryption + per-tenant data keys + `key_version` column** and HKDF on the
  hot path. The per-tenant CMK here is the foundation that makes that envelope
  scheme drop-in.

---

## 9. Sizing & cost (rough, per tenant)

From `CAPACITY_REPORT.md`: ~150 KiB/active bot, ~30–50 shared WS, CPU is not the
wall until thousands of bots. A single business tenant is typically **far**
smaller than the 3,000-bot stress test, so the floor is set by the data layer,
not the engine.

| Component | Small tenant (≤500 bots) | Larger tenant (≤3k bots) |
| --- | --- | --- |
| backend | 2× (0.5 vCPU / 1 Gi) | 2–6× (1 vCPU / 2 Gi) HPA |
| frontend / agent | 1× each, small | same |
| RDS Postgres | db.t4g.small Multi-AZ | db.t4g.medium |
| Cassandra | 1–3 nodes × (2 vCPU / 4 Gi) | 3 nodes × (2 vCPU / 8 Gi) |
| Valkey cache + stream | ElastiCache small + 3-node Sentinel | same |
| EKS control plane | shared (amortized) | shared |
| **Indicative AWS $/mo** | **~$250–450** | **~$700–1,200** |

Cassandra dominates. If many tenants stay small, Amazon Keyspaces or a shared-
but-namespaced Cassandra-as-a-service (with per-tenant keyspace) could cut this
materially — at the cost of the isolation guarantee. Flag as a pricing decision
tied to the contractual isolation promise.

> These are planning numbers to size the business-tier price floor, not a quote.
> A real cost run needs the target region, isolation tier, and Cassandra choice.

---

## 10. Phased rollout

**Phase 0 — Foundations (no tenant yet).**
Shared EKS cluster via Terraform; install AWS Load Balancer Controller, EBS CSI,
External Secrets Operator, metrics-server (HPA), cluster-autoscaler/Karpenter.
Harden `k8s/` manifests into the `charts/epochalquant` Helm chart (real tags,
ingress, ESO secrets, gp3, quotas, NetworkPolicy).

**Phase 1 — First tenant, self-managed data.**
Cassandra StatefulSet + RDS + Sentinel Valkey. Stand up one real (or internal)
tenant end-to-end via the §7 pipeline. Prove backup/restore and the smoke
checks. This validates the whole provisioning flow on the lowest-risk data path.

**Phase 2 — Lower the ops floor.**
Run the Amazon Keyspaces CQL-compatibility audit against the backend; if green,
make Keyspaces + ElastiCache the default for new tenants. Add per-tenant
dashboards/alerts (carry over the five questions from `OPERATIONS.md`).

**Phase 3 — Self-service & scale.**
CI (GitHub Actions — `COMMERCIAL_READINESS.md` §6 notes none exists) builds and
pushes images and runs `helm upgrade` per tenant on merge. Tenant onboarding
becomes a PR adding a `tenants/<id>/tenant.yaml`.

---

## 11. Open decisions (need answers before IaC)

1. **Cassandra: self-managed StatefulSet vs Amazon Keyspaces** for tenant #1.
   (Recommendation: self-managed first, audit Keyspaces in parallel — §5.)
2. **Region(s)** and whether any tenant needs data residency (EU/LATAM markets
   are implied in `COMMERCIAL_READINESS.md` §4) → drives cluster placement.
3. **Egress:** dedicated NAT per tenant vs shared NAT + aggregation ceiling (§6).
4. **Isolation default:** namespace vs node-group as the baseline business tier.
5. **CI ownership:** is Phase 3 GitHub Actions in scope now, or manual `helm`
   per tenant until volume justifies it?
6. **Telegram/Discord** per tenant — default off unless a tenant asks?

---

## 12. Next steps if this design is approved

1. Resolve §11 (especially Cassandra + region + isolation default).
2. Scaffold `terraform/shared/eks-cluster` and `terraform/modules/tenant-cloud`.
3. Refactor `k8s/epochalquant.yaml` + `k8s/valkey-stream.yaml` into the
   `charts/epochalquant` Helm chart with a `values.schema.json`.
4. Write the onboarding pipeline (§7) as a single `make tenant TENANT=acme-corp`
   wrapper over terraform + secret-gen + helm + migrate + smoke.
5. Dry-run the whole flow against an internal tenant before the first paying one.
</content>
</invoke>

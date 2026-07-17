# Enterprise Dedicated Infrastructure — Hetzner Kubernetes

**Status:** Scaffolding, nothing provisioned. **Decision (2026-07-03):**
dedicated Enterprise tenants run on **one k3s cluster on Hetzner Cloud**
instead of the AWS EKS plan. [`BUSINESS_TIER_INFRA.md`](BUSINESS_TIER_INFRA.md)
remains the architecture reference (isolation model, sizing, secrets rationale);
this doc is the Hetzner-specific delta + runbook.

Why Hetzner: ~4–6× cheaper per vCPU/GB than EKS+RDS+ElastiCache, EU data
residency by default, stable per-node public IPs (useful for the Binance
per-IP WS limit), and we already operate the shared platform on plain VPSes —
k3s is closer to that operational model than EKS.

What we give up vs EKS and how it's covered:

| EKS piece | Hetzner replacement |
|---|---|
| Managed control plane | k3s server, embedded etcd snapshots every 6h (`--etcd-snapshot-schedule-cron`), snapshot copies shipped off-node |
| KMS per-tenant key | App-level envelope encryption already does per-tenant DEKs (`MASTER_ENCRYPTION_KEYS` keyring + `tenant_data_keys`); the tenant's KEK lives only in its namespace Secret |
| Secrets Manager + ESO | sops/age-encrypted `tenants/<id>/secrets.yaml` in a private ops repo, applied as the `epochalquant-secrets` k8s Secret (`externalSecrets.enabled: false`) |
| RDS / ElastiCache | in-cluster Postgres/Valkey (`data.postgres: incluster` etc.) on `hcloud-volumes` CSI storage + nightly `pg_dump` to Hetzner Storage Box |
| ALB + ACM | ingress-nginx behind an hcloud Load Balancer + cert-manager (Let's Encrypt) — chart `ingress.controller: nginx` |
| IRSA | not needed (no AWS APIs in the data path) |

## Layout

```
terraform/shared/hetzner-cluster/   the ONE cluster: network, firewall,
                                    k3s server + workers (cloud-init join)
charts/epochalquant/                unchanged chart; ingress.controller=nginx
                                    + storageClassName=hcloud-volumes per tenant
tenants/_example-hetzner/tenant.yaml  copy per tenant
```

## One-time: cluster bootstrap

```bash
export HCLOUD_TOKEN=...   # read+write project token
cd terraform/shared/hetzner-cluster
terraform init && terraform apply \
  -var ssh_public_key="$(cat ~/.ssh/eq_ops.pub)" \
  -var 'allowed_admin_cidrs=["<office-or-vpn-ip>/32"]'

# kubeconfig
ssh root@$(terraform output -raw control_plane_ipv4) cat /etc/rancher/k3s/k3s.yaml \
  | sed "s/127.0.0.1/$(terraform output -raw control_plane_ipv4)/" > ~/.kube/eq-hetzner
export KUBECONFIG=~/.kube/eq-hetzner
```

Then the in-cluster addons (order matters):

```bash
# 1. hcloud cloud-controller-manager (LBs, node lifecycle)
kubectl -n kube-system create secret generic hcloud \
  --from-literal=token=$HCLOUD_TOKEN \
  --from-literal=network=$(terraform output -raw network_id)
helm repo add hcloud https://charts.hetzner.cloud
helm install hccm hcloud/hcloud-cloud-controller-manager -n kube-system \
  --set networking.enabled=true

# 2. hcloud CSI -> StorageClass "hcloud-volumes"
helm install hcloud-csi hcloud/hcloud-csi -n kube-system

# 3. ingress-nginx (Service LoadBalancer -> hcloud LB)
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx -n ingress-nginx \
  --create-namespace \
  --set controller.service.annotations."load-balancer\.hetzner\.cloud/location"=fsn1 \
  --set controller.service.annotations."load-balancer\.hetzner\.cloud/use-private-ip"=true

# 4. cert-manager + Let's Encrypt issuer
helm repo add jetstack https://charts.jetstack.io
helm install cert-manager jetstack/cert-manager -n cert-manager \
  --create-namespace --set crds.enabled=true
kubectl apply -f - <<'EOF'
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata: { name: letsencrypt-prod }
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: ops@epochalquant.com
    privateKeySecretRef: { name: letsencrypt-prod-account }
    solvers:
      - http01: { ingress: { ingressClassName: nginx } }
EOF
```

## Per tenant

```bash
ID=acme-corp
cp -r tenants/_example-hetzner tenants/$ID   # edit id/domain/tag/sizing

# Secrets: create once, encrypt with sops+age, commit ONLY the encrypted file
# to the private ops repo (never this repo). Keys per chart externalsecret.yaml:
# JWT_*, MASTER_ENCRYPTION_KEY, RESEND_API_KEY, STRIPE_* if billing.stripe.
sops -d tenants/$ID/secrets.yaml | kubectl apply -f -   # -> epochalquant-secrets

helm upgrade --install $ID charts/epochalquant \
  -n $ID --create-namespace -f tenants/$ID/tenant.yaml

# DNS: A record tenant domain -> ingress-nginx hcloud LB IP. cert-manager
# issues the cert on first reconcile; smoke-test /health + login + one paper bot.
```

Point the customer's org at the stack: dedicated tenants are **whole isolated
deployments with their own domain** — users log in there directly, so no
gateway routing changes are needed on the shared platform. Mark the account in
the shared platform via `enterprise_config` (`custom_infra` / `dedicated_execution`)
so support and billing know the tenant is dedicated.

## Capacity & cost sketch (2026-07 list prices)

- cpx31 control plane (~€16/mo) + 2× cpx41 workers (~€31/mo each) + LB11
  (~€6/mo) ≈ **€84/mo** for a cluster that holds ~4 dedicated tenants at the
  CAPACITY_REPORT.md per-tenant footprint — vs ~$450+/mo for the EKS baseline.
- One worker per tenant (labels + nodeSelector, `tenant.isolation: nodegroup`)
  when a contract requires it; the chart already passes through nodeSelector
  via the nodegroup isolation mode.

## Open items before first real tenant

- [ ] Pin `k3s_channel` to an exact version; document the upgrade cadence.
- [ ] Off-node backup target (Hetzner Storage Box) for etcd snapshots + pg_dump.
- [ ] sops/age key custody (who holds the age private key; break-glass copy).
- [ ] Load-test one tenant namespace on cpx41 against CAPACITY_REPORT.md numbers.
- [ ] Monitoring: reuse the shared platform's Prometheus stack or per-cluster
      kube-prometheus-stack (leaning per-cluster, alerts to the same channel).

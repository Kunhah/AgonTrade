# One shared k3s cluster on Hetzner Cloud; dedicated tenants are isolated as
# namespaces by the epochalquant Helm chart (charts/epochalquant), exactly as
# on the EKS design — only the substrate changes. Differences vs EKS worth
# knowing before you apply:
#   - No managed control plane: the k3s server node is ours to patch/back up
#     (k3s embedded etcd snapshots to a Hetzner volume).
#   - No KMS/Secrets Manager: tenant secrets are sops/age-encrypted in
#     tenants/<id>/secrets.yaml and applied as a k8s Secret; the app-level
#     per-tenant envelope encryption (MASTER_ENCRYPTION_KEYS keyring) is
#     unchanged and carries the isolation guarantee.
#   - No ALB/ACM: ingress-nginx (hcloud Load Balancer via the cloud controller
#     manager) + cert-manager/Let's Encrypt. The Helm chart's
#     `ingress.controller: nginx` mode renders the right annotations.
#   - Egress IPs are the node IPs (stable per server) — relevant to the
#     Binance per-IP WS limit; one dedicated tenant per worker keeps this
#     clean, or attach a Floating IP per tenant if co-scheduling.

resource "hcloud_ssh_key" "ops" {
  name       = "${var.cluster_name}-ops"
  public_key = var.ssh_public_key
}

resource "hcloud_network" "cluster" {
  name     = "${var.cluster_name}-net"
  ip_range = "10.42.0.0/16"
}

resource "hcloud_network_subnet" "nodes" {
  network_id   = hcloud_network.cluster.id
  type         = "cloud"
  network_zone = var.network_zone
  ip_range     = "10.42.1.0/24"
}

# Shared token the agents use to join the server.
resource "random_password" "k3s_token" {
  length  = 48
  special = false
}

resource "hcloud_firewall" "cluster" {
  name = "${var.cluster_name}-fw"

  # SSH + k8s API only from admin CIDRs.
  dynamic "rule" {
    for_each = length(var.allowed_admin_cidrs) > 0 ? [22, 6443] : []
    content {
      direction  = "in"
      protocol   = "tcp"
      port       = tostring(rule.value)
      source_ips = var.allowed_admin_cidrs
    }
  }

  # HTTP/HTTPS to the ingress (the hcloud LB targets node ports, but keeping
  # 80/443 open node-level also supports a hostPort fallback).
  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "80"
    source_ips = ["0.0.0.0/0", "::/0"]
  }
  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "443"
    source_ips = ["0.0.0.0/0", "::/0"]
  }
}

locals {
  server_user_data = <<-CLOUDINIT
    #cloud-config
    package_update: true
    runcmd:
      - |
        curl -sfL https://get.k3s.io | \
          INSTALL_K3S_CHANNEL=${var.k3s_channel} \
          K3S_TOKEN=${random_password.k3s_token.result} \
          sh -s - server \
            --disable traefik \
            --disable servicelb \
            --disable-cloud-controller \
            --kubelet-arg cloud-provider=external \
            --node-ip "$(hostname -I | tr ' ' '\n' | grep '^10\.42\.' | head -1)" \
            --tls-san "$(curl -s http://169.254.169.254/hetzner/v1/metadata/public-ipv4)" \
            --etcd-snapshot-schedule-cron "0 */6 * * *" \
            --etcd-snapshot-retention 28
  CLOUDINIT

  agent_user_data = <<-CLOUDINIT
    #cloud-config
    package_update: true
    runcmd:
      - |
        curl -sfL https://get.k3s.io | \
          INSTALL_K3S_CHANNEL=${var.k3s_channel} \
          K3S_URL=https://${hcloud_server_network.server.ip}:6443 \
          K3S_TOKEN=${random_password.k3s_token.result} \
          sh -s - agent \
            --kubelet-arg cloud-provider=external \
            --node-ip "$(hostname -I | tr ' ' '\n' | grep '^10\.42\.' | head -1)"
  CLOUDINIT
}

resource "hcloud_server" "control_plane" {
  name         = "${var.cluster_name}-cp-1"
  server_type  = var.control_plane_type
  image        = "ubuntu-24.04"
  location     = var.location
  ssh_keys     = [hcloud_ssh_key.ops.id]
  firewall_ids = [hcloud_firewall.cluster.id]
  user_data    = local.server_user_data

  labels = { role = "control-plane", cluster = var.cluster_name }

  lifecycle {
    ignore_changes = [user_data] # cloud-init runs once; changes mean node replacement, do it deliberately
  }
}

resource "hcloud_server_network" "server" {
  server_id  = hcloud_server.control_plane.id
  network_id = hcloud_network.cluster.id
  ip         = "10.42.1.2"
}

resource "hcloud_server" "worker" {
  count        = var.worker_count
  name         = "${var.cluster_name}-worker-${count.index + 1}"
  server_type  = var.worker_type
  image        = "ubuntu-24.04"
  location     = var.location
  ssh_keys     = [hcloud_ssh_key.ops.id]
  firewall_ids = [hcloud_firewall.cluster.id]
  user_data    = local.agent_user_data

  labels = { role = "worker", cluster = var.cluster_name }

  depends_on = [hcloud_server_network.server]

  lifecycle {
    ignore_changes = [user_data]
  }
}

resource "hcloud_server_network" "workers" {
  count      = var.worker_count
  server_id  = hcloud_server.worker[count.index].id
  network_id = hcloud_network.cluster.id
}

# Post-apply, in-cluster (see docs/HETZNER_DEDICATED_INFRA.md for exact commands):
#   1. hcloud-cloud-controller-manager (Load Balancers + node lifecycle)
#   2. hcloud-csi (Volumes -> StorageClass "hcloud-volumes")
#   3. ingress-nginx (Service type LoadBalancer -> hcloud LB)
#   4. cert-manager + a letsencrypt ClusterIssuer
# These are helm/kubectl steps rather than Terraform so the cluster bootstrap
# stays a single apply without a kubernetes provider chicken-and-egg.

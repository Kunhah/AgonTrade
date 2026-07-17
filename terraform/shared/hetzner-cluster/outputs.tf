output "control_plane_ipv4" {
  description = "Public IPv4 of the k3s server. Fetch the kubeconfig with: ssh root@<ip> cat /etc/rancher/k3s/k3s.yaml (then rewrite 127.0.0.1 to this IP)."
  value       = hcloud_server.control_plane.ipv4_address
}

output "worker_ipv4s" {
  description = "Public IPv4s of the workers — these are the tenants' egress IPs (Binance per-IP WS limit planning)."
  value       = hcloud_server.worker[*].ipv4_address
}

output "network_id" {
  description = "Private network id (pass to the hcloud CCM/CSI deployments)."
  value       = hcloud_network.cluster.id
}

output "k3s_token" {
  description = "Join token for adding workers out-of-band."
  value       = random_password.k3s_token.result
  sensitive   = true
}

#!/bin/bash
set -euo pipefail
systemctl enable --now amazon-ssm-agent
version=v1.34.6+k3s1
base="https://github.com/k3s-io/k3s/releases/download/$version"
cd "$(mktemp -d)"
for f in k3s sha256sum-amd64.txt; do
  curl --retry 5 -fsSL "$base/$f" -o "$f"
done
grep -E '  k3s$' sha256sum-amd64.txt | sha256sum -c -
install -m755 k3s /usr/local/bin/k3s
ln -sf /usr/local/bin/k3s /usr/local/bin/kubectl
cat >/etc/systemd/system/k3s.service <<'UNIT'
[Unit]
After=network-online.target
Wants=network-online.target
[Service]
Type=notify
ExecStart=/usr/local/bin/k3s server --secrets-encryption --write-kubeconfig-mode=600
Restart=always
RestartSec=10
Delegate=yes
KillMode=process
LimitNOFILE=1048576
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now k3s

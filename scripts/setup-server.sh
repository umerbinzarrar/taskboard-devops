nano setup-server.sh
# paste the script below, save with Ctrl+O, Enter, then exit with Ctrl+X
bash setup-server.sh
#!/usr/bin/env bash
# Prepares an Amazon Linux 2023 EC2 instance for the TaskBoard project.
# Works on a fresh instance and on one from earlier labs: every tool is checked first,
# installed if it is missing, and updated if it is already there.
# Run it as ec2-user:  bash setup-server.sh
set -euo pipefail
 
say() { printf '\n=== %s ===\n' "$*"; }
have() { command -v "$1" > /dev/null 2>&1; }
 
if ! grep -q 'Amazon Linux' /etc/os-release; then
  echo "This script is written for Amazon Linux 2023." >&2
  exit 1
fi
 
say "Updating installed packages"
sudo dnf -y update
 
say "Swap (4 GB)"
if [ -n "$(swapon --show --noheadings)" ]; then
  echo "Swap already on:"; swapon --show
else
  sudo dd if=/dev/zero of=/swapfile bs=128M count=32 status=none
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile > /dev/null
  sudo swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile swap swap defaults 0 0' | sudo tee -a /etc/fstab > /dev/null
  echo "Swap created"
fi
 
say "Git and socat"
sudo dnf install -y git socat
 
say "Java 21"
if have java && grep -q 'version "21' <<< "$(java -version 2>&1)"; then
  echo "Java 21 already installed"
else
  sudo dnf install -y java-21-amazon-corretto fontconfig
  # Make Java 21 the default if an older Java from earlier labs is present.
  JAVA21=$(ls -d /usr/lib/jvm/java-21-amazon-corretto*/bin/java | head -1)
  sudo alternatives --set java "$JAVA21"
fi
 
say "Docker"
if have docker; then
  echo "Docker already installed (updated with the system packages above)"
else
  sudo dnf install -y docker
fi
sudo systemctl enable --now docker
 
say "Jenkins (LTS)"
# Jenkins changed its repository and signing key in January 2026 (rpm-stable, jenkins.io-2026.key).
# Installing them on an older instance too keeps "dnf update" working for Jenkins.
sudo wget -q -O /etc/yum.repos.d/jenkins.repo https://pkg.jenkins.io/rpm-stable/jenkins.repo
sudo rpm --import https://pkg.jenkins.io/rpm-stable/jenkins.io-2026.key
if rpm -q jenkins > /dev/null 2>&1; then
  sudo dnf upgrade -y jenkins
else
  sudo dnf install -y jenkins
fi
sudo systemctl daemon-reload
sudo systemctl enable jenkins
 
say "Docker group for jenkins and ec2-user"
sudo usermod -aG docker jenkins
sudo usermod -aG docker ec2-user
sudo systemctl restart jenkins
 
say "kubectl"
KUBECTL_LATEST=$(curl -Ls https://dl.k8s.io/release/stable.txt)
KUBECTL_CURRENT=$(have kubectl && kubectl version --client 2>/dev/null | awk '/Client Version/ {print $3}' || true)
if [ "$KUBECTL_CURRENT" = "$KUBECTL_LATEST" ]; then
  echo "kubectl $KUBECTL_CURRENT is the latest"
else
  curl -sLo /tmp/kubectl "https://dl.k8s.io/release/${KUBECTL_LATEST}/bin/linux/amd64/kubectl"
  sudo install -o root -g root -m 0755 /tmp/kubectl /usr/local/bin/kubectl
  rm /tmp/kubectl
  echo "kubectl ${KUBECTL_CURRENT:-not installed} -> $KUBECTL_LATEST"
fi
 
say "Minikube"
MINIKUBE_URL=https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
# update-check prints "CurrentVersion: vX" and "LatestVersion: vY"; up to date when both match.
MINIKUBE_VERSIONS=$(have minikube && minikube update-check 2>/dev/null | awk '{print $2}' | sort -u || true)
if have minikube && [ -n "$MINIKUBE_VERSIONS" ] && [ "$(wc -l <<< "$MINIKUBE_VERSIONS")" -eq 1 ]; then
  echo "Minikube $(minikube version --short) is the latest"
else
  curl -sLo /tmp/minikube "$MINIKUBE_URL"
  sudo install /tmp/minikube /usr/local/bin/minikube
  rm /tmp/minikube
  echo "Minikube installed: $(minikube version --short)"
fi
 
say "Helm"
# The official script installs Helm, or says it is already the latest version.
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
 
say "Summary"
printf '%-10s %s\n' "Java" "$(java -version 2>&1 | head -1)"
printf '%-10s %s\n' "Git" "$(git --version)"
printf '%-10s %s\n' "Docker" "$(docker --version)"
printf '%-10s %s\n' "Jenkins" "$(rpm -q jenkins)"
printf '%-10s %s\n' "kubectl" "$(kubectl version --client 2>/dev/null | head -1)"
printf '%-10s %s\n' "Minikube" "$(minikube version --short)"
printf '%-10s %s\n' "Helm" "$(helm version --short)"
printf '%-10s %s\n' "socat" "$(socat -V | sed -n 2p)"
echo
systemctl is-active docker jenkins
id jenkins
echo
echo "Done. Log out and back in once, so ec2-user can use docker without sudo."

#!/usr/bin/env bash
# Makes the Minikube NodePorts reachable on the EC2 host's own ports, so a browser
# can open them: 30080 TaskBoard, 30030 Grafana, 30090 Prometheus, 30089 Locust.
# Safe to run again: ports that are already forwarded are skipped.
set -u
MINIKUBE_IP=$(minikube ip)
for port in 30080 30030 30090 30089; do
  if pgrep -f "socat TCP-LISTEN:${port}," > /dev/null; then
    echo "Port ${port} is already forwarded"
  else
    # JENKINS_NODE_COOKIE stops Jenkins from killing the forwarder when the build ends.
    JENKINS_NODE_COOKIE=dontKillMe setsid nohup socat "TCP-LISTEN:${port},fork,reuseaddr" "TCP:${MINIKUBE_IP}:${port}" > /dev/null 2>&1 &
    echo "Forwarding host port ${port} -> ${MINIKUBE_IP}:${port}"
  fi
done

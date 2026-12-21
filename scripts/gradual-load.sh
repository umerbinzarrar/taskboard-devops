#!/usr/bin/env bash
# Raises the load on the web service step by step and prints the HPA after every 30 s.
# Each step adds one load-generator pod (a loop of HTTP requests to the web service).
set -euo pipefail
NS=taskboard
STEP_SECONDS=${STEP_SECONDS:-120}
 
for pods in 1 2 3 4; do
  kubectl -n "$NS" scale deployment load-generator --replicas="$pods"
  echo "=== $(date +%T)  load-generator pods: $pods ==="
  for ((t = 0; t < STEP_SECONDS; t += 30)); do
    kubectl -n "$NS" get hpa web --no-headers
    sleep 30
  done
done
 
echo "=== $(date +%T)  peak load reached; pods now: ==="
kubectl -n "$NS" get pods -l app=web
echo "Stop the load with: kubectl -n $NS scale deployment load-generator --replicas=0"

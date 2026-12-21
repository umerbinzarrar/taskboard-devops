#!/usr/bin/env bash
# Sends one request per half second to TaskBoard and prints the HTTP status, the
# version and the pod that answered. Use it during pod failures and rolling updates.
URL=${1:-http://localhost:30080/health}
while true; do
  body=$(curl -s -m 2 -w ' %{http_code}' "$URL" || echo ' 000')
  echo "$(date +%T) ${body}"
  sleep 0.5
done

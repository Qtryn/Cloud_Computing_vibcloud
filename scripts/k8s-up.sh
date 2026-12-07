#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${KUBE_CONTEXT:?Set KUBE_CONTEXT explicitly to your intended cluster}"
k(){ kubectl --context "$KUBE_CONTEXT" "$@"; }
test -f .env || { echo 'Copy .env.example to .env and change credentials'; exit 1; }
k create namespace vibration --dry-run=client -o yaml | k apply -f -
k -n vibration create secret generic vibration-secrets --from-env-file=.env --dry-run=client -o yaml | k apply -f -
k apply -f deploy/k8s/01-infra.yaml
k apply -f deploy/k8s/02-init.yaml
k -n vibration wait --for=condition=complete job/topics job/buckets --timeout=600s
k apply -f deploy/k8s/03-apps.yaml
k apply -f deploy/k8s/network-policy.yaml
k -n vibration rollout status deployment/bridge --timeout=180s
k -n vibration scale deployment/vib-sim --replicas=10

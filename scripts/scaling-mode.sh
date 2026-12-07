#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${KUBE_CONTEXT:?Set KUBE_CONTEXT}"
k(){ kubectl --context "$KUBE_CONTEXT" -n vibration "$@"; }
case "${1:-}" in
 fixed|hpa|keda) ;;
 *) echo 'usage: scaling-mode.sh fixed|hpa|keda'; exit 1;;
esac
if k api-resources --api-group=keda.sh -o name | grep -q '^scaledobjects'; then k delete scaledobject processor-lag --ignore-not-found --wait; fi
k delete hpa processor-cpu keda-hpa-processor-lag --ignore-not-found --wait
k scale deployment processor --replicas=1
case "$1" in hpa) k apply -f deploy/k8s/hpa.yaml;; keda) k apply -f deploy/k8s/keda.yaml;; esac

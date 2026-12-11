# VibCloud — Cloud-native vibration monitoring

Cloud Computing mini-project | Edge AI + event streaming + elasticity + model lifecycle.

See [project status](docs/PROJECT_STATUS.md) for verified gates, [audit findings](docs/AUDIT_REPORT.md) for the starter baseline, and [the implementation plan](docs/IMPLEMENTATION_PLAN.md) for the next gates.

## Start here

Follow the [Windows setup](docs/SETUP_WINDOWS.md) or [Linux setup](docs/SETUP_LINUX.md). Run these commands with the project interpreter from the repository root.

```sh
python -m vibcloud.cli doctor
python -m vibcloud.cli test -q
python -m vibcloud.cli demo offline
```

### Demo without hardware (simulated UI)

```sh
python -m vibcloud.cli demo ui        # opens http://127.0.0.1:8050/ (loopback only)
```

Needs only numpy, no Docker, broker or board. It runs the real signal → axis33-v1 features → PCA detector code for 1–100 virtual devices, with fault injection, edge vs raw bandwidth, and a modelled Kafka lag / fixed / HPA / KEDA autoscaling view. The pipeline and scaling numbers come from a model (compressed timers, 4 s pod cold start): they are simulated evidence, not measurements.

The demo writes serialized synthetic message sizes to `results/local-offline/`. The simulator uses a shared PCA reconstruction model. TinyML training exports a separate dense autoencoder. See [architecture](docs/ARCHITECTURE.md), [experiments](docs/EXPERIMENTS.md), and [testing](docs/TESTING.md).

For the Colab dataset inventory, reviewed-session validation and holdout evaluation commands, see [dataset audit](docs/DATASET_AUDIT.md) and [reproducibility](docs/REPRODUCIBILITY.md).

The [synthetic demo](docs/DEMO_COMMANDS.md) and [academic report](reports/final/FINAL_REPORT.md) document the verified local deployment and its scope.

## Docker Compose (first cloud integration gate)

Linux/WSL2 with Docker Compose v2. Use a trusted development machine only. Suggested 8 cores / 16 GB RAM; tune after actual resource measurement. `.env` contains secrets; do not commit it. Broker is anonymous and host ports bound to localhost for this isolated prototype. Never expose it to the public Internet.

```sh
cp .env.example .env
# edit .env with private credentials
# start core stack and verify delivery
 python -m vibcloud.cli up
 python -m vibcloud.cli status
 python -m vibcloud.cli smoke
 python -m vibcloud.cli logs -f bridge processor
# Grafana: http://localhost:3000 (admin / GRAFANA_PASSWORD)
# MinIO console: http://localhost:9001
 docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group vibration-processor
# force controlled persistent synthetic anomalies with a separate one-off device
 docker compose run --rm -e DEVICE_ID=demo-fault -e FORCED_FAULT=imbalance vib-sim
# Ctrl-C after observing events
```

Telegram is dry-run without credentials. To test phone notification, configure your own bot token/chat ID in `.env` and recreate alert. Never paste credentials into logs. Compose alerts are ordinary HTTP, not serverless. `docker compose --profile raw up -d raw` adds raw-mode consumer; run `docker compose run --rm -e DEVICE_ID=raw-demo -e MODE=raw vib-sim`. Real-device access needs private LAN listener plus broker authentication; the default localhost-only binding will not work from ESP32.

## Kubernetes (second integration gate)

k3s on Linux VM or lab server; AWS EKS is an optional later portability target, not claimed deployment. For 100 simulator pods plus services use initial estimate 8 vCPU / 16 GB (or 12–16 vCPU / 32 GB preferred), storage 25+ GiB, inspect `kubectl describe node` allocatable pods and CPU/memory before scaling. If single node cannot fit, add agent node(s) or tune simulator. Single-replica Kafka/DB/storage are demo-grade, not HA. K3s default local-path volumes are node-bound. Install Metrics Server if absent, KEDA via official Helm chart (choose version compatible with cluster), optionally Knative Serving + compatible networking layer. For Knative, push app image to a reachable registry and update image references; local imported image alone may not work for tag resolution.

```sh
# explicitly select intended cluster (never run blindly against production)
export KUBE_CONTEXT=my-lab-context
kubectl --context "$KUBE_CONTEXT" get nodes
kubectl --context "$KUBE_CONTEXT" top nodes
# On a single-node k3s host, build and import application and object-storage images:
docker build -t vibcloud:0.1.0 .
docker build -t vibcloud-minio:RELEASE.2025-10-15T17-29-55Z deploy/minio
docker save vibcloud:0.1.0 vibcloud-minio:RELEASE.2025-10-15T17-29-55Z | sudo k3s ctr images import -
# multi-node: use registry or import every eligible node
bash scripts/k8s-up.sh
kubectl --context "$KUBE_CONTEXT" -n vibration port-forward svc/grafana 3000:3000
# in another terminal
bash scripts/scaling-mode.sh hpa
python scripts/benchmark.py --context "$KUBE_CONTEXT" --mode hpa --run hpa-trial1 --seconds 180
# drain backlog and reset workload before switching mode
bash scripts/scaling-mode.sh keda
python scripts/benchmark.py --context "$KUBE_CONTEXT" --mode keda --run keda-trial1 --seconds 180
python scripts/analyze_benchmark.py results/keda-trial1
```

Apply `deploy/k8s/knative.yaml` after checking Serving, networking and image access. Verify routing and observe the pod count reaching zero. Use one scaling controller per run in the `vibration` namespace. MinIO, InfluxDB and MQTT use cluster-internal services. See the [deployment guide](docs/DEPLOYMENT.md) for lab access.

## ML and edge

YOLO UNO diagnostic and capture targets use the vendor's GPIO11/12 I²C mapping. Verify the physical board before upload and collect independent reviewable sessions. See [hardware setup](docs/HARDWARE_SETUP.md), [data collection](docs/DATA_COLLECTION.md), and [the ML pipeline](docs/ML_PIPELINE.md).

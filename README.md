# VibCloud

**Cloud-Native Machinery Vibration Monitoring with TinyML and Event-Driven Autoscaling**

Cloud Computing (CO3143), Ho Chi Minh City University of Technology. Team members Nguyễn Hiếu, Nguyễn Lê Quang Trực and Nguyễn Quốc Thắng. Supervisor A/Prof. Thoai Nam.

VibCloud streams synthetic machinery-vibration events from logical edge devices through MQTT and Kafka to storage and monitoring. The project evaluates selective edge publication, event reconciliation across independent sinks, and the trade-offs between CPU-based and queue-based scaling.

[Final report PDF](reports/final/latex/VibCloud_CO3143_Final_Submission.pdf) · [LaTeX source](reports/final/latex) · [Verification](docs/FINAL_VERIFICATION.md) · [10-minute demo](docs/DEMO_GUIDE.md)

```mermaid
flowchart LR
    A[Synthetic devices and edge detection] --> B[Mosquitto MQTT]
    B --> C[MQTT-to-Kafka bridge]
    C --> K[Kafka topics]
    K --> P[Stream processor]
    P --> I[InfluxDB]
    P --> M[MinIO]
    I --> G[Grafana]
    P --> H[Alert service]
    H --> R[Redis cooldown]
```

## Quick start

Use Python 3.11 or 3.12, Docker with Linux containers and Compose v2, and a C++17 compiler for parity tests.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
./.venv/Scripts/python.exe -m scripts.demo --start --devices 10
```

**Linux or WSL**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements.txt
test -f .env || cp .env.example .env
.venv/bin/python -m scripts.demo --start --devices 10
```

Open Grafana at `http://localhost:3000` as `admin`, using `GRAFANA_PASSWORD` from your local `.env`. Leave Telegram credentials empty for dry-run. The demo generates its seeded fixture on first use. Development ports bind to loopback. The [demo commands](docs/DEMO_COMMANDS.md) cover verification, higher logical device counts and the offline dashboard.

## Results and reproduction

| Evidence | Result |
| --- | --- |
| Local Docker Compose | Both sinks matched 100, 500 and 1,000 event IDs at 10, 50 and 100 logical devices. [Evidence](reports/final/experiment_results/compose-ledger-verification.ndjson) |
| Serialized payload | On matched traces, PCA edge publication reduced payload bytes by 99.7% for normal operation and 14.8% for sustained misalignment. [CSV](reports/final/experiment_results/edge-cloud-payload.csv) |
| Host TinyML | The 5,880-byte INT8 model and the float32 model agreed on all 24 synthetic holdout decisions. Both scored F1 0.923. [Model bundle](models/synthetic-demo) · [Results](reports/final/experiment_results/synthetic-holdout.json) |
| Queue simulation | 18 baseline, 36 sensitivity and 6 fixed-capacity runs. On the I/O-bound profiles, the lag-based model reduced mean peak backlog from 2,436 to 216 versus one fixed worker. [Methods and tables](experiments/autoscaling/README.md) |

The synthetic dataset contains 6 sessions and 92 one-second, three-axis windows at 500 Hz. Regenerate the sessions and repeat model evaluation with the [reproduction guide](docs/REPRODUCIBILITY.md). To rerun the queue simulation, install its pinned dependencies and run the module:

```sh
python -m pip install -r experiments/autoscaling/requirements.txt
python -m experiments.autoscaling.run_all
```

## Repository map

| Path | Contents |
| --- | --- |
| [vibcloud](vibcloud), [scripts](scripts) | Streaming services, simulator, replay and demo |
| [deploy](deploy), [compose.yaml](compose.yaml) | Docker Compose configuration, Grafana and Kubernetes manifests |
| [firmware](firmware), [ml](ml) | YOLO UNO capture and diagnostics, host evaluation and model tooling |
| [experiments](experiments), [reports](reports), [results](results) | Queue simulation, final report and measured evidence |

For lab deployment, use the [Kubernetes setup](docs/DEPLOYMENT.md) and [exclusive scaling-mode protocol](docs/AUTOSCALING.md). The final report covers EKS/MSK as a reference deployment. Physical YOLO UNO validation is described in the [hardware guide](docs/HARDWARE_SETUP.md).

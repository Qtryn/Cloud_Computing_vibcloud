# VibCloud handover — 2026-12-11

The working demo uses synthetic vibration sessions and a local Docker Compose stack. Start from branch `handover/vibcloud-2026-12-11`. The `thang` branch contributed its simulated dashboard and Kafka volume path fix. The original teammate Colab artifact is still unlocated.

## Verified results

- 47 tests passed on Windows and Ubuntu WSL, including Python/C++ feature parity. YOLO UNO diagnostic and capture firmware built.
- The synthetic corpus has 6 sessions and 92 windows. Float32 and INT8 matched all 24 host holdout decisions, with F1 0.923 for both. The checked-in models are synthetic demo artifacts. The INT8 binary is 5,880 bytes.
- On local Compose, 100, 500 and 1,000 expected event IDs matched both InfluxDB and MinIO for 10, 50 and 100 logical devices. Grafana, DLQ delivery, processor restart recovery and alert dry-run were also verified.
- [Report PDF](reports/final/FINAL_REPORT.pdf) · [Test evidence](results/2026-12-11/README.md) · [Experiment data](reports/final/experiment_results) · [Dataset metadata](data/dataset_summary.json)

## Setup and demo

Install Git, Python 3.11 or 3.12, a C++17 compiler and Docker with Linux containers and Compose v2. Run the following in Bash on Linux or WSL. On native Windows, use `py -3.12 -m venv .venv` and replace `.venv/bin/python` with `./.venv/Scripts/python.exe`. In PowerShell create `.env` once with `Copy-Item .env.example .env`.

```sh
git clone --branch handover/vibcloud-2026-12-11 https://github.com/Qtryn/Cloud_Computing_vibcloud.git
cd Cloud_Computing_vibcloud
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements.txt
.venv/bin/python -m vibcloud.cli doctor
.venv/bin/python -m scripts.synthetic_dataset data/local-synthetic-demo
.venv/bin/python -m scripts.validate_dataset data/local-synthetic-demo/index.csv --allow-synthetic
test -f .env || cp .env.example .env
.venv/bin/python -m scripts.demo --start --sessions data/local-synthetic-demo --devices 10
```

Review the local settings in `.env` and leave Telegram credentials empty for dry-run. Generate the session directory once, then reuse it. The checked-in manifest describes the original audit. The generator uses the same seeded signal recipes and writes fresh timestamps in its sidecars. Open `http://localhost:3000` and select **Vibration monitoring**. Without Docker, run `python -m vibcloud.cli demo offline` for a payload report or `python -m vibcloud.cli demo ui` for the simulated dashboard on loopback. See the [demo commands](docs/DEMO_COMMANDS.md) and [reproduction guide](docs/REPRODUCIBILITY.md).

## Next tasks

1. **Colab and model qualification.** Locate the notebook or dataset, keep private recordings in approved storage, and audit the sessions before training or promoting any model.
2. **Board.** Attach YOLO UNO and MPU6050 as described in the [hardware guide](docs/HARDWARE_SETUP.md). Run `python -m scripts.list_devices` and `pio run -d firmware -e yolo_uno_diag -e yolo_uno_capture`. No serial device was detected in the verified run. Complete embedded TFLM replay and device model download, activation and rollback.
3. **Kubernetes.** Obtain the lab kubeconfig and confirm `kubectl --context CONTEXT get nodes` and `kubectl --context CONTEXT top nodes`. Run matched Fixed/HPA/KEDA trials using the [scaling protocol](docs/AUTOSCALING.md), then verify Knative. The Compose timings are from a fixed local stack.

# Demo commands

## Synthetic cloud demonstration

Start Docker in Linux-container mode. Create `.env` from `.env.example` and leave Telegram credentials empty for dry-run verification. Use the active project environment from the [setup guides](SETUP_WINDOWS.md) and [Linux setup](SETUP_LINUX.md).

```sh
python -m scripts.validate_dataset data/synthetic-demo/index.csv --allow-synthetic
python -m scripts.demo --start --devices 10
```

The output shows `Pipeline smoke passed` and separately identifies the two synthetic replays. Open `http://localhost:3000` and select `Vibration monitoring`. Repeat with `--devices 50` or `--devices 100` to change logical device count in one process. Compose uses fixed capacity. Use the [autoscaling protocol](AUTOSCALING.md) on a separate configured Kubernetes lab for the three controller strategies.

To retain a workload for comparisons, create a trace, then publish the exact file. Reuse the ledger file and score decisions across trials. Choose a fresh isolated trial environment or clear test state through the lab's approved procedure so previous deliveries do not contaminate completeness results.

```sh
python -m scripts.replay_dataset data/synthetic-demo/test-5-holdout.csv --experiment fixed-load --mode event --devices 100 --allow-synthetic --output data/fixed-load.ndjson
python -m scripts.replay_dataset --from-trace data/fixed-load.ndjson --experiment runner --publish --speed 12
```

For the verified Compose event workload, copy the ledger and verifier to the running processor container. The verifier compares the actual event IDs with both storage sinks.

```sh
docker compose cp scripts/verify_replay.py processor:/tmp/verify_replay.py
docker compose cp data/fixed-load.ndjson processor:/tmp/fixed-load.ndjson
docker compose exec -T processor python /tmp/verify_replay.py /tmp/fixed-load.ndjson fixed-load
```

## YOLO UNO

Run `python -m scripts.list_devices`, then `pio run -d firmware -e yolo_uno_diag -e yolo_uno_capture`. Follow the [hardware guide](HARDWARE_SETUP.md) for an authorized upload. Current firmware demonstrates diagnostic and capture builds. Run the synthetic cloud demo for the verified operating mode while embedded TFLM and sensor integration are pending.

Generate a model header for future TFLM integration with `python -m ml.export_embedded models/synthetic-demo models/synthetic-demo/model_candidate.h`. The command verifies the shipped Lite artifact and manifest and expects a new destination. The header has passed a C++17 syntax check on Ubuntu WSL.

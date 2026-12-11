# Ten-minute CO3143 demonstration

Before presenting, install the [project dependencies](../README.md) and create the local `.env`. Leave Telegram credentials empty. Docker can build images before the session if a network download would consume demo time.

| Time | Action | Expected output |
| --- | --- | --- |
| 0–1 min | Show the [architecture](../README.md). Explain edge filtering, MQTT, Kafka and separate sink writes. | Viewers can identify the producer, broker, queue and sinks. |
| 1–3 min | Run `python -m scripts.demo --start --devices 10`. | Pipeline smoke passes, InfluxDB persists an event and heartbeat, MinIO persists an event object and the alert runs in dry-run. Normal and misalignment traces are published. |
| 3–5 min | Open Grafana at `http://localhost:3000`, select **Vibration monitoring** and use a recent time range. Run `docker compose logs --tail 10 bridge processor`. | Recent vibration scores and processing records. Use the console smoke line to identify the archived event. |
| 5–7 min | Run `python -m scripts.demo --devices 50` or `--devices 100`. Show the [archived reconciliation](../reports/final/experiment_results/compose-ledger-verification.ndjson) and [payload CSV](../reports/final/experiment_results/edge-cloud-payload.csv). | New synthetic publications. The archived runs reconciled 100, 500 and 1,000 event IDs; payload reductions were 99.7% and 14.8% for the two traces. |
| 7–9 min | Run `python -m experiments.autoscaling.run_all` after installing the [experiment dependencies](../experiments/autoscaling/README.md). Display the [I/O-bound figure](../reports/final/latex/figures/IO-bound.pdf). | 60 modeled runs and 22 matching CSV files. Show why the I/O-bound CPU policy leaves backlog while the lag policy reacts. |
| 9–10 min | Show the [report](../reports/final/latex/VibCloud_CO3143_Final_Submission.pdf) and explain the worker-seconds trade-off, the Kubernetes deployment design and the EKS/MSK mapping. | Viewers can distinguish the measured Compose run and the modeled policy comparison. |

Use `python -m vibcloud.cli demo ui` for a loopback interactive dashboard when Docker is unavailable. The [demo commands](DEMO_COMMANDS.md) also show how to reconcile a newly captured replay ledger at both sinks. Use `python -m vibcloud.cli down` to stop the demo and keep volumes.

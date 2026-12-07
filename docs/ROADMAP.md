# Implementation gates and ownership

Three-person suggestion (adapt if team size differs): Edge/ML owner, Cloud platform owner, Application/QA owner. Work in parallel, PRs into main, reproducible configs, evidence in results/ (do not commit secrets/raw sensitive data).

| Gate | Owner | Deliverable / exit criteria | Status at v0.1 |
|---|---|---|---|
| G0 shared contract | all | offline features/simulator/schema/tests | tested offline |
| G1a capture | Edge/ML | actual 500 Hz, timing logs, session CSV | firmware + capture script; not flashed |
| G1b TinyML | Edge/ML | train int8, quantized parity, real holdout, continuous firmware | training code; on-device inference missing |
| G2 Compose | Cloud + QA | MQTT→Kafka→Influx/MinIO→Grafana, phone test, DLQ | configs/code; not started here |
| G3 Kubernetes | Cloud | PVC, network policy, recovery, HPA/KEDA exclusive, 100 ready sim pods | manifests/scripts; not applied |
| G4 serverless | Cloud + QA | Knative cold/warm and scale-to-zero, dedup | optional manifest + alert code; not deployed |
| G5 model lifecycle | Edge/ML + Cloud | reviewed MinIO samples, CronJob, promotion, real OTA + rollback | training/gate/promotion/CronJob scaffold; device OTA missing |
| G6 experiments | QA + all | 3 repeats each, metrics plots, demo and report | offline payload only |

Order: G1 and G2 in parallel, then G3, G4, G5, G6. Highest risks: on-device model, continuous sampling, cluster capacity, end-to-end reliability. Do not skip G1 or G2. Plan effort according to actual deadline, don't assume eight weeks remain. Next session: install Docker/WSL2 or use lab VM; capture data and bring up Compose on same day; collect logs before changing configs. Use `docs/EXPERIMENTS.md` as acceptance checklist.

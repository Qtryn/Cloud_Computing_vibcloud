# Implementation order and acceptance gates

| Priority | Work | Acceptance and evidence |
| --- | --- | --- |
| 1 | Cross-platform foundation | One doctor/test/demo entry point and pinned dependencies. CI runs Python and C++ parity on Ubuntu and Windows. Record actual run outputs. |
| 2 | YOLO UNO diagnostics and capture | Build ESP32-S3 targets. Record flash ID, PSRAM configuration, sensor identity and sampling statistics. Accept a continuous recording only when all 500 rows per window are valid and no window goes missing. |
| 3 | Compose pipeline and protocol | Validate the Compose model and image versions, run a bounded smoke test through MQTT/Kafka/Influx/MinIO/alert and inspect Grafana. Add topic ACL and private-LAN profile before connecting a device. |
| 4 | Reviewed data and TinyML | Record independent labeled sessions. Enforce review and split integrity. Compare PCA/RMS, float and INT8. Run golden-vector parity and profile TFLM on-device. |
| 5 | Kafka resilience and monitoring | Inject broker and downstream failures. Record committed offsets, DLQ counts, sink completeness and event-ID idempotency. Track online/offline inventory and resource metrics. |
| 6 | Kubernetes and benchmark | Run Compose gate first. Deploy on an explicit lab context, verify readiness and persistence, replay identical workload through exclusive fixed/HPA/KEDA modes for at least three trials each. Record lag, latency, replica time and completeness. |
| 7 | Serverless and model lifecycle | Measure Knative cold/warm alerting and actual idle zero pods. Retrain on reviewed data and run signed model activation, rollback, and heartbeat version checks on the device. |
| 8 | Final validation | Run the shared trace comparison and evidence-backed 10–12 minute demo with physical and distributed results. |

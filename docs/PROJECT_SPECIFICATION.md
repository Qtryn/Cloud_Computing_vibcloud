# VibCloud project specification

VibCloud measures vibration on a guarded fan or lab rig with an OhStem YOLO UNO and MPU6050. The target runtime acquires three axes at a nominal 500 Hz, extracts 33 features from one-second windows, runs a quantized normal-only autoencoder, and emits MQTT events and heartbeats. Network outages must allow local inference to continue.

Kafka partitions messages by device. The cloud pipeline stores time series in InfluxDB and raw samples and models in MinIO-compatible storage, shows device health in Grafana, and invokes a Knative alert backed by Redis cooldown and optional Telegram delivery. Reviewed recordings feed reproducible retraining. Approved signed model artifacts are distributed to an inactive device slot and activated after validation, with rollback available.

The research compares fixed capacity, CPU HPA and Kafka-lag KEDA using the same worker, cluster, resource requests, and input trace. The edge/cloud comparison replays the same traces with equivalent model and decision policy. Report serialized payload, network bytes, stage latency, completeness, resource-time, scale-up and scale-down separately. A synthetic run verifies mechanics and supplies synthetic evidence. Hardware performance and real fault detection require separate measurements.

The [implementation plan](IMPLEMENTATION_PLAN.md) lists gate dependencies. The [status register](PROJECT_STATUS.md) records observed evidence.

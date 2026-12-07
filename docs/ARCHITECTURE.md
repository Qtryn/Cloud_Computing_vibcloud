# Architecture and scope decisions

Source: proposal pages 1–12; slide deck pages 2–14. Keep ESP32/MPU6050, 500 Hz, 1 second windows, 3 consecutive anomalies, heartbeat 30 seconds, MQTT/Kafka/InfluxDB/Grafana/MinIO, serverless alerts, cloud retraining and OTA. New: HPA/KEDA controlled comparison as extension from seminar. Choose k3s lab VM, Kafka KRaft (single broker), Knative Serving, Telegram, TFLite Micro rather than Edge Impulse for control over versioned pipeline. These are engineering decisions, not user-confirmed hardware/infra choices.

```mermaid
flowchart LR
 E[ESP32 TinyML] --> M[MQTT]
 S[Virtual devices] --> M
 M --> B[Bridge QoS1]
 B --> K[Kafka 12 partitions]
 K --> P[Event processors]
 K --> H[Heartbeat processor]
 K --> R[Raw baseline processor]
 P --> I[InfluxDB]
 H --> I
 R --> I
 I --> G[Grafana]
 P --> O[MinIO samples]
 P --> A[Knative alert]
 A --> D[Redis cooldown]
 A --> T[Telegram]
 O --> Q[Human reviewed dataset]
 Q --> J[Retraining job]
 J --> V[Qualification and int8 gate]
 V --> L[Model registry]
 L --> E
 K -. lag .-> C[KEDA or CPU HPA]
 C --> P
```

## Contract
MQTT `vibration/{device_id}/{event|heartbeat|raw}`, cloud downlink `/ota`. Kafka topics vibration-events, vibration-heartbeat, vibration-raw, vibration-dlq; key device_id preserves partition ordering. 12 partitions, 1–12 event workers. Heartbeat separate so overload does not necessarily hide liveness. Device IDs safe ASCII. Each envelope: schema_version, feature_version, event_id, device_id, kind, timestamp_ms UTC, model_version, features[33], anomaly_score; raw[500][3] in g only event/raw. Synthetic `scenario` is not a model-predicted fault label. In raw baseline feature array is zeros on wire; server computes it. Serialize JSON for ease of inspection; production optimize CBOR/base64 packed int16 and compare same encoding across modes. Unique timestamp per device/kind assumed; Influx overwrites same timestamp/tag series on replay. MinIO event_id keys deterministic. QoS1 bridge ACK after Kafka delivery, offsets committed after successful sinks: at-least-once intent, not exactly-once. Bridge uses stable client ID; only one instance. No durable ESP32 queue implemented; consumer failure may reprocess; Redis cooldown mitigates repeat alert, not a transactional exactly-once guarantee. Test actual broker persistence and failure recovery.

## Workload profile
Normal: heartbeat every 30 seconds (independent of anomaly). Anomaly: after third consecutive threshold crossing, send every anomalous window for archival; alert cooldown 600 s. This policy can flood during faults; future add episode start/end, bounded periodic samples and loss counters. Offline sample payload experiment uses identical RNG streams. Distinguish synthetic fault scenario vs binary anomaly score.

## Target model activation sequence

The on-device activation remains a design gate. The current host INT8 export includes quantization metadata and golden vectors for this sequence.

```mermaid
sequenceDiagram
    participant R as Model registry
    participant M as MQTT broker
    participant D as YOLO UNO
    R->>M: Publish approved signed manifest reference
    M->>D: OTA notification
    D->>R: Download via HTTPS into inactive slot
    D->>D: Verify signature, hash, schema and golden output
    alt all checks pass
        D->>D: Atomically select candidate; retain previous slot
        D->>M: Report activation and heartbeat version
    else validation or health check fails
        D->>D: Continue with the previous model
        D->>M: Report rejection or rollback
    end
```

## Technical corrections to proposal
- 500 Hz Nyquist limit 250 Hz; MPU6050 DLPF setting 1 nominal accel bandwidth 184 Hz. Cannot claim industrial bearing diagnostics or high-frequency resonance detection. Synthetic bearing at 145 Hz is a simplified test pattern, not evidence of physical bearing detection. External datasets resample with anti-alias filtering, preserve units, sensor domain, and split by recording; MIMII is acoustic, not interchangeable with accelerometer data. Use CWRU/NASA/MaFaulDa only when provenance and modality compatible.
- Autoencoder learns normal patterns only. Store abnormal samples for reviewed evaluation or label correction; do not train them as normal. Fixed qualification set for promotion and untouched holdout for final report. Evaluate deployed INT8 model, not only float. Model package must include feature schema, preprocessing mean/std, threshold, checksum and version. SHA-256 verifies integrity, not authenticity; production sign manifest and use HTTPS with trust anchor.
- HPA and KEDA must be mutually exclusive for comparison. Kafka lag is offset distance, not always an exact count of records or completed work. Node scaling is separate. Test I/O-bound profile with downstream capacity verified; if DB saturated, adding workers may hurt.
- Knative scale-to-zero only for actual Knative service, not the Compose HTTP fallback. Network policy needs CNI enforcement; authenticated/TLS broker required outside isolated lab.
- Grafana current dashboard shows heartbeat timestamps and version, not an automated offline alert yet. Implement expected device inventory and 120-second stale rule at integration gate (no-data for vanished series).

## Official references
- Kubernetes HPA: https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/
- KEDA Kafka scaler: https://keda.sh/docs/2.22/scalers/apache-kafka/
- Kafka Docker: https://kafka.apache.org/40/getting-started/docker/
- Confluent Python delivery/offset semantics: https://docs.confluent.io/kafka-clients/python/current/overview.html
- Knative scale to zero: https://knative.dev/docs/serving/autoscaling/scale-to-zero/
- Espressif model quantization: https://developer.espressif.com/workshops/esp-tflite-micro/assignment-3/
- Espressif TFLM: https://github.com/espressif/esp-tflite-micro
- MPU6050 register map: https://www.komputer.de/wordpress/wp-content/uploads/2023/06/MPU-6000.pdf
- Influx point identity: https://docs.influxdata.com/influxdb/v2/write-data/best-practices/duplicate-points/
- K3s requirements: https://docs.k3s.io/installation/requirements
- AWS EKS portability: https://docs.aws.amazon.com/solutions/event-driven-application-autoscaling-with-keda-on-amazon-eks/

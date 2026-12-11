# VibCloud: Cloud-Native Machinery Vibration Monitoring with TinyML and Event-Driven Autoscaling

Cloud Computing course mini-project

## Abstract

VibCloud evaluates a containerized pipeline for publishing, processing, storing and inspecting vibration events. A local deployment used Mosquitto, Apache Kafka, InfluxDB, MinIO, Redis and Grafana. Three saved synthetic workloads issued 100, 500 and 1,000 anomaly events from 10, 50 and 100 logical devices. Both storage sinks contained the expected event IDs in each trial. A paired serialization experiment showed that edge filtering reduced payload bytes by 99.7% on a normal trace and 14.8% on a sustained synthetic anomaly trace. In a separate 24-window host holdout, float32 and INT8 autoencoders agreed on all predictions. Physical sensing, on-device TinyML and Kubernetes scaling comparisons remain open experimental gates.

<!-- page -->

<!-- toc -->

### List of figures

- Figure 1. Cloud pipeline and evidence boundary.
- Figure 2. Synthetic signals and X-axis feature distributions.
- Figure 3. Class counts and paired payload experiment.

### List of tables

- Table 1. Synthetic split and label distribution.
- Table 2. Host holdout confusion counts and F1.
- Table 3. Offline serialized payload by trace.
- Table 4. Local Compose replay completeness.

<!-- page -->

## 1. Introduction

Continuous accelerometer traces can consume broker bandwidth and storage even when machinery is operating normally. VibCloud separates measurement, anomaly decisions and event processing so each workload can be reproduced and inspected at the appropriate layer. The project asks whether selective publication reduces bytes, whether the local streaming pipeline preserves event identity under repeatable synthetic workloads, and how CPU utilization and Kafka lag might differ as scaling signals in a controlled cluster trial.

The verified scope covers synthetic signals, host TinyML evaluation and single-workstation cloud integration. The retained corpus is small and designed for controlled tests. Mechanical diagnosis requires a separate evaluation using representative measurements.

## 2. Theoretical background

### 2.1 Edge decisions and vibration features

An edge decision can replace periodic raw publication with event publication and heartbeat. VibCloud represents each one-second window with RMS, peak, crest factor and eight band energies per axis, giving 33 axis-major features. Principal component analysis and the dense autoencoder score departures from normal reconstruction. Post-training integer quantization maps model inputs and outputs using a scale and zero point [4].

### 2.2 Cloud-native streaming and elasticity

MQTT QoS 1 acknowledges delivery at the broker boundary. End-to-end completeness requires independent checks of events committed and stored downstream. Kafka partitions provide parallelism and ordering within a partition [1]. Compose declares dependencies and health conditions for local integration [5]. In Kubernetes, CPU-based HPA depends on utilization relative to requests and on available metrics [2]. The KEDA Kafka scaler can respond to consumer lag. Its useful parallelism depends on topic partitions and scaler configuration [3].

Redis stores the local alert cooldown. The verified alert service runs as an HTTP container. Knative scale-to-zero, registry promotion and model-only OTA require separate verification.

## 3. System design

Stable event identifiers connect workload traces to both storage sinks. The bridge uses MQTT input, checks message contracts and publishes validated messages to Kafka. Invalid input can reach the dead-letter topic. Event, heartbeat and raw paths run in separate consumer groups. InfluxDB supports time-series inspection, while MinIO holds serialized raw payloads and samples. Grafana queries InfluxDB, and the alert service consumes anomaly events.

![Flow from the synthetic publisher through MQTT, Kafka and the processor to InfluxDB, MinIO and alerts](figures/architecture.png)

Figure 1. Cloud pipeline and evidence boundary. The local Compose experiments used synthetic publishers and one event processor.

The lab design compares fixed capacity, HPA and KEDA one strategy at a time. The initial configuration uses one to twelve replicas, 12 Kafka partitions, a 60% CPU target and a 30-message Kafka lag target per replica. The design controls for workload bytes, processor image and resource requests. Loopback listeners and dry-run notifications constrain the local test deployment.

## 4. System implementation

The ESP32-S3 YOLO UNO targets were built for diagnostics and continuous capture with the established I²C configuration. The reference board definition specifies an 8 MB configuration [6]. Physical board identity, flash capacity and sampling jitter remain hardware measurements. Python and C++ implementations were compared on a fixed multitone vector and simulated windows using the same feature ordering.

The retained dense autoencoder has 33, 16, 8, 16 and 33 units. It was trained on normal windows, with normalization fitted on training data and thresholds chosen from normal calibration data. The reusable deployment bundle contains the two Lite files, manifest, feature normalization, INT8 tensor parameters and golden vectors. The stored artifact hashes were checked before reuse.

The replay tool can publish raw windows, calculate PCA-based edge events or publish a saved validated NDJSON trace. Trace loading preserves event and device IDs, and live publication records the current transport timestamp. The Kafka volume is mounted at the image's data path identified in teammate commit 9fde310. A narrow initialization job sets ownership for the broker's application user on the named volume. The integrated configuration started successfully on a clean Compose project.

<!-- page -->

## 5. Experimental methodology

The original teammate Colab artifact was not present in the fetched Git refs. The available corpus was the retained output from VibCloud's earlier synthetic generator. It contains 3,401,875 recording CSV bytes, 92 windows and 46,000 triple-axis sample instants. The generator uses a fixed 20 Hz rotation term, harmonic structure, random per-axis amplitudes and phases, and Gaussian noise. Seeds 0 through 5 identify separate runs. Only the three labels in Table 1 occur in this retained corpus. Looseness, bearing impacts and spikes exist in simulator code and are outside this corpus.

Table 1. Synthetic split and label distribution.

| Split | Sessions | Normal | Imbalance | Misalignment |
| --- | --- | --- | --- | --- |
| Train | 1 | 32 | 0 | 0 |
| Calibration | 1 | 12 | 0 | 0 |
| Qualification | 2 | 12 | 12 | 0 |
| Holdout | 2 | 12 | 0 | 12 |

The audit accepted all six sessions at the 500 Hz nominal grid and found zero exact duplicate windows across splits. Shared generator assumptions and fixed rotation frequency limit independence across operating conditions. Host evaluation used the retained labels and checked an episode after three consecutive threshold crossings. No qualification or calibration thresholds were tuned on this holdout.

The edge/cloud comparison used the same PCA reference and decision policy on each identical 12-window recording. Raw mode emitted every window. Edge mode emitted sustained anomalies and heartbeat. A separate Compose test published saved event ledgers for increasing numbers of logical devices. Each event ledger was generated from the retained misalignment trace using the same decision policy. Completeness was checked by matching unique IDs at both sinks. Publish-command time includes process startup and QoS 1 acknowledgements. Observation time starts after the publisher completes and includes polling. These timings are reporting boundaries for this trial.

<!-- page -->

## 6. Results and discussion

### 6.1 Host model and features

The 7,712-byte float32 model and 5,880-byte INT8 model agreed on all 24 synthetic holdout predictions. Each detected the labeled episode after three nominal windows. The results reflect short traces from a fixed family of synthetic signals.

Table 2. Host holdout confusion counts and F1 across 24 windows.

| Model | TP | TN | FP | FN | F1 |
| --- | --- | --- | --- | --- | --- |
| RMS | 12 | 9 | 3 | 0 | 0.889 |
| PCA | 12 | 9 | 3 | 0 | 0.889 |
| Autoencoder float32 | 12 | 10 | 2 | 0 | 0.923 |
| Autoencoder INT8 | 12 | 10 | 2 | 0 | 0.923 |

![Six plots of time traces, spectra, and RMS, peak, crest factor and band energy summaries](figures/synthetic-signals.png)

Figure 2. Synthetic signals and X-axis feature distributions. The spectra show one example per class. Distribution panels use the complete retained corpus.

![Bar charts of synthetic class counts and serialized payload bytes](figures/workload-comparison.png)

Figure 3. Class counts and paired payload experiment. Edge savings decrease on the sustained anomaly because emitted event messages retain raw samples.

### 6.2 Serialized payload and local replay

Table 3. Offline serialized payload by trace for ten logical devices.

| Trace | Raw messages | Edge messages | Raw bytes | Edge bytes | Reduction |
| --- | --- | --- | --- | --- | --- |
| Normal | 120 | 10 | 3,890,552 | 11,511 | 99.7% |
| Misalignment | 120 | 110 | 3,841,582 | 3,274,601 | 14.8% |

Only encoded message payloads were counted. Protocol overhead and network traffic require packet measurements. The experiment shows how the frequency and size of anomaly messages determine the bandwidth benefit.

Table 4. Local Compose replay completeness and observed timings.

| Devices | Sent events | Matching at both sinks | Publish command (s) | Observation (s) |
| --- | --- | --- | --- | --- |
| 10 | 100 | 100 | 2.938 | 4.352 |
| 50 | 500 | 500 | 8.426 | 18.513 |
| 100 | 1,000 | 1,000 | 9.525 | 42.066 |

### 6.3 Reliability and measurement limits

The local stack persisted event and heartbeat records, archived raw objects and produced a dry-run alert. Earlier integration evidence also shows invalid input arriving in the Kafka dead-letter topic, four topics with 12 partitions each, and a passing smoke test after restarting the processor. Grafana's InfluxDB datasource and dashboard loading were verified on the local stack. The results do not establish persistent exactly-once behavior or cross-host recovery.

The observed sink-match time increased under the larger local traces. A cluster was unavailable for matched Fixed, HPA and KEDA trials, so replica curves, CPU and memory comparisons, and comparative autoscaling results remain pending. The synthetic trial did not measure physical sampling, TFLM runtime, packet-level network savings or latency percentiles.

## 7. Conclusion and future work

VibCloud demonstrated complementary roles for edge filtering and cloud integration. Selective publication had its largest payload benefit on the normal trace, and the tested local stack preserved expected event IDs at both storage sinks. The retained INT8 artifact reproduced the float32 host decisions in the synthetic holdout. The next research step is to replay the same saved workload under three exclusive scaling strategies in one configured Kubernetes lab, then repeat with representative physical recordings and a verified embedded runtime.

## References

[1] Apache Software Foundation. Apache Kafka 3.9 documentation. https://kafka.apache.org/39/documentation.html

[2] Kubernetes Authors. Horizontal Pod Autoscaling. https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

[3] KEDA Authors. Apache Kafka scaler, version 2.18. https://keda.sh/docs/2.18/scalers/apache-kafka/

[4] Google AI Edge. Post-training integer quantization. https://developers.google.com/edge/litert/conversion/tensorflow/quantization/post_training_integer_quant

[5] Docker. Control startup and shutdown order in Compose. https://docs.docker.com/compose/how-tos/startup-order/

[6] OhStem. YOLO UNO PlatformIO project configuration. https://wiki.ohstem.vn/orc_bot/arduino_platformio/cau_hinh_project

## Appendix A. Reproduction and evidence

- Dataset audit and split validation. See docs/DATASET_AUDIT.md, data/manifest.csv and data/dataset_summary.json.
- Holdout evaluation. Run `python -m ml.evaluate data/synthetic-demo/dataset.npz --candidate models/synthetic-demo` in the isolated TensorFlow environment.
- Local cloud demo. Run `python -m scripts.demo --start --devices 10` after configuring the local environment file with dry-run alert settings.
- Build and tests. `python -m vibcloud.cli test -q` passed 47 tests on Windows and Ubuntu WSL. PlatformIO built `yolo_uno_diag` and `yolo_uno_capture`. A C++17 host build checked the packaged INT8 header. Host model-slot tests passed activation, rejection, persistence and rollback cases.
- For cluster commands and evidence boundaries, see docs/AUTOSCALING.md, docs/PROJECT_STATUS.md and reports/final/experiment_results.

# Changelog

## CO3143 submission — 2026-12-11

- Integrated the supplied 34-page LaTeX report and PDF, then linked evidence and code in a report traceability matrix.
- Preserved 18 baseline traces, 36 sensitivity runs and six fixed-capacity controls. Added a cross-platform runner with per-second conservation and a comparison against the archived CSVs.
- Fixed clean-clone demo startup by generating the seeded sessions locally. Verified the existing Lite artifacts against the regenerated holdout, the Docker Compose demo, and both YOLO UNO builds.

## Unreleased — 2026-12-11

- Fetched and inspected `origin/thang`. The new commit contains a dashboard simulation and its tests. Recorded the dataset retrieval blocker and the source refs examined.
- Added non-mutating input inventory and training-gate validation commands, plus a holdout evaluator for RMS, PCA and the existing float32/INT8 model artifacts.
- Added deterministic raw and event replay for reviewed capture CSVs, with a local NDJSON mode and optional QoS 1 MQTT publication.
- Added a frozen multitone feature vector to verify Python and C++ feature values and ordering, including FFT band boundaries.
- Fixed Compose Kafka startup on fresh named volumes with a one-shot KRaft directory ownership initializer. The broker still runs under the image's app user.
- Integrated the image-native Kafka data mount from teammate commit `9fde310` and reverified clean Compose startup.
- Reused the six retained synthetic sessions and existing Lite model bundle. Added saved-trace publication, a synthetic demo runner, corpus plots, paired payload evidence, live Compose workload results and an English report.

## Unreleased — 2026-12-05

- Audited VibCloud Starter v0.1.0 and recorded current gates, environment inventory and reproducible evidence under `results/2026-12-05/`.
- Added a cross-platform CLI, bootstrap scripts, dependency groups, Linux and Windows CI, and setup and team guides.
- Added YOLO UNO USB diagnostics and capture targets with GPIO11/12, bounded continuous serial capture, recorder metadata and frame validation. Retained the classic ESP32 compatibility target and existing `axis33-v1` feature semantics.
- Added MQTT JSON contract validation, a schema and heartbeat fixture, Compose startup health checks and an automated dry-run pipeline smoke. Replaced the unavailable MinIO image with a pinned upstream source build, and made Kubernetes MQTT cluster-internal.
- Added dataset review and split gates, separated synthetic bundles from approved real data, and extended training export with float32, INT8 metadata and golden vectors.
- Extended benchmark summaries with lag area, observation coverage and estimated ready replica-seconds, with unit tests for gaps and timestamp errors.
- The [project status](docs/PROJECT_STATUS.md) records remaining hardware and distributed validation gates.

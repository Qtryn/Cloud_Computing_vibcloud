# Changelog

## Unreleased — 2026-12-05

- Audited VibCloud Starter v0.1.0 and recorded current gates, environment inventory and reproducible evidence under `results/2026-12-05/`.
- Added a cross-platform CLI, bootstrap scripts, dependency groups, Linux and Windows CI, and setup and team guides.
- Added YOLO UNO USB diagnostics and capture targets with GPIO11/12, bounded continuous serial capture, recorder metadata and frame validation. Retained the classic ESP32 compatibility target and existing `axis33-v1` feature semantics.
- Added MQTT JSON contract validation, a schema and heartbeat fixture, Compose startup health checks and an automated dry-run pipeline smoke. Replaced the unavailable MinIO image with a pinned upstream source build, and made Kubernetes MQTT cluster-internal.
- Added dataset review and split gates, separated synthetic bundles from approved real data, and extended training export with float32, INT8 metadata and golden vectors.
- Extended benchmark summaries with lag area, observation coverage and estimated ready replica-seconds, with unit tests for gaps and timestamp errors.
- The [project status](docs/PROJECT_STATUS.md) records remaining hardware and distributed validation gates.

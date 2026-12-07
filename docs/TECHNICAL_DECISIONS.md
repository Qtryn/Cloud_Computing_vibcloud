# Technical decisions

1. Base the YOLO UNO diagnostic and capture targets on OhStem's documented ESP32-S3 USB configuration and GPIO11/12. Use the vendor sample's 8 MB layout as a build setting and check the attached board's flash ID and module marking before upload. Keep PSRAM optional until its interface is confirmed.
2. Keep the starter Espressif platform pin and Arduino architecture as the first build target. Keep one explicit classic ESP32 target for compatibility.
3. Use a timer and bounded capture buffers to separate serial output from I²C acquisition. Report dropped samples and windows so ingestion can reject incomplete captures. Keep a single-frame command for existing capture clients.
4. Preserve the starter's `axis33-v1` reference implementation until profiling or parity evidence warrants a DSP change. Separate the acquisition gate from embedded inference and OTA.
5. Preserve the Compose and Kubernetes technology choices. Verify Compose side effects before cluster rollout, then compare separate fixed, HPA and KEDA runs using the same controlled input trace.
6. Docker Hub and Quay returned HTTP 401 for the starter MinIO tag during anonymous pulls. Build the upstream security release from its pinned Go module rather than relying on an unaffiliated image mirror. Compose and Kubernetes use the same local image tag. [MinIO release build instructions](https://github.com/minio/minio/releases/tag/RELEASE.2025-10-15T17-29-55Z).

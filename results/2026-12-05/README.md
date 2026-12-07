# Bằng chứng phát triển — 2026-12-05

Workspace Windows x64 đã giải nén từ starter, không có Git metadata. Các thao tác Linux chạy trong Ubuntu WSL x64. Các thử nghiệm offline và ML ở đây dùng dữ liệu tổng hợp.

| Kiểm tra | Lệnh đã chạy | Kết quả |
| --- | --- | --- |
| Starter | `python -m pytest -q tests/test_core.py tests/test_cpp_parity.py`, `python -m scripts.offline_demo`, `pio run -d firmware -e esp32dev` | 15 bài đạt và binary classic ESP32 build được trước khi thay firmware. Demo có 12 case. |
| Windows | `python -m vibcloud.cli test -q`, `python -m pip check`, `python -m scripts.list_devices` | Python 3.12.14/GCC 15.1.0 đạt 37 bài. Pip check đạt. Không có serial device trong lần kiểm tra. [Test log](windows-tests.txt) |
| Linux | `python -m vibcloud.cli test -q -p no:cacheprovider`, `python -m pip check` | Môi trường sạch Python 3.12.10/GCC 15.2.0 đạt 37 bài. [Test log](linux-tests.txt) |
| Offline payload | `python -m vibcloud.cli demo offline --output results/2026-12-05/offline` | 12 case. Trong 60 cửa sổ normal, edge ghi 3.106 byte và raw ghi 1.940.699 byte JSON. [CSV](offline/offline_payload.csv), [JSON](offline/offline-demo.json) |
| Firmware | `pio run -d firmware -e yolo_uno_diag -e yolo_uno_capture -e yolo_uno_diag_opi -e esp32dev` | Cả bốn target đạt với PlatformIO Core 6.2.0 và Espressif 32 6.10.0. Build capture dùng 34.080 byte RAM tĩnh và 282.777 byte chương trình. Những số này đến từ linker/build. [Build log](firmware-build.txt) |
| Compose và manifests | `docker-compose --env-file .env.example --profile raw config --quiet` với `VIBCLOUD_ENV_FILE=.env.example` | Compose CLI v2.39.4 exit 0. Parse 12 YAML, 3 JSON và INI. Các manifest Kubernetes được tái sinh trong thư mục tạm và khớp cấu trúc đã lưu. [Compose log](linux-tests.txt), [Parse log](static-validation.txt), [Registry manifests](image-manifests.txt) |
| MinIO standalone | `go install -trimpath github.com/minio/minio@RELEASE.2025-10-15T17-29-55Z`, `minio server DATA --address LOOPBACK --console-address LOOPBACK`, `python -m vibcloud.init_storage`, rồi put/get bằng MinIO Python client 7.2.15 | Go 1.26.10 build source commit `9e49d5e7a648`. Tạo được `samples`, `raw`, `models` và đọc lại đúng 32.537 byte của sự kiện mẫu. [Build log](minio-source-build.txt), [S3 smoke log](minio-s3-smoke.txt) |
| TinyML host | `python -m scripts.synthetic_dataset`, `python -m ml.prepare --allow-synthetic`, `python -m ml.train --version synthetic-check --epochs 2` | TensorFlow 2.18.1 xuất INT8 5.880 byte và float32 7.712 byte. TensorFlow Lite host đọc lại và khớp cả hai golden vectors. [Log](ml-synthetic.txt), [Manifest](ml-synthetic-manifest.json), [Golden](ml-synthetic-golden.json) |

Compose Engine, cloud endpoint và board chưa có trong môi trường xác minh này. Bằng chứng trên chưa bao gồm đường truyền MQTT→Kafka live, jitter vật lý, tài nguyên heap tại runtime, benchmark Kubernetes, hay độ chính xác trên quạt thật.

## Danh mục thay đổi

| Mục | File và lý do |
| --- | --- |
| Thiết lập | Thêm `.editorconfig`, `.gitattributes`, `.github/workflows/ci.yml`, `requirements-core.txt`, `requirements-dev.txt`, `scripts/bootstrap.ps1`, `scripts/bootstrap.sh`, `scripts/doctor.py`, `scripts/list_devices.py`, `vibcloud/cli.py`. Cập nhật `requirements.txt`, `Dockerfile`, `.dockerignore`, `.gitignore` và `README.md` cho môi trường chung và loại trừ file local. |
| Edge | Cập nhật `firmware/platformio.ini`, `firmware/src/main.cpp`, `scripts/capture.py` và `tests/test_cpp_parity.py` cho ESP32-S3, serial capture và parity Windows. Thêm `tests/test_capture.py` để kiểm tra frame. |
| Protocol | Cập nhật `vibcloud/contracts.py`, `vibcloud/bridge.py`, `vibcloud/processor.py` và `scripts/offline_demo.py`. Thêm `schemas/message-v1.schema.json`, `tests/fixtures/heartbeat-v1.json` và `tests/test_protocol.py`. |
| Cloud | Cập nhật `compose.yaml`, `scripts/generate_k8s.py` và `deploy/k8s/01-infra.yaml`. Thêm `deploy/minio/Dockerfile`, `vibcloud/smoke.py` và `scripts/smoke_test.py` cho build MinIO, kiểm tra startup và xác minh side effects. |
| ML | Cập nhật `ml/prepare.py`, `ml/train.py`, `ml/promote.py`, `ml/requirements.txt`. Thêm `scripts/synthetic_dataset.py` và `tests/test_dataset.py` cho review, chia split và kiểm thử dữ liệu tổng hợp. |
| Benchmark | Cập nhật `scripts/analyze_benchmark.py` và thêm `tests/test_benchmark.py` để tính lag area, độ phủ và replica-seconds từ dữ liệu quan sát. |
| Tài liệu | Thêm `AGENTS.md`, `CHANGELOG.md`, `docs/{PROJECT_SPECIFICATION,AUDIT_REPORT,TECHNICAL_DECISIONS,IMPLEMENTATION_PLAN,RESEARCH_REFERENCES,PROJECT_STATUS,SETUP_WINDOWS,SETUP_LINUX,TEAM_WORKFLOW,HARDWARE_SETUP,DATA_COLLECTION,DEPLOYMENT,SECURITY,ML_PIPELINE,AUTOSCALING,TESTING,TROUBLESHOOTING,DEMO_GUIDE}.md`. Cập nhật `docs/ARCHITECTURE.md` và `docs/EDGE.md`. |
| Bằng chứng | Thêm log và báo cáo xác minh trong thư mục này. Danh sách và lệnh tái lập nằm ở bảng phía trên. |

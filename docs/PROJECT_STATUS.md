# Trạng thái VibCloud — 2026-12-05

`NOT_STARTED` là gate chưa bắt đầu. `IMPLEMENTED` là code hoặc cấu hình sẵn sàng để xác minh tiếp. `UNIT_TESTED` là đã qua kiểm thử host. `INTEGRATION_TESTED` áp dụng cho phạm vi tích hợp ghi rõ trong dòng tương ứng. `HARDWARE_VERIFIED` chỉ áp dụng khi có bằng chứng từ board và cảm biến thật. `BLOCKED` ghi rõ phụ thuộc còn thiếu.

| Gate | Trạng thái | Tiêu chí và bằng chứng hiện tại |
| --- | --- | --- |
| Audit starter | UNIT_TESTED | Tái chạy 15 bài, có C++ parity và demo offline 12 case. Xem [audit](AUDIT_REPORT.md). Snapshot hiện tại không có metadata Git. |
| Python Windows/Linux | UNIT_TESTED | Doctor, CLI, bootstrap và CI có cùng entry point. Suite chạy trên Windows x64 và Ubuntu WSL x64. Xem [bằng chứng](../results/2026-12-05/README.md). CI cần Git remote để chạy thực tế. |
| Firmware YOLO UNO và ESP32 | IMPLEMENTED | PlatformIO compile đạt cả bốn target, gồm diagnostic, capture, PSRAM octal tùy chọn và ESP32 cổ điển. Log build nằm trong `results/2026-12-05/firmware-build.txt`. Cần xác nhận flash ID và PSRAM của board. |
| Host capture và `axis33-v1` | UNIT_TESTED | Parser kiểm tra 500 mẫu, lỗi I²C, missed tick, sequence gap và sampling. Python/C++ reference parity pass. |
| Cảm biến và capture vật lý | BLOCKED | Chưa phát hiện serial device. Để đạt `HARDWARE_VERIFIED`, lưu flash ID, `WHO_AM_I`, jitter, lỗi/missed/dropped, và một session liên tục đủ 120 cửa sổ. |
| MQTT JSON và simulator | UNIT_TESTED | Schema, fixture, timestamp/range, kích thước, và case sai kiểu. Offline 12 case có báo cáo JSON/CSV. QoS1, retry, NTP và queue trên board cần runtime tích hợp. |
| Docker Compose | IMPLEMENTED | Compose v2.39.4 `config --quiet` cùng profile `raw` đã qua. Có readiness, init, persistence và kiểm tra end-to-end tự động. Docker Engine chưa có trên Windows hay WSL hiện tại. |
| MinIO standalone | INTEGRATION_TESTED | Build từ upstream source release trên WSL. `vibcloud.init_storage` khởi tạo ba bucket và SDK đọc lại đúng bytes một event tổng hợp. Container build và kết nối với các service Compose vẫn cần Docker Engine. |
| Pipeline cloud live | BLOCKED | Cần Docker Engine để xác minh MQTT→Kafka→InfluxDB/MinIO, alert dry-run, Grafana, raw inference và recovery. Không có bằng chứng Compose live. |
| Kafka reliability và monitoring | IMPLEMENTED | Starter có manual ACK, offset commit sau side effect và file key theo ID. Cần bounded retry cho processor, DLQ, failure-injection, de-dup và inventory/offline rule. |
| Dataset và review | UNIT_TESTED | Kiểm tra metadata, approval, missing samples, timestamps, split leakage và tách nguồn tổng hợp. Dataset thực vẫn cần thu và review. |
| Autoencoder INT8 | INTEGRATION_TESTED | Pipeline tổng hợp trên Ubuntu WSL đã chuẩn bị dataset, train và đọc lại hai golden INT8 outputs khớp byte. Model INT8 5.880 byte, float32 7.712 byte. Cần data qualification thực và host/TFLM parity trên YOLO UNO. |
| TinyML trên board | BLOCKED | Cần board và bộ model đã đủ qualification. TFLM inference, tensor arena và latency chưa xác minh. |
| Kubernetes và HPA/KEDA | BLOCKED | Manifest và runner của starter có sẵn. Analyzer lag area/replica-seconds đã qua test host. Cần Compose pass, lab context, metrics và KEDA. So sánh với trace giống nhau qua tối thiểu 3 trial mỗi mode. Chưa có số đo cluster. |
| Knative và Telegram | BLOCKED | Cần cluster/Knative, kiểm tra scale-to-zero, đo cold/warm latency và cấu hình Telegram được phép dùng. Smoke Compose thiết kế cho dry-run. |
| Cloud retraining, registry, OTA | NOT_STARTED | CronJob suspended và script promotion là bước đầu. Còn dataset ingestion, ký manifest, A/B và rollback thật. |
| So sánh edge/cloud và final demo | BLOCKED | Cần pipeline thật, phần cứng thật và thí nghiệm cùng trace, rồi xác minh kịch bản demo. |

## Việc tiếp theo theo thứ tự

1. Xác nhận board, flash ID và MPU6050. Chạy diagnostic rồi capture 120 cửa sổ ở tối thiểu hai điều kiện bình thường. Lưu CSV, metadata và log stats. Nếu gate sampling chưa đạt, thử data-ready hoặc FIFO và đo lại.
2. Trên máy có Docker Engine, chạy `docker compose --profile raw config --quiet`, `python -m vibcloud.cli up --raw`, và `python -m vibcloud.cli smoke` ở dry-run. Lưu trạng thái service, ID event/sink và log alert. Chỉ bắt đầu cluster rollout sau khi gate này đạt.
3. Review các session độc lập, chuẩn bị bundle thực, train và lưu báo cáo qualification. Tích hợp TFLM với đúng `axis33-v1`, đối chiếu golden INT8, và đo thời gian inference, arena, flash và heap.
4. Hoàn thiện chế độ MQTT xác thực TLS, retry/DLQ, idempotency và theo dõi heartbeat. Sau đó chạy lỗi có kiểm soát trên Compose và fixture deterministic trước các trial Fixed/HPA/KEDA.

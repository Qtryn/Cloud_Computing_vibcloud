# Trạng thái VibCloud — 2026-12-11

`NOT_STARTED` là gate chưa bắt đầu. `IMPLEMENTED` là code hoặc cấu hình sẵn sàng để xác minh tiếp. `BUILD_VERIFIED` là đã biên dịch thành công. `UNIT_TESTED` là đã qua kiểm thử host. `INTEGRATION_TESTED` áp dụng cho phạm vi tích hợp ghi rõ trong dòng tương ứng. `HARDWARE_VERIFIED` chỉ áp dụng khi có bằng chứng từ board và cảm biến thật. `BLOCKED` ghi rõ phụ thuộc còn thiếu.

| Gate | Trạng thái | Tiêu chí và bằng chứng hiện tại |
| --- | --- | --- |
| Audit starter | UNIT_TESTED | Tái chạy 15 bài, có C++ parity và demo offline 12 case. Xem [audit](AUDIT_REPORT.md). Snapshot ở lần audit đầu là bản giải nén. |
| Python Windows/Linux | UNIT_TESTED | Doctor, CLI, bootstrap và CI có cùng entry point. Suite chạy trên Windows x64 và Ubuntu WSL x64. Xem [bằng chứng](../results/2026-12-05/README.md). CI cần Git remote để chạy thực tế. |
| Firmware YOLO UNO và ESP32 | BUILD_VERIFIED | PlatformIO compile đạt các target diagnostic, capture, PSRAM octal tùy chọn và ESP32 cổ điển. Cần xác nhận flash ID và PSRAM của board. |
| Host capture và `axis33-v1` | UNIT_TESTED | Parser kiểm tra 500 mẫu, lỗi I²C, missed tick, sequence gap và sampling. Python/C++ pass trên tín hiệu mô phỏng và vector multitone cố định có tần số ở mép dải FFT. |
| Cảm biến và capture vật lý | BLOCKED | Chưa phát hiện serial device. Để đạt `HARDWARE_VERIFIED`, lưu flash ID, `WHO_AM_I`, jitter, lỗi/missed/dropped, và một session liên tục đủ 120 cửa sổ. |
| MQTT JSON và simulator | UNIT_TESTED | Schema, fixture, timestamp/range, kích thước, và case sai kiểu. Offline 12 case có báo cáo JSON/CSV. QoS1, retry, NTP và queue trên board cần runtime tích hợp. |
| Docker Compose | INTEGRATION_TESTED | Compose 5.8.1 và Docker Desktop Linux Engine 29.10.1 khởi động stack sạch sau khi thêm initializer cấp quyền volume KRaft. Ba job init exit 0. |
| MinIO standalone | INTEGRATION_TESTED | Build từ upstream source release trên WSL. `vibcloud.init_storage` khởi tạo ba bucket và SDK đọc lại đúng bytes một event tổng hợp. Container build và kết nối với các service Compose vẫn cần Docker Engine. |
| Pipeline cloud live | INTEGRATION_TESTED | Smoke tổng hợp đạt MQTT→Kafka→InfluxDB/MinIO và alert dry-run. Raw replay đủ 24 ID ở cả hai sink. Grafana xác minh health của datasource InfluxDB và tải dashboard `vibration-overview`. |
| Kafka reliability và monitoring | INTEGRATION_TESTED | Compose có 12 partition trên mỗi topic trong bốn topic VibCloud. Payload MQTT sai tới DLQ và smoke pass sau khi restart processor. Còn cần kiểm tra lỗi sink, de-dup, backoff và inventory/offline rule. |
| Đồng bộ dataset Colab | BLOCKED | `origin/main` khớp local. `origin/thang` tại `9fde310` có dashboard mô phỏng và bản sửa đường dẫn Kafka. Cần đường dẫn Colab hoặc commit chứa dữ liệu. Xem [Git sync](GIT_SYNC_REPORT.md) và [audit dataset](DATASET_AUDIT.md). |
| Dataset và review | UNIT_TESTED | Kiểm tra provenance được khai báo, hash, approval, missing samples, timestamp và split leakage. Có CLI audit và validation trên định dạng capture hiện tại. |
| Đánh giá holdout | INTEGRATION_TESTED | RMS, PCA và hai model Lite đã chạy trên cùng 24 cửa sổ tổng hợp. Episode reset theo session. Kết quả Colab cần dữ liệu và split đã review. |
| Dataset replay | INTEGRATION_TESTED | Trace raw/event đã chạy trên fixture tổng hợp. Broker Mosquitto nhận đúng 24 message QoS 1 từ hai thiết bị logic. Compose tiếp nhận và lưu đủ 24 ID của một lần replay độc lập. Cần kiểm tra dataset Colab khi lấy được file gốc. |
| Autoencoder INT8 | INTEGRATION_TESTED | Pipeline tổng hợp trên Ubuntu WSL đã chuẩn bị dataset, train và đọc lại hai golden INT8 outputs khớp byte. Model INT8 5.880 byte, float32 7.712 byte. Cần data qualification thực và host/TFLM parity trên YOLO UNO. |
| Gói model INT8 cho C++ | BUILD_VERIFIED | Header cục bộ chứa model 5.880 byte, threshold, 33 cặp mean/std và tham số tensor. Ubuntu WSL `g++ -std=c++17 -fsyntax-only` kiểm tra chữ ký TFL3 và kích thước. |
| TinyML trên board | BLOCKED | Chưa tích hợp runtime TFLM trong firmware. Cần build target replay tổng hợp, kiểm tra parity và dùng board để đo tensor arena, latency. |
| Kubernetes và HPA/KEDA | BLOCKED | Manifest qua kiểm tra tĩnh. Chưa có Kubernetes context. Lab cần Metrics Server và KEDA để chạy cùng trace tổng hợp tối thiểu 3 trial mỗi mode. Chưa có số đo cluster. |
| Knative và Telegram | BLOCKED | Cần cluster/Knative, kiểm tra scale-to-zero, đo cold/warm latency và cấu hình Telegram được phép dùng. Smoke Compose thiết kế cho dry-run. |
| Kích hoạt và rollback model trên host | UNIT_TESTED | Kiểm tra checksum, schema, self-test, cập nhật slot và rollback trong kho SQLite cục bộ. Các test dùng fixture mô phỏng. |
| Cloud retraining, registry và OTA thiết bị | BLOCKED | CronJob suspended và script promotion là bước đầu. Cần dữ liệu thật đã review cho promotion. Tải, lưu và kích hoạt model trên thiết bị chưa triển khai. |
| So sánh edge/cloud và demo tổng hợp | INTEGRATION_TESTED | Có đo payload trên cùng trace PCA và thực nghiệm Compose 10, 50, 100 thiết bị logic. Kết quả và giới hạn đo nằm trong [báo cáo](../reports/final/FINAL_REPORT.md). |
| Mô phỏng Fixed/HPA/KEDA | INTEGRATION_TESTED | Tái lập 18 baseline, 36 sensitivity và 6 fixed-capacity; 22 CSV khớp gói báo cáo. [Lệnh và số đo mô phỏng](../experiments/autoscaling/README.md). |
| Báo cáo CO3143 | IMPLEMENTED | [PDF 34 trang và LaTeX](../reports/final/latex/README.md) là bản nộp. [Báo cáo 8 trang](../reports/final/FINAL_REPORT.pdf) lưu kết quả bàn giao trước đó. Xem [bằng chứng bản nộp](FINAL_VERIFICATION.md). |

## Việc tiếp theo theo thứ tự

1. Xác định commit, notebook hoặc thư mục chứa dữ liệu Colab. Audit nguyên bản, xác minh provenance và so sánh định dạng với `axis33-v1` trước khi tạo split hoặc replay.
2. Chuẩn bị lab context, Metrics Server và KEDA. Dùng cùng trace tổng hợp cho các trial Fixed/HPA/KEDA và lưu Kafka lag, pod readiness và ID đối chiếu. Tái chạy Compose smoke với dữ liệu Colab khi đã review dữ liệu đó.
3. Review các session độc lập, chuẩn bị bundle thực, train và lưu báo cáo qualification. Tích hợp TFLM với đúng `axis33-v1`, đối chiếu golden INT8, và đo thời gian inference, arena, flash và heap.
4. Hoàn thiện chế độ MQTT xác thực TLS, retry/DLQ, idempotency và theo dõi heartbeat. Sau đó chạy lỗi có kiểm soát trên Compose và fixture deterministic trước các trial Fixed/HPA/KEDA.

# Kiểm thử và lưu bằng chứng

| Gate | Lệnh chính | Bằng chứng mong đợi |
| --- | --- | --- |
| Core | `python -m vibcloud.cli test -q` | Pytest pass. Compiler `g++` cho bài parity; dòng skip phải được ghi rõ. |
| Synthetic payload | `python -m vibcloud.cli demo offline` | JSON/CSV có 12 dòng theo scenario/mode. Payload bytes là tổng kích thước JSON của dữ liệu tổng hợp. |
| Config tĩnh | `docker compose --profile raw config --quiet` | Exit 0 với `.env`; kết quả xác minh Compose syntax, merge, dependencies, và biến môi trường. |
| Compose tích hợp | `python -m vibcloud.cli up --raw`, sau đó `python -m vibcloud.cli smoke` | MQTT QoS1, event và heartbeat trong InfluxDB, object MinIO đúng payload và dòng alert dry-run. |
| Firmware build | `pio run -d firmware` | Hai target mặc định cùng báo `SUCCESS`; `esp32dev` và `yolo_uno_diag_opi` là tùy chọn. |
| Hardware | `pio device list`, `flash_id`, monitor `g`, và `python -m scripts.capture ...` | USB thật, sensor identity, 500 dòng/cửa sổ, số liệu jitter/drop và review sidecar. |
| ML | `python -m ml.prepare ...` và `python -m ml.train ...` | Artifact INT8 và float32, manifest, golden vectors, so sánh qualification và nguồn dữ liệu rõ ràng. |

Lưu log/version/CSV dưới `results/` theo ngày hoặc run ID. Không ghi dataset hay credential trong thư mục bằng chứng. Xem [trạng thái dự án](PROJECT_STATUS.md) để biết gate nào đã chạy thực tế và gate nào đang chờ thiết bị hoặc cluster.

# Xử lý lỗi thường gặp

| Triệu chứng | Kiểm tra và cách xử lý |
| --- | --- |
| Không thấy `python` hoặc dependency | Dùng đường dẫn interpreter của venv trong [Windows](SETUP_WINDOWS.md) hoặc [Linux](SETUP_LINUX.md). Chạy lại bootstrap với Python 3.11/3.12. |
| Có PlatformIO IDE nhưng `pio` không tìm thấy | Dùng PlatformIO IDE Terminal. Kiểm tra `pio --version`; chạy `pio run -d firmware -e yolo_uno_diag`. |
| Không thấy cổng hoặc serial báo `Access denied` | Đóng mọi monitor, đổi cáp USB dữ liệu, chạy `python -m scripts.list_devices`. Linux kiểm tra group thiết bị; cổng có thể đổi sau BOOT/RESET. |
| `who_am_i=0x00` hoặc `read_ok=0` | Ngắt nguồn, kiểm tra VCC/GND và hướng chân I²C, scan lại và kiểm tra AD0. |
| Capture báo lỗi jitter hoặc stream gap | Kiểm tra `# STATS`, cáp, timeout và chọn session mới. Report lại min/max interval và errors/missed/dropped. |
| Compose smoke thoát trước publish | Dùng `docker compose ps --all` để kiểm tra `alert` và `processor`, để trống cấu hình Telegram cho dry-run, rồi chạy lại smoke. |
| Không có dữ liệu Grafana | Kiểm tra log `bridge` và `processor`, Grafana datasource UID `vibration-influx`, cùng Influx token lúc init volume. |
| Benchmark lag báo thiếu | Kiểm tra Kafka group `vibration-processor` và đủ 12 partition có offset. Giữ mẫu thiếu ở trạng thái thiếu trong phân tích. |

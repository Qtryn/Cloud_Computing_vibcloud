# Kịch bản demo 10–12 phút

Chạy chế độ synthetic đã xác minh theo [lệnh demo](DEMO_COMMANDS.md). Ba mức tải Compose được ghi trong báo cáo bằng chứng. Khi trình bày trên lab, dùng kết quả Fixed/HPA/KEDA sau khi đã đo với cùng trace.

Chạy các gate trước buổi demo. Chuẩn bị sẵn log thiết bị, Grafana, quyền cluster lab, biểu đồ từ ít nhất ba trial mỗi mode, và model đã duyệt. Kiểm tra [trạng thái](PROJECT_STATUS.md) để chỉ trình bày live những phần đã xác minh.

| Thời gian | Hành động và bằng chứng |
| --- | --- |
| 0–2 phút | Mở monitor board, kiểm tra MPU6050, sampling, heartbeat và version trên dashboard. |
| 2–4 phút | Quan sát anomaly an toàn trên rig hoặc chạy simulator có nhãn rõ. Theo dõi Kafka, InfluxDB, MinIO và cảnh báo. `python -m vibcloud.cli smoke` xác minh dry-run trước demo. |
| 4–7 phút | Tăng 10→50→100 thiết bị trong run lab và quan sát lag/readiness. Trình bày fixed/HPA/KEDA bằng evidence có sẵn. Cho workload giảm và quan sát scale down. |
| 7–9 phút | Gửi sự kiện vào Knative đã xác nhận có cold start, rồi xem log retraining job và kết quả qualification đã chạy. |
| 9–12 phút | Cập nhật model đã duyệt, đọc version ở heartbeat, trình bày rollback và so sánh edge/cloud từ trace đã đo. |

Demo offline hiện chạy bằng `python -m vibcloud.cli demo offline`. Kết quả hiển thị là dữ liệu simulator và kích thước JSON. Các bước với phần cứng, cluster và OTA cần bằng chứng riêng trước buổi demo.

# Ranh giới triển khai

| Bề mặt | Hiện có | Gate trước triển khai mạng |
| --- | --- | --- |
| MQTT | Broker demo ẩn danh, bind loopback. Bridge kiểm tra topic, phiên bản, payload tối đa 200.000 byte và cấu trúc JSON. | Listener private LAN/VPN có xác thực riêng theo thiết bị, ACL giới hạn topic, TLS xác minh CA và thử reconnect. |
| Kafka | Broker KRaft nội bộ, khóa partition theo thiết bị, ACK sau xác nhận Kafka. | Chính sách retry/DLQ và idempotency được kiểm thử với lỗi sink và rebalance. |
| InfluxDB/MinIO/Redis | Docker network nội bộ, MinIO console bind loopback. Kubernetes có policy ingress cho một phần storage. | Xác minh CNI áp dụng NetworkPolicy và thu hẹp credentials/policy theo workload. Không công khai endpoint nhạy cảm. |
| Model | Promotion kiểm tra hash và yêu cầu dữ liệu thực đã duyệt. | Xác minh chữ ký manifest, TLS download, compatibility, golden input, rollback, và key management trước khi cho phép firmware OTA model. |
| Bí mật | `.env` và `local_config.h` bị loại khỏi Git. | Tách credential theo service và thiết bị, định kỳ đổi khóa, hạn chế logs và quyền đọc registry. |

Khi báo lỗi, ghi phiên bản, tên service và mã lỗi. Loại thông tin xác thực và URL presigned trước khi chia sẻ log. Kiểm tra `.env` trước mỗi khởi động Compose hoặc Kubernetes.

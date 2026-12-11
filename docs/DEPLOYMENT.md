# Triển khai và smoke test

## Docker Compose trên Windows hoặc Linux

Cần Docker chạy Linux containers và Compose v2. Tạo `.env` từ `.env.example` bằng `Copy-Item .env.example .env` trên PowerShell hoặc `cp .env.example .env` trên Bash. Thay token và mật khẩu mặc định. Để trống hai biến Telegram cho smoke dry-run.

```sh
docker compose --profile raw config --quiet
python -m vibcloud.cli up --raw
python -m vibcloud.cli status
python -m vibcloud.cli smoke
```

`kafka-volume-init`, `topics` và `buckets` hoàn tất với exit 0. Job đầu cấp quyền ghi thư mục KRaft cho UID/GID 1000 của Kafka. Kafka, Mosquitto, InfluxDB, Redis và alert báo `healthy`. Smoke phải in ID MinIO đã ghi, hai ID InfluxDB và xác nhận `Pipeline smoke passed`. Mở Grafana tại `http://localhost:3000` với `GRAFANA_PASSWORD`. Dùng `python -m vibcloud.cli logs bridge processor alert` khi còn lỗi. `python -m vibcloud.cli down` dừng Compose và giữ volume. Nếu mới thay `.env` mà InfluxDB hoặc MinIO dùng volume đã có, kiểm tra lại thông tin xác thực lúc khởi tạo volume.

Compose build MinIO từ release `RELEASE.2025-10-15T17-29-55Z` bằng `deploy/minio/Dockerfile`. Build đầu tiên cần truy cập registry và Go module proxy. Standalone binary in `DEVELOPMENT.GOGET`; kiểm tra source commit từ `go version -m` và nhãn OCI của image. Với k3s, build cùng image và import vào node phù hợp hoặc dùng registry lab theo hướng dẫn trong README.

MQTT mặc định bind loopback. Để thiết bị vật lý kết nối vào broker trên Windows hoặc Linux, triển khai listener MQTT xác thực với ACL phù hợp và TLS trên private LAN/VPN trước, rồi dùng địa chỉ LAN/VPN của host từ firmware. `localhost` trong firmware là thiết bị và tên `mosquitto` chỉ có nghĩa trên mạng container. Kiểm tra kết nối riêng với người quản trị LAN. Profile thiết bị xác thực vẫn là gate triển khai.

## Lab Linux

Chỉ bắt đầu khi Compose smoke đạt. Kiểm tra `kubectl --context CONTEXT get nodes`, `kubectl --context CONTEXT top nodes` và quota trước khi chạy 10/50/100 thiết bị. Dùng `KUBE_CONTEXT` rõ ràng theo [autoscaling](AUTOSCALING.md). Để xem Grafana từ Windows bằng kubeconfig của lab, chạy `kubectl --context CONTEXT -n vibration port-forward svc/grafana 3000:3000` rồi mở `http://localhost:3000`. Nếu `Forbidden`, dùng kubeconfig do quản trị viên lab cấp cho đúng namespace. EKS là profile mở rộng sau khi qua gate lab.

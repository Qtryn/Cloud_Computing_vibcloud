# Thiết lập Linux

Cần Python 3.11 hoặc 3.12 với `venv`, Git và `g++`. Với firmware, dùng PlatformIO IDE hoặc `pio` trên `PATH`. Để chạy cloud cần Docker Engine ở chế độ Linux và Compose v2. k3s chạy trên Linux lab sau khi smoke test Compose đạt.

```sh
bash scripts/bootstrap.sh
.venv/bin/python -m vibcloud.cli test -q
.venv/bin/python -m vibcloud.cli demo offline
.venv/bin/python -m scripts.list_devices
```

Nếu `python3` trỏ sang một phiên bản khác, dùng `PYTHON=python3.12 bash scripts/bootstrap.sh`. Nếu tạo venv báo thiếu `ensurepip`, dùng bản Python có `venv` hoặc môi trường do nhóm quản lý. Chạy `g++ --version` khi parity bị skip. Demo ghi kết quả tổng hợp vào `results/local-offline/`.

Nếu `docker compose version` đạt nhưng `docker info` báo lỗi, kiểm tra daemon và quyền với quản trị viên máy. Để chạy trên lab xem [triển khai](DEPLOYMENT.md). Với lỗi mở cổng serial, xem [hướng dẫn board](HARDWARE_SETUP.md).

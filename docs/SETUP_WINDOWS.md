# Thiết lập Windows

Mở PowerShell ở thư mục gốc VibCloud với Python 3.11 hoặc 3.12 trên `PATH`. Để kiểm tra C++ parity, dùng GCC Windows (ví dụ MSYS2 UCRT64) và thêm thư mục `bin` của compiler vào `PATH` của terminal. Để build firmware, mở terminal của PlatformIO IDE hoặc bảo đảm `pio --version` chạy được. Docker Desktop với Linux containers là điều kiện riêng cho cloud.

```powershell
powershell -NoProfile -File scripts/bootstrap.ps1
.\.venv\Scripts\python.exe -m vibcloud.cli test -q
.\.venv\Scripts\python.exe -m vibcloud.cli demo offline
.\.venv\Scripts\python.exe -m scripts.list_devices
```

Doctor in phiên bản Python, dependency và công cụ có sẵn. Pytest in số bài đạt. Dòng `g++ unavailable` trong báo cáo skip cho biết C++ parity cần chạy lại sau khi chỉnh `PATH`. Demo sinh `results/local-offline/offline-demo.json` và `offline_payload.csv`. Nếu execution policy chặn bootstrap, tạo venv và cài gói trực tiếp mà không đổi system policy.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Khi Docker Desktop đã chạy, dùng `docker compose version` và `docker info --format '{{.OSType}}'` để kiểm tra Compose v2 và kết quả `linux`. Xem [triển khai và smoke test](DEPLOYMENT.md) và [kiểm tra YOLO UNO](HARDWARE_SETUP.md).

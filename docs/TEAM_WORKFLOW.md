# Quy trình làm việc nhóm

Clone cùng Git remote trên hai máy. Nếu đang dùng ZIP không có `.git`, giữ ZIP để đối chiếu và chuyển thay đổi đã review sang một bản clone đúng remote. Sau khi chọn workspace Git, tạo branch ngắn theo module và mở PR để kiểm tra chéo trước khi merge vào `main`.

Chạy `python -m vibcloud.cli test -q` và `python -m vibcloud.cli demo offline` trước PR. Với thay đổi firmware, ghi target, phiên bản toolchain, kết quả build và bằng chứng board nếu có. Với thay đổi cloud, ghi image digest, dữ liệu smoke, context/namespace và log. Đặt bằng chứng gọn trong `results/` để nhóm tái lập.

Giữ `.env`, firmware `local_config.h`, thư mục `data/`, model chưa duyệt và môi trường Python ở local. Chia sẻ dataset qua nơi lưu giữ được nhóm cấp quyền, kèm review sidecar và hash. Kiểm tra `git diff --check` trong bản clone. Nếu phát hiện file của partner đang sửa, phối hợp trước khi thay đổi chung.

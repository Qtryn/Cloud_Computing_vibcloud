# Thu dữ liệu vật lý

Xác nhận lệnh `g` trong [chẩn đoán](HARDWARE_SETUP.md) cho 500 mẫu hợp lệ. Tắt và ngắt nguồn quạt trước khi gắn cảm biến chắc chắn ở mặt ngoài vỏ. Giữ lồng bảo vệ và cố định dây ngoài vùng quay. Thu lúc máy đứng yên và ở các tốc độ vận hành bình thường, qua nhiều lần bật/tắt độc lập. Với bất thường cơ khí đã biết, chỉ dùng rig được giám sát và đủ che chắn. Ghi các điều kiện và lưu bằng chứng cho nhãn; dùng `anomaly` khi quan sát bất thường mà chưa xác nhận loại lỗi.

Với capture firmware đã được phép nạp, đóng Serial Monitor rồi chạy từ gốc repo. Thay `PORT` bằng cổng được `python -m scripts.list_devices` liệt kê.

```sh
python -m scripts.capture PORT data/fan-01-speed-low-a.csv --session fan-01-speed-low-a --device yolo-01 --label normal --condition speed-low --mount outer-motor-housing --windows 120
```

Kết quả mong đợi là `Captured 120 windows` cùng CSV và `.csv.json`. Mỗi cửa sổ có 500 dòng, timestamp tương đối µs và ba giá trị g. Sidecar có phạm vi tần số, khoảng cách mẫu min/max và `review_status` ban đầu là `unreviewed`. Người review kiểm tra chất lượng, thời điểm, lắp đặt và nhãn trước khi đặt `review_status` thành `approved` và thêm `reviewer`, `reviewed_at_utc` dạng UTC. Dữ liệu công khai phải có `source: public` và `provenance`. Chỉ resample về 500 Hz sau khi kiểm tra phương thức và chống aliasing.

Nếu báo `stream gap`, lỗi I²C hoặc jitter, lưu log từ firmware, xác nhận cáp và nguồn, rồi thu lại bằng session ID mới. `--legacy` dành cho firmware một cửa sổ của starter, với khoảng nghỉ giữa các cửa sổ. Dùng thư mục Git-ignored `data/` để lưu dữ liệu. Xem [quy trình TinyML](ML_PIPELINE.md) trước khi chọn split.

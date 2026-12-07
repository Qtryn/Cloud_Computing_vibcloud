# YOLO UNO và MPU6050

Cần YOLO UNO ESP32-S3, cáp USB dữ liệu, MPU6050 tương thích mức logic 3,3 V và PlatformIO. Kiểm tra chữ in trên module và revision PCB. Cấu hình OhStem dùng GPIO11/12, native USB và profile QIO 80 MHz với sơ đồ phân vùng 8 MB. Xác nhận flash qua `flash_id` trước khi chọn profile upload. [Board JSON của OhStem](https://raw.githubusercontent.com/AITT-VN/orc_hub_arduino_examples/main/boards/yolo_uno.json), [pin variant](https://github.com/AITT-VN/orc_hub_arduino_examples/blob/main/variants/yolo_uno/pins_arduino.h).

Đấu khi đã ngắt nguồn. Dùng đầu Grove I²C có ký hiệu trên board hoặc chân được đánh dấu đúng GPIO. Kiểm tra điện áp đầu VCC của breakout và đầu Grove trước khi nối.

| MPU6050 | YOLO UNO |
| --- | --- |
| SDA | GPIO11 / SDA |
| SCL | GPIO12 / SCL |
| GND | GND chung |
| VCC | Nguồn 3,3 V cho breakout hỗ trợ 3,3 V |
| AD0 | GND khi dùng địa chỉ `0x68` |

Dùng `VIBCLOUD_MPU_ADDRESS 0x69` trong `firmware/include/local_config.h` nếu AD0 kéo lên theo breakout. Hai đường I²C phải có pull-up lên 3,3 V. Dùng cáp ngắn, cắm USB trực tiếp khi chẩn đoán.

## Liệt kê cổng và xác nhận flash

```sh
python -m scripts.list_devices
pio device list
python -m pip install esptool==4.5.1
python -m esptool --chip esp32s3 --port PORT flash_id
```

Thay `PORT` bằng cổng vừa xuất hiện. Windows hiển thị dạng `COM...`, còn Linux thường là `/dev/ttyACM...` hoặc `/dev/ttyUSB...`. Kết quả phải nhận dạng ESP32-S3 và in `Detected flash size`. `flash_id` đọc nhận dạng qua bootloader serial. Đóng Serial Monitor trước lệnh. Nếu kết nối thất bại, giữ BOOT, nhấn và nhả RESET rồi nhả BOOT và thử lại cổng vừa xuất hiện. Trên Linux, kiểm tra chủ/group với `ls -l /dev/ttyACM* /dev/ttyUSB*`. Liên hệ quản trị viên nếu cần tham gia group của thiết bị và đăng nhập lại.

## Biên dịch và chẩn đoán

```sh
pio run -d firmware -e yolo_uno_diag -e yolo_uno_capture
```

Sau khi người vận hành chọn board và đồng ý nạp, dùng lệnh sau. Profile 8 MB cần board có ít nhất 8 MB. Chế độ mặc định không cấu hình bộ nhớ PSRAM. `psram_found=0` trong profile này chỉ phản ánh bộ nhớ mà firmware nhận diện với cấu hình hiện tại. Trên module đã xác nhận PSRAM octal, build `yolo_uno_diag_opi` để kiểm tra cấu hình đó trước khi quyết định dùng PSRAM cho runtime.

```sh
pio run -d firmware -e yolo_uno_diag --target upload --upload-port PORT
pio device monitor --port PORT --baud 921600
```

Nhấn RESET nếu cần để thấy `# DEVICE`, `# I2C`, `# MPU6050 who_am_i=0x68 read_ok=1` và `# READY`. Gửi `i` để đọc lại thông tin, `g` để xem một cửa sổ đo và `# STATS`. Mục tiêu kiểm tra ban đầu là 490–510 Hz theo timestamp host MCU, khoảng cách mẫu 1.000–3.000 µs, `errors=0`, `missed=0` và `dropped=0`. Độ đều của lần đọc thanh ghi cần được đo thực tế. Nếu dữ liệu lặp hoặc bỏ mẫu dưới tải, kiểm tra data-ready hoặc FIFO. `# WIFI skipped` là bình thường. Để test Wi-Fi chẩn đoán, định nghĩa `VIBCLOUD_WIFI_SSID` và `VIBCLOUD_WIFI_PASSWORD` trong `firmware/include/local_config.h`; firmware báo kết quả trong 10 giây và tắt Wi-Fi trước capture.

Nếu không thấy MPU6050, kiểm tra thứ tự SDA/SCL, mức điện áp, AD0 và địa chỉ quét. Nếu monitor trống, kiểm tra tốc độ, cổng đã đổi sau reset và cáp USB. Xem [thu dữ liệu](DATA_COLLECTION.md) sau khi có một cửa sổ hợp lệ.

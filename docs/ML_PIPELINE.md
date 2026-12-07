# Quy trình TinyML

Tạo `data/index.csv` với cột `path,split`, đường dẫn tương đối với file index. Mỗi session xuất hiện một lần, với review sidecar `.csv.json` đã được duyệt. `train` và `calibration` chỉ có session `normal`. `qualification` và `holdout` đều có session normal và bất thường, tách độc lập. Xem [quy trình thu dữ liệu](DATA_COLLECTION.md).

```sh
python -m ml.prepare data/index.csv data/reviewed.npz
python -m venv .venv-ml
```

Trong venv ML trên Linux dùng `.venv-ml/bin/python`, trên Windows dùng `.venv-ml\Scripts\python.exe`. Từ gốc repo, chạy với interpreter này.

```sh
python -m pip install -r ml/requirements.txt
python -m ml.train data/reviewed.npz models/fan-v1 --version fan-v1
```

Pipeline fit normalization trên train, dùng P99 của normal calibration và xuất `model.tflite`, `model-float32.tflite`, `manifest.json`, `golden.json`. Cần thư mục model mới. Manifest có scale, zero point, checksum, loại dataset và chỉ số qualification theo từng cửa sổ. Golden vectors dùng normalized features, INT8 input/output và điểm tái tạo. Nhãn holdout được giữ cho đánh giá cuối. Lỗi `review sidecar must explicitly approve` nghĩa là session chưa đủ review. Lỗi `duplicate recording session` cần sửa index, tránh chuyển cửa sổ giữa split.

Kiểm tra luồng huấn luyện trên sáu session tổng hợp có seed cố định trước khi có dữ liệu thực.

```sh
python -m scripts.synthetic_dataset data/synthetic-smoke
python -m ml.prepare data/synthetic-smoke/index.csv data/synthetic.npz --allow-synthetic
python -m ml.train data/synthetic.npz models/synthetic-check --version synthetic-check --epochs 2
```

Promotion chỉ nhận manifest thuộc dataset thực đã review và kiểm tra hash. Quy trình ký, registry và OTA trên board còn cần gate riêng trong [trạng thái dự án](PROJECT_STATUS.md).

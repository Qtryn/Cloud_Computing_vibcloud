# Thử nghiệm Fixed, HPA và KEDA

Cần pipeline Compose pass, cluster lab được xác định qua `KUBE_CONTEXT`, Metrics Server cho HPA và KEDA tương thích cho Kafka scaler. Kiểm tra `kubectl --context CONTEXT -n vibration get deploy processor` và `kubectl --context CONTEXT top pods -n vibration` trước khi thay đổi scaling. Lệnh scaling hiện dùng Bash và namespace `vibration`.

```sh
export KUBE_CONTEXT=CONTEXT
python -m vibcloud.cli scaling fixed
python -m vibcloud.cli benchmark --context "$KUBE_CONTEXT" --mode fixed --run fixed-trial1
python -m scripts.analyze_benchmark results/fixed-trial1
```

Lặp với `hpa` và `keda` sau khi consumer lag đã về baseline và workload trước đó đã kết thúc. Kiểm tra `kubectl --context "$KUBE_CONTEXT" -n vibration get hpa` để xác nhận bộ điều khiển đang hoạt động. Nếu KEDA CRD thiếu, cài qua quy trình của lab. Nếu HPA có metric `<unknown>`, kiểm tra Metrics Server và CPU request của processor. Các run tạo `samples.csv` và snapshot Kubernetes/Kafka. Script còn cần replay đầu vào cố định và kiểm tra completeness trước khi dùng kết quả để kết luận nghiên cứu.

Analyzer ước lượng diện tích lag theo hình thang cho các cặp mẫu liền nhau có lag, đồng thời in `lag_observed_seconds` để biết độ phủ. Replica-seconds tích phân theo số replica sẵn sàng của mẫu đầu mỗi khoảng. Khi đối chiếu latency và completeness, dùng số liệu lưu bền thay vì log chỉ còn lại từ pod sống sót.

```mermaid
flowchart LR
    T[Same workload trace] --> K[Kafka with 12 partitions]
    K --> P[Processor]
    F[Fixed replicas] --> P
    C[CPU HPA] --> P
    L[Kafka lag KEDA] --> P
    P --> M[Latency and delivered events]
    K --> M
```

Dùng duy nhất một chế độ trong mỗi run. Xem [protocol thí nghiệm](EXPERIMENTS.md) cho điều kiện so sánh, trial order và cách ghi số liệu.

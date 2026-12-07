# Edge / ML implementation gate

## Capture safely
Use the [YOLO UNO wiring and diagnostic guide](HARDWARE_SETUP.md) and [safe recording procedure](DATA_COLLECTION.md). The optional classic ESP32 target retains its own Arduino variant pins.

Capture uses a periodic timer task and a bounded queue of three one-second buffers. Serial output runs independently. Firmware reports I²C errors, missed timer ticks and dropped windows. Test actual sampling quality and sensor register freshness on the board. MPU6050 settings are ±4 g, divider 1 with DLPF enabled for nominal 500 Hz, and DLPF setting 1 with nominal 184 Hz acceleration bandwidth.

## Feature and model contract
500x3 g, per-axis remove mean, RMS, peak, crest, Hann window one-sided spectrum, eight bands [0,10,25,50,75,100,150,200,251) Hz. 33 features. Python and portable C++ reference DFT cross-checked on host. DFT is deliberately simple, not optimized; measure on ESP32 and replace with equivalent FFT if necessary. Don't switch to 512 bins without matching feature spec. Use normalization learned on train normal only. Dense AE 33→16→8→16→33, 1385 parameters (including biases), INT8 representative normal train set, score MSE on normalized feature vs dequantized output. Threshold quantile 99 on separate normal calibration after quantization. Persist quantization parameters from tensor; clip before int8 cast. Three consecutive windows > threshold; detection latency at least roughly 3 seconds for sustained anomalies, plus sampling alignment. Single spike may be intentionally missed; measure event recall separately.

## Prepare and train
Create `data/index.csv` and approve the relevant recording sidecars using the [ML workflow](ML_PIPELINE.md). Use distinct sessions across splits. Keep qualification samples and their ordering fixed across candidate evaluation and reserve the holdout.

```sh
python -m ml.prepare data/index.csv data/reviewed.npz
python -m pip install -r ml/requirements.txt # separate Python 3.11 env
python -m ml.train data/reviewed.npz models/v1 --version v1
```

Training exports manifest with metrics at **window level**, not final 3-window episode metric. Add session-aware scoring, false alerts/hour, time-to-detect, per-fault recall, F1 on untouched holdout and device/cloud feature parity before final qualification. `ml/promote.py` requires reviewed real qualification set and better F1/nondegraded recall; first model explicit bootstrap. Promotion is operator-assisted, not yet autonomous. Keep old model immutable; retry notification from registry on failures. MinIO presigned URL must use reachable hostname for ESP32; don't rewrite signed URL host. On k3s, use authenticated TLS reverse proxy or dedicated model-download endpoint.

## Next firmware gate
Integrate official ESP-IDF esp-tflite-micro component; keep acquisition on dedicated task, double buffer, feature/inference task, nonblocking MQTT task (bounded disk queue and dropped counter); NTP time sync, unique boot+sequence ID, heartbeat independent of event. Validate device inference output against host int8 interpreter and measure arena size/heap/latency. For model-only OTA (not firmware OTA), store model + signed manifest in A/B files or custom data partitions; download to inactive slot, verify SHA256/signature, tensor shape, feature version, schema and arena allocation, run golden input self-test, atomically persist active slot in NVS, keep previous model. On boot failure or excessive anomaly rate after update, revert and report rollback in heartbeat. Simulate bad hash, bad shape, power interruption and known-good fallback. These on-device functions remain to be implemented and tested; current code is capture + portable features only.

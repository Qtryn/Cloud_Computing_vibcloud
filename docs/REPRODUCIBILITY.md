# Reproducing the VibCloud verification

Run from the project root with the interpreter set up by the [Windows guide](SETUP_WINDOWS.md) or [Linux guide](SETUP_LINUX.md).

```sh
git fetch origin
git log --oneline main..origin/thang
git diff --name-status main...origin/thang
python -m vibcloud.cli doctor
python -m vibcloud.cli test -q
python -m vibcloud.cli demo offline
```

The Colab dataset location is open. Once supplied, preserve the source files and replace `RECORDING.csv` with the actual path. The audit command creates a fresh `data/audit` directory. Use an independent reviewed index to validate and train. Activate the isolated ML environment for the TensorFlow commands.

The retained delivery input uses `data/synthetic-demo/index.csv`, `data/synthetic-demo/dataset.npz` and `models/synthetic-demo/`. These directories remain Git-ignored. No retraining is required to repeat the saved evaluation.

```sh
python -m scripts.audit_dataset RECORDING.csv --output data/audit
python -m scripts.validate_dataset data/index.csv
python -m ml.prepare data/index.csv data/reviewed.npz
python -m ml.train data/reviewed.npz models/candidate-01 --version candidate-01
python -m ml.evaluate data/reviewed.npz --candidate models/candidate-01
```

The evaluation uses the existing RMS and PCA features and applies thresholds calibrated on normal data. It reuses the stored TensorFlow Lite thresholds and normalization for both model variants. Episode detection uses three consecutive windows within a session. Detection latency and false alarm rates use nominal window duration because the NPZ bundle does not preserve measured wall-clock timing.

For an approved capture CSV and sidecar, create a deterministic replay ledger or publish to the loopback broker. Install the cloud requirements into the active environment if running with `--publish`.

```sh
python -m scripts.replay_dataset RECORDING.csv --experiment trial01 --mode raw --devices 10 --output data/trial01.ndjson
python -m scripts.replay_dataset RECORDING.csv --experiment trial01 --mode raw --devices 10 --publish --speed 1
```

Use `--mode event` for the same PCA baseline used by the existing raw processor. `--event-keep` and `--seed` thin detected events deterministically. Use the same experiment ID to reproduce event IDs and a different ID for an independent trial. The current capture schema resets timestamps within each window. Replay retains the recording start and uses nominal window offsets for pacing, then assigns the actual publication timestamp for transport metrics. Exact inter-window recording timestamps require a source format that preserves them.

For infrastructure, follow [Compose and lab deployment](DEPLOYMENT.md) and [autoscaling](AUTOSCALING.md). With Docker Engine available, run `python -m vibcloud.cli up --raw` followed by `python -m vibcloud.cli smoke`. After selecting and checking the lab context, run `python -m vibcloud.cli scaling fixed`, `python -m vibcloud.cli benchmark --context CONTEXT --mode fixed --run fixed-trial1`, and `python -m scripts.analyze_benchmark results/fixed-trial1`. Repeat with the same workload for HPA and KEDA. The Colab replay and the Kubernetes controller comparison remain open verification gates.

To rebuild the English report, install `python-docx==1.2.0` in a separate report environment, then run `python reports/final/build_report.py`. The delivered PDF was exported with LibreOffice Writer 26.8.3 using `soffice --headless --convert-to pdf --outdir reports/final reports/final/FINAL_REPORT.docx`. The figures use the retained synthetic corpus. To regenerate them in fresh output directories, install `matplotlib==3.10.8` into the project environment and run `python -m scripts.synthetic_evidence data/synthetic-demo/index.csv --output evidence-run --figures evidence-run/figures --inventory evidence-run/inventory`.

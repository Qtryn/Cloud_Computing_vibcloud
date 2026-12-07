"""Write reproducible synthetic sessions for an offline ML smoke run."""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

from scripts.capture import FIELDS
from vibcloud.core import FS, signal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.output
    root.mkdir(parents=True, exist_ok=False)
    splits = [
        ("train", "normal"), ("calibration", "normal"), ("qualification", "normal"),
        ("qualification", "imbalance"), ("holdout", "normal"), ("holdout", "misalignment"),
    ]
    created_at = datetime.now(timezone.utc).isoformat()
    with (root / "index.csv").open("x", encoding="utf-8", newline="") as index:
        entries = csv.writer(index)
        entries.writerow(("path", "split"))
        for seed, (split, label) in enumerate(splits):
            rng = np.random.default_rng(seed)
            session = f"test-{seed}-{split}"
            name = session + ".csv"
            entries.writerow((name, split))
            windows = 32 if split == "train" else 12
            with (root / name).open("x", encoding="utf-8", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(FIELDS)
                for window in range(windows):
                    writer.writerows((session, label, window, i, i * 1_000_000 // FS, *sample)
                                     for i, sample in enumerate(signal(rng, label)))
            sidecar = {
                "session_id": session, "device_id": "simulated", "source": "synthetic",
                "operating_condition": "software fixture", "label": label, "mount": "simulated",
                "nominal_sampling_hz": FS, "sensor_range_g": 4, "windows": windows,
                "started_at_utc": created_at, "reviewer": "synthetic fixture generation",
                "reviewed_at_utc": created_at, "review_status": "approved",
            }
            (root / (name + ".json")).write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote six synthetic sessions to {root}")


if __name__ == "__main__":
    main()

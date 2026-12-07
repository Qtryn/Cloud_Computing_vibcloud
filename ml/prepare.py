"""Build a session-split dataset from approved CSVs and review sidecars."""

import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path

import numpy as np

from vibcloud.core import FAULTS, FS, N


SPLITS = ("train", "calibration", "qualification", "holdout")
LABELS = {"normal", "anomaly", *FAULTS}
AXES = ("ax_g", "ay_g", "az_g")


def require_utc(value):
    if not isinstance(value, str):
        raise ValueError("missing UTC timestamp")
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.utcoffset() is None or timestamp.utcoffset().total_seconds() != 0:
        raise ValueError("timestamp must include a UTC offset of zero")


def load_session(path, allow_synthetic=False):
    sidecar = path.with_suffix(path.suffix + ".json")
    review = json.loads(sidecar.read_text(encoding="utf-8"))
    if not isinstance(review, dict) or review.get("review_status") != "approved":
        raise ValueError("review sidecar must explicitly approve the session")
    for key in ("session_id", "device_id", "operating_condition", "mount", "reviewer"):
        if not isinstance(review.get(key), str) or not review[key].strip():
            raise ValueError(f"missing session metadata {key}")
    require_utc(review.get("started_at_utc"))
    require_utc(review.get("reviewed_at_utc"))
    source = review.get("source")
    if source not in ("hardware_serial", "public", "synthetic") or (source == "synthetic" and not allow_synthetic):
        raise ValueError("dataset requires an approved real recording or explicit synthetic mode")
    if source == "public" and not review.get("provenance"):
        raise ValueError("record source provenance for public data")
    label = review.get("label")
    if not isinstance(label, str) or label not in LABELS:
        raise ValueError("invalid session label")
    window_count = review.get("windows")
    if review.get("nominal_sampling_hz") != FS or type(window_count) is not int or window_count <= 0:
        raise ValueError("invalid sample rate or window count in review sidecar")
    sensor_range = float(review.get("sensor_range_g", 0))
    if not math.isfinite(sensor_range) or sensor_range <= 0:
        raise ValueError("invalid sensor range")

    windows = []
    timestamps = []
    values = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["session"] != review["session_id"] or row["label"] != label:
                raise ValueError("CSV session or label does not match its approved sidecar")
            if int(row["window"]) != len(windows) or int(row["sample"]) != len(values):
                raise ValueError("CSV has a missing, reordered or duplicate window or sample")
            xyz = [float(row[axis]) for axis in AXES]
            if any(not math.isfinite(axis) or abs(axis) > sensor_range for axis in xyz):
                raise ValueError("sample is non-finite or outside the declared range")
            values.append(xyz)
            timestamps.append(int(row["t_us"]))
            if len(values) == N:
                intervals = np.diff(timestamps)
                if timestamps[0] != 0 or intervals.min() < 1000 or intervals.max() > 3000:
                    raise ValueError("window violates the sampling jitter gate")
                if not 490 <= 1_000_000 * (N - 1) / timestamps[-1] <= 510:
                    raise ValueError("window violates the sampling rate gate")
                windows.append(np.asarray(values, dtype=np.float32))
                timestamps.clear()
                values.clear()
    if values or len(windows) != window_count:
        raise ValueError("CSV is incomplete or does not match the approved window count")
    return review["session_id"], source, label, windows


def prepare(index, *, allow_synthetic=False):
    batches = {split: [] for split in SPLITS}
    labels = {split: [] for split in SPLITS}
    sessions = {split: [] for split in SPLITS}
    seen = set()
    dataset_kind = None
    with index.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"path", "split"} <= set(reader.fieldnames or ()):
            raise ValueError("dataset index must have path and split columns")
        for entry in reader:
            split = entry["split"]
            if split not in SPLITS:
                raise ValueError(f"unknown dataset split {split}")
            if not entry["path"]:
                raise ValueError("dataset index has an empty path")
            path = index.parent / entry["path"]
            try:
                session, source, label, windows = load_session(path, allow_synthetic)
            except (OSError, KeyError, TypeError, ValueError) as error:
                raise ValueError(f"{path}: {error}") from error
            if session in seen:
                raise ValueError(f"duplicate recording session: {session}")
            seen.add(session)
            kind = "synthetic" if source == "synthetic" else "reviewed_real"
            if dataset_kind is not None and dataset_kind != kind:
                raise ValueError("use separate dataset bundles for synthetic and real sessions")
            dataset_kind = kind
            anomaly = int(label != "normal")
            if split in ("train", "calibration") and anomaly:
                raise ValueError(f"{split} requires approved normal sessions")
            batches[split].extend(windows)
            labels[split].extend([anomaly] * len(windows))
            sessions[split].extend([session] * len(windows))
    if any(not batches[split] for split in SPLITS):
        raise ValueError("four independent dataset splits are required")
    for split in ("qualification", "holdout"):
        if set(labels[split]) != {0, 1}:
            raise ValueError(f"{split} needs independent normal and anomalous sessions")
    return dict(
        train_normal=np.stack(batches["train"]), calibration_normal=np.stack(batches["calibration"]),
        qualification=np.stack(batches["qualification"]), qualification_labels=np.asarray(labels["qualification"]),
        qualification_sessions=np.asarray(sessions["qualification"]),
        holdout=np.stack(batches["holdout"]), holdout_labels=np.asarray(labels["holdout"]),
        holdout_sessions=np.asarray(sessions["holdout"]), dataset_kind=np.asarray(dataset_kind),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--allow-synthetic", action="store_true", help="allow a synthetic-only development dataset")
    args = parser.parse_args()
    try:
        data = prepare(args.index, allow_synthetic=args.allow_synthetic)
        with args.output.open("xb") as output:
            np.savez_compressed(output, **data)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Dataset preparation failed: {error}\n")
    print(f"Prepared {data['dataset_kind']} dataset at {args.output}")


if __name__ == "__main__":
    main()

"""Inventory input files without modifying them or inferring undocumented units."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
from zipfile import BadZipFile, ZipFile

from numpy.lib import format as npy_format

from scripts.capture import FIELDS
from vibcloud.core import N


def summarize(values):
    if not values:
        return None
    return dict(count=len(values), min=min(values), median=statistics.median(values), max=max(values))


def inspect_csv(path):
    windows = defaultdict(list)
    labels = Counter()
    malformed = missing = count = 0
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        columns = reader.fieldnames or []
        capture = set(FIELDS) <= set(columns)
        for row in reader:
            count += 1
            missing += sum(row.get(column) in (None, "") for column in columns)
            if None in row:
                malformed += 1
                continue
            if not capture:
                continue
            try:
                if not row["session"] or not row["label"]:
                    raise ValueError("empty session or label")
                window, sample, tick = (int(row[field]) for field in ("window", "sample", "t_us"))
                axes = tuple(float(row[field]) for field in ("ax_g", "ay_g", "az_g"))
                if not all(map(math.isfinite, axes)):
                    raise ValueError("non-finite acceleration")
            except (TypeError, ValueError):
                malformed += 1
                continue
            windows[row["session"], window].append((sample, tick, axes, row["label"]))
            labels[row["label"]] += 1
    result = dict(columns=columns, rows=count, missing_cells=missing, malformed_rows=malformed,
                  kind="vibcloud_capture" if capture else "unclassified_csv")
    if not capture:
        return result

    intervals, durations, rates = [], [], []
    duplicates = incomplete = timing_errors = conflicting_labels = duplicate_windows = 0
    fingerprints = set()
    for samples in windows.values():
        indices = [sample[0] for sample in samples]
        duplicates += len(indices) - len(set(indices))
        if indices != list(range(N)):
            incomplete += 1
        if len({sample[3] for sample in samples}) != 1:
            conflicting_labels += 1
        ticks = [sample[1] for sample in samples]
        deltas = [b - a for a, b in zip(ticks, ticks[1:])]
        timing_errors += sum(delta <= 0 for delta in deltas)
        intervals.extend(delta for delta in deltas if delta > 0)
        if len(ticks) > 1 and all(delta > 0 for delta in deltas):
            duration = ticks[-1] - ticks[0]
            durations.append(duration)
            if indices == list(range(len(indices))):
                rates.append(1_000_000 * (len(ticks) - 1) / duration)
        if indices == list(range(N)):
            fingerprint = hashlib.sha256(json.dumps([sample[2] for sample in samples]).encode()).digest()
            duplicate_windows += fingerprint in fingerprints
            fingerprints.add(fingerprint)
    result.update(sessions=sorted({key[0] for key in windows}), windows=len(windows),
                  axes=3, acceleration_units="g", timestamp_column="t_us",
                  label_sample_counts=dict(labels), duplicate_sample_indices=duplicates,
                  duplicate_windows=duplicate_windows, incomplete_or_unordered_windows=incomplete,
                  nonincreasing_intervals=timing_errors, conflicting_label_windows=conflicting_labels,
                  positive_interval_us=summarize(intervals), observed_span_us=summarize(durations),
                  observed_rate_hz=summarize(rates))
    sidecar = path.with_suffix(path.suffix + ".json")
    if sidecar.is_file():
        metadata = json.loads(sidecar.read_text(encoding="utf-8"))
        if isinstance(metadata, dict):
            result["declared_metadata"] = {field: metadata[field] for field in (
                "device_id", "source", "session_id", "label", "review_status", "nominal_sampling_hz"
            ) if field in metadata}
    return result


def inspect_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        prefix = handle.read(256)
        digest.update(prefix)
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    result = dict(path=path.as_posix(), bytes=path.stat().st_size, sha256=digest.hexdigest())
    if prefix.partition(b"\n")[0].rstrip(b"\r") == b"version https://git-lfs.github.com/spec/v1":
        result.update(kind="git_lfs_pointer", error="retrieve LFS object before analysis")
    elif path.suffix.lower() == ".csv":
        try:
            result.update(inspect_csv(path))
        except (OSError, ValueError, csv.Error) as error:
            result.update(kind="unreadable_csv", error=str(error))
    elif path.suffix.lower() in (".npy", ".npz"):
        result["kind"] = "numpy_headers"
        try:
            if path.suffix.lower() == ".npy":
                with path.open("rb") as handle:
                    result["arrays"] = {path.name: inspect_array_header(handle)}
            else:
                with ZipFile(path) as archive:
                    arrays = {}
                    for member in archive.infolist():
                        if not member.filename.endswith(".npy"):
                            continue
                        if member.filename in arrays:
                            raise ValueError("duplicate array name in NPZ archive")
                        with archive.open(member) as handle:
                            arrays[member.filename] = inspect_array_header(handle)
                    result["arrays"] = arrays
        except (OSError, ValueError, BadZipFile, EOFError) as error:
            result.update(kind="unreadable_numpy", error=str(error))
    else:
        result["kind"] = "inventory_only"
    return result


def inspect_array_header(handle):
    version = npy_format.read_magic(handle)
    if version == (1, 0):
        shape, column_major, dtype = npy_format.read_array_header_1_0(handle)
    elif version == (2, 0):
        shape, column_major, dtype = npy_format.read_array_header_2_0(handle)
    else:
        return {"header_version": list(version), "status": "header version requires separate review"}
    return dict(shape=list(shape), dtype=str(dtype), column_major=column_major, contains_objects=dtype.hasobject)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path, help="new directory for audit outputs")
    args = parser.parse_args()
    try:
        entries = [inspect_file(path) for path in args.inputs]
        args.output.mkdir(parents=True, exist_ok=False)
        with (args.output / "manifest.csv").open("x", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=("path", "bytes", "sha256", "kind"), extrasaction="ignore")
            writer.writeheader()
            writer.writerows(entries)
        with (args.output / "dataset_summary.json").open("x", encoding="utf-8") as handle:
            json.dump({"files": entries, "total_bytes": sum(entry["bytes"] for entry in entries)},
                      handle, indent=2, allow_nan=False)
            handle.write("\n")
    except OSError as error:
        parser.exit(1, f"Audit failed: {error}\n")
    print(f"Inventoried {len(entries)} files in {args.output}")
    return int(any("error" in entry for entry in entries))


if __name__ == "__main__":
    raise SystemExit(main())

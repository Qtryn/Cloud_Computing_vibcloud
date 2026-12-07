"""Summarize samples.csv from a measured Kubernetes trial."""

import argparse
import csv
import json
import math
from pathlib import Path
import statistics


def summarize(rows):
    timestamps = [float(row["epoch_s"]) for row in rows]
    ready = [int(row["ready_processors"]) for row in rows]
    lag = [int(row["consumer_lag"]) if row["consumer_lag"] else None for row in rows]
    if any(not math.isfinite(timestamp) for timestamp in timestamps):
        raise ValueError("sample timestamps must be finite")
    intervals = [b - a for a, b in zip(timestamps, timestamps[1:])]
    if any(interval <= 0 for interval in intervals):
        raise ValueError("sample timestamps must increase strictly")
    observed_lag = [sample for sample in lag if sample is not None]
    intervals_with_lag = [(elapsed, before, after) for elapsed, before, after in zip(intervals, lag, lag[1:])
                          if before is not None and after is not None]
    return {
        "samples": len(rows),
        "max_ready_replicas": max(ready, default=None),
        "max_lag": max(observed_lag, default=None),
        "mean_sampled_lag": statistics.mean(observed_lag) if observed_lag else None,
        "missing_lag_samples": len(rows) - len(observed_lag),
        "observation_seconds": sum(intervals),
        "lag_observed_seconds": sum(elapsed for elapsed, _, _ in intervals_with_lag),
        "lag_area_message_seconds": sum(elapsed * (before + after) / 2
                                        for elapsed, before, after in intervals_with_lag) if intervals_with_lag else None,
        "estimated_ready_processor_seconds": sum(elapsed * count for elapsed, count in zip(intervals, ready)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="trial directory containing samples.csv")
    args = parser.parse_args()
    with (args.run / "samples.csv").open(encoding="utf-8", newline="") as samples:
        report = summarize(list(csv.DictReader(samples)))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

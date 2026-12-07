"""Capture a session from the serial firmware as CSV with a review sidecar."""

import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import shutil
import tempfile
import time


SAMPLES = 500
LEGACY_FRAME = re.compile(r"# BEGIN errors=(\d+)")
STREAM_FRAME = re.compile(r"# BEGIN errors=(\d+) seq=(\d+) missed=(\d+) dropped=(\d+)")
FIELDS = ("session", "label", "window", "sample", "t_us", "ax_g", "ay_g", "az_g")


def read_line(port):
    line = port.read_until(b"\n", 256)
    if not line.endswith(b"\n"):
        raise ValueError("serial line missing, incomplete or longer than 256 bytes")
    return line.decode("ascii").strip()


def read_window(port, sequence, legacy=False):
    for _ in range(160):
        header = read_line(port)
        if header.startswith("# ERROR"):
            raise ValueError(header)
        if header.startswith("# BEGIN"):
            break
    else:
        raise ValueError("no capture frame after 160 serial lines")

    pattern = LEGACY_FRAME if legacy else STREAM_FRAME
    match = pattern.fullmatch(header)
    if match is None:
        raise ValueError(f"unexpected capture header: {header}")
    counts = tuple(map(int, match.groups()))
    if counts != ((0,) if legacy else (0, sequence, 0, 0)):
        raise ValueError(f"window {sequence} has an I2C error, missed tick or stream gap: {header}")

    rows = []
    timestamps = []
    for _ in range(SAMPLES):
        fields = read_line(port).split(",")
        if len(fields) != 4:
            raise ValueError(f"window {sequence} has an invalid sample row")
        timestamp, *axes = fields
        values = [float(axis) for axis in axes]
        if any(not math.isfinite(axis) or abs(axis) > 4 for axis in values):
            raise ValueError(f"window {sequence} has an invalid acceleration value")
        timestamps.append(int(timestamp))
        rows.append(fields)
    if read_line(port) != "# END":
        raise ValueError(f"window {sequence} is missing its end marker")
    intervals = [b - a for a, b in zip(timestamps, timestamps[1:])]
    if timestamps[0] != 0 or min(intervals) < 1000 or max(intervals) > 3000:
        raise ValueError(f"window {sequence} exceeds the sampling jitter gate")
    rate = 1_000_000 * (SAMPLES - 1) / timestamps[-1]
    if not 490 <= rate <= 510:
        raise ValueError(f"window {sequence} has an out-of-range sampling rate of {rate:.2f} Hz")
    return rows, (rate, min(intervals), max(intervals))


def collect(port, args, csv_output):
    writer = csv.writer(csv_output)
    writer.writerow(FIELDS)
    statistics = []
    try:
        if not args.legacy:
            port.write(b"c")
        for index in range(args.windows):
            if args.legacy:
                port.write(b"g")
            rows, stats = read_window(port, index + 1, args.legacy)
            statistics.append(stats)
            writer.writerows((args.session, args.label, index, sample, *row) for sample, row in enumerate(rows))
    finally:
        if not args.legacy and port.is_open:
            try:
                port.write(b"s")
            except OSError:
                pass
    rates, minima, maxima = zip(*statistics)
    return {"min_hz": min(rates), "max_hz": max(rates), "min_interval_us": min(minima), "max_interval_us": max(maxima)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port")
    parser.add_argument("output", type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("--windows", type=int, default=120)
    parser.add_argument("--device", help="physical device identifier recorded in the review sidecar")
    parser.add_argument("--condition", help="operating condition, such as low speed")
    parser.add_argument("--mount", help="sensor position and mounting method")
    parser.add_argument("--legacy", action="store_true", help="use the starter's one-window command")
    args = parser.parse_args()
    if args.windows < 1:
        parser.error("--windows must be positive")
    for field in (args.label, args.session):
        if not field.strip() or any(ord(char) < 32 for char in field):
            parser.error("label and session must be non-empty single-line values")
    review = args.output.with_suffix(args.output.suffix + ".json")
    if args.output.exists() or review.exists():
        parser.error("choose a new output path; the CSV and review sidecar must not exist")
    try:
        import serial
    except ImportError:
        parser.exit(1, "Install pyserial with python -m pip install -r requirements-dev.txt.\n")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8", newline="", dir=args.output.parent) as staged:
            with serial.Serial(args.port, 921600, timeout=5, write_timeout=2) as port:
                time.sleep(2)
                port.reset_input_buffer()
                started = datetime.now(timezone.utc).isoformat()
                start_tick = time.monotonic()
                quality = collect(port, args, staged)
            metadata = {
                "session_id": args.session, "device_id": args.device, "source": "hardware_serial",
                "operating_condition": args.condition, "label": args.label, "mount": args.mount,
                "nominal_sampling_hz": 500, "sensor_range_g": 4, "windows": args.windows,
                "nominal_sampled_seconds": args.windows, "started_at_utc": started,
                "capture_elapsed_seconds": time.monotonic() - start_tick,
                "mode": "one-window" if args.legacy else "continuous", "quality": quality,
                "review_status": "unreviewed",
            }
            staged.seek(0)
            with args.output.open("x", encoding="utf-8", newline="") as output:
                created.append(args.output)
                shutil.copyfileobj(staged, output)
            with review.open("x", encoding="utf-8") as sidecar:
                created.append(review)
                json.dump(metadata, sidecar, indent=2, ensure_ascii=False)
                sidecar.write("\n")
    except (OSError, ValueError, KeyboardInterrupt) as error:
        for path in created:
            path.unlink(missing_ok=True)
        parser.exit(1, f"Capture failed: {error or 'interrupted'}\n")

    print(f"Captured {args.windows} windows in {args.output}. Review metadata: {review}")


if __name__ == "__main__":
    main()

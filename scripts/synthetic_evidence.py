"""Analyze retained synthetic sessions and compare serialized raw and edge payloads."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from ml.prepare import load_session
from scripts.replay_dataset import messages
from vibcloud.contracts import encode
from vibcloud.core import FS, N, features


def draw_architecture(figures):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axis = plt.subplots(figsize=(10, 3.1), layout="constrained")
    axis.set(xlim=(0, 10), ylim=(0, 3.6))
    axis.axis("off")
    nodes = {
        "Synthetic replay": (1.05, 2.8), "MQTT broker": (3.0, 2.8), "Bridge": (4.8, 2.8),
        "Kafka": (6.35, 2.8), "Stream processor": (8.75, 2.8), "MinIO": (7.0, 1.52),
        "InfluxDB": (8.55, 1.52), "Alert": (9.55, 1.52), "Grafana": (8.55, .43),
    }
    for left, right in (("Synthetic replay", "MQTT broker"), ("MQTT broker", "Bridge"),
                        ("Bridge", "Kafka"), ("Kafka", "Stream processor"),
                        ("Stream processor", "MinIO"), ("Stream processor", "InfluxDB"),
                        ("Stream processor", "Alert"), ("InfluxDB", "Grafana")):
        axis.annotate("", xy=nodes[right], xytext=nodes[left],
                      arrowprops={"arrowstyle": "->", "color": "#395773", "shrinkA": 20, "shrinkB": 22})
    for name, (x, y) in nodes.items():
        axis.text(x, y, name, ha="center", va="center", fontsize=12,
                  bbox={"boxstyle": "round,pad=.35", "facecolor": "#edf3f7", "edgecolor": "#395773"})
    axis.text(.35, .43, "Verified local Docker Compose deployment", fontsize=12, color="#395773")
    fig.savefig(figures / "architecture.png", dpi=190)
    plt.close(fig)


def analyze(index, output, figures, inventory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    entries, sessions, traces, splits, fingerprints, files = [], [], {}, {}, {}, []
    duplicates = cross_split_duplicates = 0
    with index.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            path = index.parent / row["path"]
            session, source, label, windows = load_session(path, allow_synthetic=True)
            if source != "synthetic" or session in traces:
                raise ValueError("expected unique synthetic sessions")
            windows = np.asarray(windows)
            traces[session] = windows
            splits[session] = row["split"]
            sessions.append(dict(session=session, split=row["split"], label=label, windows=len(windows)))
            for file in (path, path.with_suffix(path.suffix + ".json")):
                files.append(dict(path=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                                  bytes=file.stat().st_size, session=session, source=source,
                                  label=label, split=row["split"]))
            for window in windows:
                key = hashlib.sha256(window.tobytes()).digest()
                if key in fingerprints:
                    duplicates += 1
                    cross_split_duplicates += int(fingerprints[key] != row["split"])
                fingerprints.setdefault(key, row["split"])
            entries.append((label, windows, np.stack([features(window) for window in windows])))

    output.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    draw_architecture(figures)
    inventory.mkdir(parents=True, exist_ok=True)
    with (inventory / "manifest.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(files[0]))
        writer.writeheader()
        writer.writerows(files)
    classes = Counter()
    for label, windows, _ in entries:
        classes[label] += len(windows)
    summary = dict(source="synthetic", sessions=sessions, classes=dict(classes),
                   windows=sum(classes.values()), samples=sum(classes.values()) * N,
                   sampling_hz=FS, axes=3, unit="g", features=33, duplicate_windows=duplicates,
                   exact_cross_split_duplicate_windows=cross_split_duplicates,
                   recording_bytes=sum(file["bytes"] for file in files if file["path"].endswith(".csv")))
    with (inventory / "dataset_summary.json").open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
        stream.write("\n")

    comparison = []
    for item in sessions:
        if item["split"] != "holdout":
            continue
        session, label = item["session"], item["label"]
        for mode in ("raw", "event"):
            encoded = [encode(message) for _, message in messages(traces[session], session=session,
                       source="synthetic", experiment="payload-study", mode=mode, devices=10,
                       start_ms=1800000000000, seed=42, event_keep=1)]
            comparison.append(dict(recording=label, mode=mode, logical_devices=10,
                                   windows_per_device=len(traces[session]), messages=len(encoded),
                                   payload_bytes=sum(map(len, encoded))))
    with (output / "edge-cloud-payload.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(comparison)

    colors = {"normal": "#21618c", "imbalance": "#a34824", "misalignment": "#517a43"}
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.8), layout="constrained")
    for label in classes:
        groups = [(w, f) for key, w, f in entries if key == label]
        window = groups[0][0][0, :, 0]
        values = np.concatenate([f for _, f in groups])
        color = colors.get(label, "#624979")
        axes[0, 0].plot(np.arange(N) / FS, window, color=color, label=label, alpha=.85, lw=.75)
        power = np.abs(np.fft.rfft((window - window.mean()) * np.hanning(N))) ** 2
        axes[0, 1].plot(np.fft.rfftfreq(N, 1 / FS), power, color=color, lw=1)
        for axis, column, title in ((axes[0, 2], 0, "RMS (g)"), (axes[1, 0], 1, "Peak (g)"),
                                    (axes[1, 1], 2, "Crest factor")):
            axis.hist(values[:, column], bins=10, histtype="step", color=color, lw=1.4)
            axis.set(xlabel=title, ylabel="Windows")
        axes[1, 2].plot(np.arange(1, 9), values[:, 3:11].mean(axis=0), marker="o", ms=3, color=color)
    axes[0, 0].set(xlabel="Time (s)", ylabel="X acceleration (g)", xlim=(0, .35))
    axes[0, 0].legend(frameon=False, fontsize=8)
    axes[0, 1].set(xlabel="Frequency (Hz)", ylabel="Relative FFT power", xlim=(0, 150))
    axes[1, 2].set(xlabel="FFT energy band", ylabel="Mean X energy (g²)", xticks=range(1, 9))
    fig.savefig(figures / "synthetic-signals.png", dpi=190)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.1), layout="constrained")
    axes[0].bar(list(classes), list(classes.values()), color=[colors.get(x, "#624979") for x in classes])
    axes[0].set(ylabel="Windows", title="Synthetic class counts")
    labels = [f"{row['recording']}\n{row['mode']}" for row in comparison]
    axes[1].bar(labels, [row['payload_bytes'] / 1024 for row in comparison],
                color=["#21618c" if row['mode'] == "raw" else "#a34824" for row in comparison])
    axes[1].set(ylabel="Serialized payload (KiB)", title="Ten-device payload comparison")
    fig.savefig(figures / "workload-comparison.png", dpi=190)
    plt.close(fig)
    print(json.dumps({"dataset": summary, "comparison": comparison}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--figures", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    args = parser.parse_args()
    analyze(args.index, args.output, args.figures, args.inventory)


if __name__ == "__main__":
    main()

"""One-factor sensitivity analysis of the lag-based control policy."""

import csv

import matplotlib.pyplot as plt
import numpy as np

from . import autoscaling_sim as sim


CASES = {
    "Lag target": ("lag_target", [15, 30, 60, 120]),
    "Startup delay": ("startup_delay", [5, 10, 30, 60]),
    "Effective replica cap": ("replica_cap", [2, 3, 6, 12]),
}
METRICS = ("peak_lag", "p95_completion_s", "pod_seconds", "lag_area", "remaining", "peak_ready")


def write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run(output, figures):
    rows = []
    aggregates = []
    for dimension, (option, values) in CASES.items():
        for value in values:
            group = []
            for seed in sim.SEEDS:
                _, metrics = sim.simulate(sim.workload(seed), "Lag-based", "IO-bound", **{option: value})
                group.append(dict(dimension=dimension, value=value, seed=seed, **metrics))
            rows.extend(group)
            aggregates.append(dict(dimension=dimension, value=value, **{
                key: float(np.mean([row[key] for row in group])) for key in METRICS
            }))
    write(output / "sensitivity_runs.csv", rows)
    write(output / "sensitivity_summary.csv", aggregates)

    fig, axes = plt.subplots(3, 2, figsize=(9, 7.8), layout="constrained")
    for row_index, (dimension, (_, values)) in enumerate(CASES.items()):
        group = [row for row in aggregates if row["dimension"] == dimension]
        for axis, (metric, label) in zip(axes[row_index], (
            ("peak_lag", "Mean peak backlog (events)"), ("pod_seconds", "Mean ready-worker seconds")
        )):
            axis.plot(values, [row[metric] for row in group], marker="o", linewidth=1.6)
            axis.set_xlabel(dimension)
            axis.set_ylabel(label)
            axis.set_xticks(values)
            axis.grid(alpha=.22)
    fig.savefig(figures / "sensitivity.pdf")
    plt.close(fig)
    return rows

"""Static capacity controls for the FIFO simulation."""

import csv

from . import autoscaling_sim as sim


def run(output):
    rows = []
    for replicas in (3, 6):
        for seed in sim.SEEDS:
            _, metrics = sim.simulate(sim.workload(seed), "Fixed", "IO-bound", initial_replicas=replicas)
            rows.append(dict(replicas=replicas, seed=seed, **metrics))
    with (output / "fixed_capacity_runs.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return rows

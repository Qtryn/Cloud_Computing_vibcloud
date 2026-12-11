# CO3143 autoscaling experiments

The model compares Fixed, CPU-HPA-inspired, and Kafka-lag-based control in a discrete-time FIFO queue. It uses no Kubernetes API and makes no runtime performance claim for a cluster.

Run from the repository root in Python 3.11 or 3.12:

```sh
python -m pip install -r experiments/autoscaling/requirements.txt
python -m experiments.autoscaling.run_all
```

Use `--output PATH` for a second run. The runner creates a new directory, checks conservation at every second, writes three vector plots and compares the regenerated 22 CSV tables and traces with the supplied results. It preserves regenerated files if a comparison fails. The original figures are in the [report](../../reports/final/latex/figures).

| Study | Runs | Configuration |
| --- | ---: | --- |
| [Baseline](results/baseline) | 18 | Three strategies × CPU-bound and I/O-bound profiles × seeds 42, 43, 44 |
| [Sensitivity](results/sensitivity) | 36 | Lag target 15/30/60/120, startup delay 5/10/30/60 s, or useful worker cap 2/3/6/12, one factor at a time |
| [Fixed-capacity controls](results/fixed_capacity) | 6 | Three or six always-ready workers × the same three seeds |

Each 1,200 s run uses 10→50→100→10 logical devices over the first 720 s and observes drainage for another 480 s. Arrivals are Poisson with an expected 0.2 events/device/s. The base worker capacity is 8 events/s, the default dynamic range is 1–12 workers and comparisons share a seeded arrival trace. All supplied runs drain fully. Percentiles are computed from completed events. Seed-level variation is available in the CSVs.

| Workload | Controller | Mean peak backlog (events) | Mean per-run P95 completion delay (s) | Mean worker-seconds |
| --- | --- | ---: | ---: | ---: |
| CPU-bound | Fixed 1 | 2,436 | 287.33 | 1,200 |
| CPU-bound | CPU-HPA | 55.33 | 2.33 | 2,476.67 |
| CPU-bound | Lag-based | 216 | 8.67 | 1,901.67 |
| I/O-bound | Fixed 1 | 2,436 | 287.33 | 1,200 |
| I/O-bound | CPU-HPA | 2,436 | 287.33 | 1,200 |
| I/O-bound | Lag-based | 216 | 8.67 | 1,901.67 |

The fixed 3- and 6-worker controls consume 3,600 and 7,200 worker-seconds. Each row of the sensitivity and control files includes conservation counts, queue area and drain time. The replay comparison was verified with NumPy 2.2.6 and Matplotlib 3.10.8.

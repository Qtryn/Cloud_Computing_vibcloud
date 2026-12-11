"""Regenerate all CO3143 simulation CSVs and compare them with the submission."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from .scripts import autoscaling_sim, fixed_capacity, sensitivity


SOURCE_RESULTS = Path(__file__).resolve().parent / "results"


def read_table(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.reader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/local-autoscaling"),
                        help="create a new directory for regenerated results")
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    for name in ("baseline", "sensitivity", "fixed_capacity", "figures"):
        (output / name).mkdir()
    baseline = autoscaling_sim.run(output / "baseline", output / "figures")
    supplementary = sensitivity.run(output / "sensitivity", output / "figures")
    controls = fixed_capacity.run(output / "fixed_capacity")

    counts = (len(baseline), len(supplementary), len(controls))
    if counts != (18, 36, 6):
        raise SystemExit(f"Unexpected run counts: {counts}")
    reference = {path.relative_to(SOURCE_RESULTS) for path in SOURCE_RESULTS.rglob("*.csv")}
    generated = {path.relative_to(output) for path in output.rglob("*.csv")}
    mismatches = sorted(reference ^ generated)
    mismatches.extend(path for path in sorted(reference & generated)
                      if read_table(SOURCE_RESULTS / path) != read_table(output / path))
    if mismatches:
        raise SystemExit("CSV differences (regenerated files preserved): " + ", ".join(map(str, mismatches)))
    print(f"18 baseline + 36 sensitivity + 6 fixed-capacity runs; {len(reference)} CSVs match the supplied report.")


if __name__ == "__main__":
    main()

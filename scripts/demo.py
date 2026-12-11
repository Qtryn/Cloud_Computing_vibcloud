"""Run the local synthetic cloud demonstration with an already reviewed fixture."""

import argparse
from pathlib import Path
import subprocess
import sys
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", type=Path, default=Path("data/synthetic-demo"))
    parser.add_argument("--devices", type=int, choices=(1, 10, 50, 100), default=10)
    parser.add_argument("--start", action="store_true", help="start the loopback Docker Compose stack first")
    args = parser.parse_args()
    run_id = uuid.uuid4().hex[:10]
    normal = args.sessions / "test-4-holdout.csv"
    anomaly = args.sessions / "test-5-holdout.csv"
    if not normal.is_file() or not anomaly.is_file():
        parser.error("expected the retained VibCloud synthetic holdout recordings")
    if args.start:
        subprocess.run(["docker", "compose", "--profile", "raw", "up", "-d", "--build",
                        "--scale", "vib-sim=0", "--wait", "--wait-timeout", "240"], check=True)
    subprocess.run([sys.executable, "-m", "vibcloud.cli", "smoke"], check=True)
    for label, recording in (("normal", normal), ("misalignment", anomaly)):
        experiment = f"demo-{run_id}-{label}"
        subprocess.run([sys.executable, "-m", "scripts.replay_dataset", str(recording), "--experiment", experiment,
                        "--devices", str(args.devices), "--mode", "event", "--allow-synthetic", "--publish"], check=True)
        print(f"Published synthetic replay {experiment} for {args.devices} logical devices.", flush=True)


if __name__ == "__main__":
    main()

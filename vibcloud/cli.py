"""Cross-platform entry point for the local development workflow."""

import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose"]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m vibcloud.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check core and optional dependencies")
    commands.add_parser("test", help="run pytest (additional arguments are forwarded)", add_help=False)
    demo = commands.add_parser("demo", help="run a development demonstration")
    demo.add_argument("mode", choices=["offline", "ui"], help="offline: payload report; ui: simulated web dashboard")
    demo.add_argument("--output", type=Path, help="override the offline evidence directory")
    demo.add_argument("--port", type=int, default=8050, help="dashboard port on 127.0.0.1 (ui mode)")
    demo.add_argument("--no-browser", action="store_true", help="do not open a browser (ui mode)")
    up = commands.add_parser("up", help="build and start the Compose stack")
    up.add_argument("--raw", action="store_true", help="include the raw-mode worker")
    commands.add_parser("down", help="stop Compose and keep its persistent volumes")
    commands.add_parser("status", help="show Compose service state")
    logs = commands.add_parser("logs", help="show Compose logs")
    logs.add_argument("services", nargs="*")
    logs.add_argument("-f", "--follow", action="store_true")
    simulate = commands.add_parser("simulate", help="run one simulated MQTT device")
    simulate.add_argument("--device", required=True)
    simulate.add_argument("--mode", choices=["edge", "raw"], default="edge")
    commands.add_parser("smoke", help="exercise the running local stack in dry-run mode")
    commands.add_parser("benchmark", help="record Kubernetes observations (see benchmark --help)", add_help=False)
    scaling = commands.add_parser("scaling", help="select a scaling mode in the configured lab context")
    scaling.add_argument("mode", choices=["fixed", "hpa", "keda"])
    args, forwarded = parser.parse_known_args(argv)
    if forwarded and args.command not in {"test", "benchmark"}:
        parser.error("unrecognized arguments: " + " ".join(forwarded))

    match args.command:
        case "doctor":
            from scripts.doctor import main as doctor

            return doctor()
        case "test":
            command = [sys.executable, "-m", "pytest", *forwarded]
        case "demo" if args.mode == "ui":
            from vibcloud.dashboard import serve

            return serve(args.port, not args.no_browser)
        case "demo":
            from scripts.offline_demo import run as offline_demo

            offline_demo(args.output or ROOT / "results" / "local-offline")
            return 0
        case "up":
            profile = ["--profile", "raw"] if args.raw else []
            command = [*COMPOSE, *profile, "up", "-d", "--build"]
        case "down":
            command = [*COMPOSE, "down"]
        case "status":
            command = [*COMPOSE, "ps", "--all"]
        case "logs":
            command = [*COMPOSE, "logs", *(["--follow"] if args.follow else []), *args.services]
        case "simulate":
            command = [*COMPOSE, "run", "--rm", "-e", f"DEVICE_ID={args.device}", "-e", f"MODE={args.mode}", "vib-sim"]
        case "smoke":
            command = [sys.executable, "-m", "scripts.smoke_test"]
        case "benchmark":
            command = [sys.executable, "-m", "scripts.benchmark", *forwarded]
        case "scaling":
            command = ["bash", "scripts/scaling-mode.sh", args.mode]
    try:
        return subprocess.run(command, cwd=ROOT).returncode
    except (FileNotFoundError, PermissionError) as error:
        print(f"Unable to run {command[0]}: {error}. Run the doctor command.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())

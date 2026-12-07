"""Verify the Compose application from broker publish through storage and dry-run alert."""

import subprocess
import sys
import time
import uuid


def main():
    compose = ["docker", "compose"]
    device = "smoke-" + uuid.uuid4().hex[:12]
    guard = 'import os; raise SystemExit(bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID")))'
    try:
        subprocess.run([*compose, "exec", "-T", "alert", "python", "-c", guard], check=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        print("Start the Compose stack and configure the alert service for dry-run before a smoke test.", file=sys.stderr)
        return 1
    try:
        subprocess.run([*compose, "exec", "-T", "processor", "python", "-m", "vibcloud.smoke",
                        "--device", device], check=True, timeout=100)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            result = subprocess.run([*compose, "logs", "--no-color", "--since", "3m", "alert"],
                                    check=True, capture_output=True, text=True, timeout=10)
            if any(line.endswith(f"DRY RUN alert {device}") for line in result.stdout.splitlines()):
                print(f"Pipeline smoke passed, including dry-run alert for {device}.")
                return 0
            time.sleep(1)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Compose smoke failed: {error}", file=sys.stderr)
        return 1
    print(f"Dry-run notification for {device} was missing from alert logs.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

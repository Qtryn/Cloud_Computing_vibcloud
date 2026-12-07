"""Inspect the current environment without changing it."""

import importlib.metadata
import platform
import shutil
import subprocess
import sys


def probe(command, guidance):
    if not shutil.which(command[0]):
        print(f"[missing] {' '.join(command)}. {guidance}")
        return False
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"[unavailable] {' '.join(command)}. {error}. {guidance}")
        return False
    if result.returncode:
        print(f"[unavailable] {' '.join(command)} (exit {result.returncode}). {guidance}")
        return False
    version = (result.stdout or result.stderr).strip().splitlines()
    print(f"[ok] {version[0] if version else ' '.join(command)}")
    return True


def main():
    print(f"Host {platform.system()} {platform.machine()}")
    print(f"Python {platform.python_version()} at {sys.executable}")
    core_ready = sys.version_info[:2] in {(3, 11), (3, 12)}
    if not core_ready:
        print("[unsupported] Recreate .venv with Python 3.11 or 3.12 for core development.")
    for dependency in ("numpy", "pytest", "pyserial", "PyYAML"):
        try:
            print(f"[ok] {dependency} {importlib.metadata.version(dependency)}")
        except importlib.metadata.PackageNotFoundError:
            print(f"[missing] {dependency}. Run python -m pip install -r requirements-dev.txt.")
            if dependency in {"numpy", "pytest"}:
                core_ready = False

    probe(["git", "--version"], "Install Git for team collaboration.")
    probe(["g++", "--version"], "Add a host C++ compiler to PATH for parity tests.")
    probe(["pio", "--version"], "Use the PlatformIO IDE terminal or install `platformio` into a local environment.")
    if probe(["docker", "compose", "version"], "Install Docker with Compose v2 for cloud integration."):
        probe(["docker", "info", "--format", "Docker engine {{.ServerVersion}} ({{.OSType}}/{{.Architecture}})"],
              "Start the Docker engine and select a Linux-container context.")
    probe(["kubectl", "version", "--client"], "Install kubectl for cluster work.")
    probe(["helm", "version", "--short"], "Install Helm if deploying KEDA to the lab cluster.")
    return 0 if core_ready else 1


if __name__ == "__main__":
    raise SystemExit(main())

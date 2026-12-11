import json
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
import pytest

from vibcloud.core import FAULTS, FEATURE_VERSION, features, signal


@pytest.fixture
def golden_window():
    path = Path(__file__).with_name("fixtures") / "axis33-v1-multitone.json"
    recipe = json.loads(path.read_text(encoding="utf-8"))
    assert recipe["feature_version"] == FEATURE_VERSION
    t = np.arange(recipe["samples_per_axis"]) / recipe["sampling_hz"]
    axes = [axis["dc_g"] + sum(amplitude * np.sin(2 * np.pi * frequency * t)
                              for frequency, amplitude in axis["tones_hz_and_g"]) for axis in recipe["axes"]]
    return np.column_stack(axes).astype(np.float32), np.ravel(recipe["expected_axis_major"])


def test_python_feature_order_against_golden_vector(golden_window):
    window, expected = golden_window
    np.testing.assert_allclose(features(window), expected, rtol=2e-5, atol=1e-7)


@pytest.mark.skipif(not shutil.which("g++"), reason="g++ unavailable")
def test_cpp_parity(tmp_path, golden_window):
    exe = tmp_path / ("features.exe" if os.name == "nt" else "features")
    source = Path(__file__).resolve().parents[1] / "firmware" / "host" / "features_cli.cpp"
    subprocess.run(["g++", "-std=c++17", "-O2", str(source), "-o", str(exe)], check=True)
    cases = [golden_window]
    for fault in ("normal", *FAULTS):
        window = signal(np.random.default_rng(12), fault)
        cases.append((window, features(window)))
    for window, expected in cases:
        samples = " ".join(str(float(value)) for value in window.ravel())
        output = subprocess.check_output([str(exe)], input=samples, text=True)
        np.testing.assert_allclose(np.fromstring(output, sep="\n"), expected, rtol=2e-5, atol=1e-7)

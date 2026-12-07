import csv
import json

import numpy as np
import pytest

from ml.prepare import load_session, prepare
from scripts.capture import FIELDS


def write_session(path, label="normal", status="approved", source="hardware_serial", rows=500):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows((path.stem, label, 0, i, i * 2000, 0, 0, 0) for i in range(rows))
    review = dict(session_id=path.stem, device_id="test-board", operating_condition="stationary",
                  mount="test fixture", reviewer="test reviewer", started_at_utc="2026-12-05T01:00:00Z",
                  reviewed_at_utc="2026-12-05T02:00:00Z", source=source, label=label, windows=1,
                  nominal_sampling_hz=500, sensor_range_g=4, review_status=status)
    path.with_suffix(".csv.json").write_text(json.dumps(review), encoding="utf-8")


def test_preparation_preserves_independent_sessions(tmp_path):
    index = tmp_path / "index.csv"
    entries = [("train", "normal"), ("calibration", "normal"), ("qualification", "normal"),
               ("qualification", "anomaly"), ("holdout", "normal"), ("holdout", "anomaly")]
    with index.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("path", "split"))
        for number, (split, label) in enumerate(entries):
            path = tmp_path / f"session-{number}.csv"
            write_session(path, label)
            writer.writerow((path.name, split))
    data = prepare(index)
    assert data["train_normal"].shape == (1, 500, 3)
    assert data["dataset_kind"].item() == "reviewed_real"
    np.testing.assert_array_equal(data["qualification_labels"], [0, 1])
    assert set(data["qualification_sessions"]).isdisjoint(data["holdout_sessions"])
    with index.open("a", encoding="utf-8") as stream:
        stream.write("session-0.csv,holdout\n")
    with pytest.raises(ValueError, match="duplicate recording session"):
        prepare(index)


@pytest.mark.parametrize("options,reason", [
    ({"rows": 499}, "incomplete"),
    ({"status": "unreviewed"}, "approve"),
    ({"label": "unidentified"}, "invalid session label"),
    ({"source": "synthetic"}, "explicit synthetic mode"),
])
def test_preparation_rejects_invalid_or_unapproved_inputs(tmp_path, options, reason):
    recording = tmp_path / "session.csv"
    write_session(recording, **options)
    with pytest.raises(ValueError, match=reason):
        load_session(recording)

import numpy as np
import json

import pytest

from scripts.replay_dataset import messages, read_trace


def test_raw_replay_is_deterministic_and_maps_logical_devices():
    options = dict(session="recording-a", source="synthetic", experiment="trial1", mode="raw", devices=2,
                   start_ms=1796947200000, seed=42, event_keep=1.0)
    windows = np.zeros((2, 500, 3))
    trace = list(messages(windows, **options))
    assert trace == list(messages(windows, **options))
    assert [offset for offset, _ in trace] == [0, 0, 1000, 1000]
    assert {message["device_id"] for _, message in trace} == {"trial1-1", "trial1-2"}
    assert len({message["event_id"] for _, message in trace}) == 4
    assert trace[-1][1]["timestamp_ms"] == options["start_ms"] + 1000
    assert trace[-1][1]["dataset_source"] == "synthetic"
    assert trace[-1][1]["source"] == "replay-synthetic"


def test_saved_trace_preserves_ids_and_rejects_duplicate_rows(tmp_path):
    trace = list(messages(np.zeros((1, 500, 3)), session="sample", source="synthetic", experiment="trial2",
                          mode="raw", devices=2, start_ms=1796947200000, seed=42, event_keep=1.0))
    path = tmp_path / "trace.ndjson"
    lines = [json.dumps(dict(offset_ms=offset, message=message)) for offset, message in trace]
    path.write_text("\n".join(lines), encoding="utf-8")
    assert read_trace(path) == trace
    path.write_text("\n".join(lines + [lines[0]]), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate event ID"):
        read_trace(path)

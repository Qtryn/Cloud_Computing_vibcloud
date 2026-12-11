import hashlib
import json

import pytest

from ml.model_activation import ModelSlots
from vibcloud.core import FEATURE_VERSION


def write_bundle(root, version, *, payload=None, **overrides):
    root.mkdir()
    blob = b"\x08\x00\x00\x00TFL3" + (payload or version.encode())
    manifest = {
        "version": version, "feature_version": FEATURE_VERSION,
        "size_bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(),
    }
    (root / "manifest.json").write_text(json.dumps(manifest | overrides), encoding="utf-8")
    (root / "model.tflite").write_bytes(blob)
    return root


def pass_check(_blob, _manifest):
    return True


def test_activation_retry_persists_previous_and_rolls_back(tmp_path):
    first = write_bundle(tmp_path / "first", "v1")
    second = write_bundle(tmp_path / "second", "v2")
    db = tmp_path / "slots.db"
    with ModelSlots(db) as slots:
        assert slots.active_version() is None
        assert slots.stage_and_activate(first, pass_check) == "v1"
        assert slots.stage_and_activate(second, pass_check) == "v2"
        slots.stage_and_activate(second, pass_check)
    with ModelSlots(db) as slots:
        assert slots.active_version() == "v2"
        assert slots.rollback() == "v1"
        with pytest.raises(ValueError, match="no previous model"):
            slots.rollback()


def test_rejected_states_do_not_change_active_model(tmp_path):
    first = write_bundle(tmp_path / "first", "v1")
    corrupt = write_bundle(tmp_path / "corrupt", "v2", sha256="0" * 64)
    wrong_schema = write_bundle(tmp_path / "schema", "v3", feature_version="other")
    failed_self_test = write_bundle(tmp_path / "probe", "v4")
    conflict = write_bundle(tmp_path / "conflict", "v1", payload=b"changed")
    with ModelSlots(tmp_path / "slots.db") as slots:
        slots.stage_and_activate(first, pass_check)
        for bundle, callback, error in (
            (corrupt, pass_check, "identity mismatch"),
            (wrong_schema, pass_check, "feature version mismatch"),
            (failed_self_test, lambda *_: False, "failed self-test"),
            (conflict, pass_check, "already exists"),
        ):
            with pytest.raises(ValueError, match=error):
                slots.stage_and_activate(bundle, callback)
            assert slots.active_version() == "v1"

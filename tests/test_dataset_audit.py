import numpy as np

from scripts.audit_dataset import inspect_file


def test_payload_report_has_no_inferred_signal_properties(tmp_path):
    path = tmp_path / "summary.csv"
    path.write_text("scenario,mode,windows\nnormal,raw,60\n", encoding="utf-8")
    result = inspect_file(path)
    assert result["kind"] == "unclassified_csv"
    assert result["rows"] == 1
    assert "observed_rate_hz" not in result


def test_capture_audit_recovers_timing_and_detects_duplicate_index(tmp_path):
    path = tmp_path / "capture.csv"
    path.write_text("session,label,window,sample,t_us,ax_g,ay_g,az_g\n"
                    "run,normal,0,0,0,0,0,1\nrun,normal,0,1,2500,0,0,1\n"
                    "run,normal,0,2,5000,0,0,1\nrun,normal,1,0,0,0,0,1\n"
                    "run,normal,1,0,0,0,0,1\n", encoding="utf-8")
    result = inspect_file(path)
    assert result["observed_rate_hz"]["median"] == 400
    assert result["duplicate_sample_indices"] == 1
    assert result["nonincreasing_intervals"] == 1
    assert result["windows"] == 2


def test_lfs_pointer_is_flagged(tmp_path):
    path = tmp_path / "recording.csv"
    path.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:test\nsize 123\n", encoding="utf-8")
    assert inspect_file(path)["kind"] == "git_lfs_pointer"


def test_numpy_inventory_reads_shapes_without_loading_objects(tmp_path):
    path = tmp_path / "signals.npz"
    np.savez(path, windows=np.zeros((2, 500, 3), dtype=np.float32), metadata=np.array([{}], dtype=object))
    result = inspect_file(path)
    assert result["arrays"]["windows.npy"]["shape"] == [2, 500, 3]
    assert result["arrays"]["metadata.npy"]["contains_objects"]

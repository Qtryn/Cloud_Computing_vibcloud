import pytest

from scripts.analyze_benchmark import summarize


def test_measurement_integrates_only_observed_lag_intervals():
    rows = [dict(epoch_s=str(time), ready_processors=str(ready), consumer_lag=lag)
            for time, ready, lag in [(1, 1, "10"), (4, 2, "30"), (6, 3, ""), (10, 2, "0"), (11, 1, "0")]]
    report = summarize(rows)
    assert report["lag_area_message_seconds"] == 60
    assert report["lag_observed_seconds"] == 4
    assert report["estimated_ready_processor_seconds"] == 21
    assert report["missing_lag_samples"] == 1


def test_measurement_rejects_out_of_order_timestamps():
    rows = [dict(epoch_s=str(time), ready_processors="1", consumer_lag="") for time in (10, 9)]
    with pytest.raises(ValueError, match="increase strictly"):
        summarize(rows)

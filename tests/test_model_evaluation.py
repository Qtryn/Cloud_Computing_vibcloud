import numpy as np

from ml.evaluate import score_report


def test_episode_detection_resets_at_session_boundaries():
    result = score_report([2, 2, 2, 2, 2, 0, 2, 2, 2], 1,
                          np.array([1, 1, 1, 1, 1, 1, 0, 0, 0]),
                          np.array(["a", "a", "b", "b", "b", "b", "c", "c", "c"]))
    assert result["positive_episodes"] == 2
    assert result["detected_episodes"] == 1
    assert result["nominal_detection_latency_seconds"] == [3.0]
    assert result["false_alarm_episode_starts"] == 1
    assert result["fn"] == 1

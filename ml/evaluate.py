"""Evaluate calibrated VibCloud baselines and optional Lite models on final holdout."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from ml.train import metrics, predict
from vibcloud.core import Baseline, Detector, FEATURE_VERSION, FS, N, features


def score_report(scores, threshold, labels, sessions):
    scores = np.asarray(scores)
    if scores.shape != labels.shape or not np.isfinite(scores).all() or not np.isfinite(threshold):
        raise ValueError("one finite score per holdout window and a finite threshold are required")
    predictions = scores > threshold
    detector = Detector(threshold)
    previous = None
    active = False
    first_positive = None
    detections = []
    episodes = false_alarms = 0
    detected_episode = False
    for index, (score, label, session) in enumerate(zip(scores, labels, sessions)):
        if session != previous:
            detector = Detector(threshold)
            active = False
            first_positive = None
            previous = session
        alarm = detector.update(score)
        if label == 1 and first_positive is None:
            episodes += 1
            first_positive = index
            detected_episode = False
        if label == 1 and alarm and not detected_episode:
            detections.append((index - first_positive + 1) * N / FS)
            detected_episode = True
        if label == 0:
            first_positive = None
            false_alarms += int(alarm and not active)
        active = alarm
    result = metrics(labels, predictions)
    normal_seconds = int(np.count_nonzero(labels == 0)) * N / FS
    result.update(accuracy=float(np.mean(labels == predictions)), threshold=float(threshold),
                  positive_episodes=episodes, detected_episodes=len(detections),
                  nominal_detection_latency_seconds=detections, false_alarm_episode_starts=false_alarms,
                  false_alarm_starts_per_nominal_normal_hour=false_alarms * 3600 / normal_seconds if normal_seconds else None)
    return result


def evaluate(data_path, candidate=None):
    with np.load(data_path, allow_pickle=False) as data:
        train, calibration, holdout = (np.stack([features(window) for window in data[key]]) for key in (
            "train_normal", "calibration_normal", "holdout"
        ))
        labels = data["holdout_labels"]
        sessions = data["holdout_sessions"]
        kind = data["dataset_kind"].item()
        qualification_hash = hashlib.sha256(data["qualification"].tobytes() +
                                            data["qualification_labels"].tobytes()).hexdigest()
    if labels.shape != (len(holdout),) or sessions.shape != labels.shape or not np.isin(labels, [0, 1]).all():
        raise ValueError("invalid holdout labels or recording sessions")
    if len(set(sessions)) != 1 + np.count_nonzero(sessions[1:] != sessions[:-1]):
        raise ValueError("holdout windows for each session must be contiguous")
    pca = Baseline.fit(train, calibration)
    rms_calibration = calibration[:, [0, 11, 22]].max(axis=1)
    rms_scores = holdout[:, [0, 11, 22]].max(axis=1)
    result = {
        "dataset_kind": kind, "split": "holdout", "windows": len(labels),
        "sessions": len(set(sessions)), "nominal_window_seconds": N / FS,
        "models": {
            "rms": score_report(rms_scores, np.quantile(rms_calibration, .99), labels, sessions),
            "pca": score_report(pca.score(holdout), pca.threshold, labels, sessions),
        },
    }
    if candidate is not None:
        import tensorflow as tf

        manifest = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))
        if (manifest["feature_version"] != FEATURE_VERSION or manifest["dataset_kind"] != kind or
                manifest["dataset_sha256"] != qualification_hash):
            raise ValueError("model manifest differs from dataset provenance, qualification or feature schema")
        normalized = ((holdout - np.asarray(manifest["mean"])) / np.asarray(manifest["std"])).astype(np.float32)
        decisions = []
        for model, filename, threshold, integer in (
            ("autoencoder_float32", "model-float32.tflite", manifest["float32"]["threshold"], False),
            ("autoencoder_int8", "model.tflite", manifest["threshold"], True),
        ):
            blob = (candidate / filename).read_bytes()
            if integer and hashlib.sha256(blob).hexdigest() != manifest["sha256"]:
                raise ValueError("INT8 model hash differs from manifest")
            interpreter = tf.lite.Interpreter(model_content=blob)
            interpreter.allocate_tensors()
            scores, _, _ = predict(interpreter, normalized, integer=integer)
            result["models"][model] = score_report(scores, threshold, labels, sessions)
            result["models"][model]["size_bytes"] = len(blob)
            decisions.append(scores > threshold)
        result["float32_int8_prediction_agreement"] = float(np.mean(decisions[0] == decisions[1]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--output", type=Path, help="write the report to a new JSON file")
    args = parser.parse_args()
    report = json.dumps(evaluate(args.data, args.candidate), indent=2, allow_nan=False)
    if args.output is not None:
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()

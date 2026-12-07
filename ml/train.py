"""Train a normal-only dense autoencoder and export float32 and INT8 Lite models."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from vibcloud.core import FEATURE_VERSION, features


def quantization(tensor):
    scale, zero_point = tensor["quantization"]
    if tensor["dtype"] != np.int8 or tuple(tensor["shape"]) != (1, 33) or scale <= 0:
        raise ValueError("INT8 tensor must have shape [1, 33] and a positive scale")
    return dict(shape=[1, 33], dtype="int8", scale=scale, zero_point=zero_point)


def predict(interpreter, data, *, integer):
    tensor_in = interpreter.get_input_details()[0]
    tensor_out = interpreter.get_output_details()[0]
    if integer:
        a = quantization(tensor_in)
        b = quantization(tensor_out)
        inputs = np.clip(np.rint(data / a["scale"] + a["zero_point"]), -128, 127).astype(np.int8)
    else:
        inputs = data
    rows = []
    for row in inputs:
        interpreter.set_tensor(tensor_in["index"], row[None, :])
        interpreter.invoke()
        rows.append(interpreter.get_tensor(tensor_out["index"])[0])
    outputs = np.asarray(rows)
    reconstructed = (outputs.astype(np.float32) - b["zero_point"]) * b["scale"] if integer else outputs
    return np.mean((data - reconstructed) ** 2, axis=1), inputs, outputs


def metrics(labels, predictions):
    tp = int(np.sum((labels == 1) & predictions))
    tn = int(np.sum((labels == 0) & ~predictions))
    fp = int(np.sum((labels == 0) & predictions))
    fn = int(np.sum((labels == 1) & ~predictions))
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    return dict(precision=precision, recall=recall, f1=2 * precision * recall / max(precision + recall, 1e-12),
                tp=tp, tn=tn, fp=fp, fn=fn)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--epochs", type=int, default=50)
    args = parser.parse_args()
    if args.epochs <= 0:
        parser.error("--epochs must be positive")

    with np.load(args.data, allow_pickle=False) as data:
        train, calibration, qualification = (
            np.stack([features(x) for x in data[key]])
            for key in ("train_normal", "calibration_normal", "qualification")
        )
        labels = data["qualification_labels"]
        if labels.shape != (len(qualification),) or set(np.unique(labels)) != {0, 1}:
            raise ValueError("qualification needs one binary label per window and both classes")
        dataset_sha256 = hashlib.sha256(data["qualification"].tobytes() + labels.tobytes()).hexdigest()
        dataset_kind = data["dataset_kind"].item() if "dataset_kind" in data else "unverified"
    mean = train.mean(axis=0)
    std = np.maximum(train.std(axis=0), 1e-6)
    train, calibration, qualification = (
        ((values - mean) / std).astype(np.float32) for values in (train, calibration, qualification)
    )

    import tensorflow as tf

    tf.keras.utils.set_random_seed(42)
    model = tf.keras.Sequential([
        tf.keras.Input((33,)), tf.keras.layers.Dense(16, activation="relu"),
        tf.keras.layers.Dense(8, activation="relu"), tf.keras.layers.Dense(16, activation="relu"),
        tf.keras.layers.Dense(33),
    ])
    model.compile(optimizer="adam", loss="mse")
    model.fit(train, train, epochs=args.epochs, batch_size=32, verbose=2)

    with tempfile.TemporaryDirectory(prefix="vibcloud-saved-model-") as saved:
        model.export(saved, input_signature=[tf.TensorSpec([1, 33], tf.float32, name="features")], verbose=False)
        float_blob = tf.lite.TFLiteConverter.from_saved_model(saved).convert()
        converter = tf.lite.TFLiteConverter.from_saved_model(saved)
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        converter.representative_dataset = lambda: ([row[None, :]] for row in train[:500])
        converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        converter.inference_input_type = tf.int8
        converter.inference_output_type = tf.int8
        blob = converter.convert()

    float_model = tf.lite.Interpreter(model_content=float_blob)
    int8_model = tf.lite.Interpreter(model_content=blob)
    for interpreter in (float_model, int8_model):
        interpreter.allocate_tensors()
    float_threshold = float(np.quantile(predict(float_model, calibration, integer=False)[0], .99))
    threshold = float(np.quantile(predict(int8_model, calibration, integer=True)[0], .99))
    float_scores, _, _ = predict(float_model, qualification, integer=False)
    int8_scores, input_vectors, output_vectors = predict(int8_model, qualification, integer=True)
    float_predictions = float_scores > float_threshold
    int8_predictions = int8_scores > threshold
    golden = []
    for label in (0, 1):
        index = int(np.flatnonzero(labels == label)[0])
        golden.append(dict(label=label, normalized_features=qualification[index].tolist(),
                           input_int8=input_vectors[index].tolist(), output_int8=output_vectors[index].tolist(),
                           score=float(int8_scores[index])))
    manifest = dict(
        version=args.version, feature_version=FEATURE_VERSION, threshold=threshold, mean=mean.tolist(), std=std.tolist(),
        sha256=hashlib.sha256(blob).hexdigest(), size_bytes=len(blob), dataset_kind=dataset_kind,
        dataset_sha256=dataset_sha256, qualification_window_metrics=metrics(labels, int8_predictions),
        input_tensor=quantization(int8_model.get_input_details()[0]),
        output_tensor=quantization(int8_model.get_output_details()[0]),
        float32=dict(threshold=float_threshold, size_bytes=len(float_blob),
                     qualification_window_metrics=metrics(labels, float_predictions)),
        qualification_prediction_agreement=float(np.mean(float_predictions == int8_predictions)),
    )
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "model.tflite").write_bytes(blob)
    (args.out / "model-float32.tflite").write_bytes(float_blob)
    (args.out / "golden.json").write_text(json.dumps(golden, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    report = json.dumps(manifest, indent=2, allow_nan=False)
    (args.out / "manifest.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()

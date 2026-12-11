"""Replay reviewed VibCloud capture windows with a deterministic event ledger."""

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import random
from threading import Event
import time
import uuid

from ml.prepare import load_session
from vibcloud.contracts import ID, decode, encode, validate
from vibcloud.core import Detector, FEATURE_VERSION, FS, N, features
from vibcloud.simulator import reference_model


def messages(windows, *, session, source, experiment, mode, devices, start_ms, seed, event_keep):
    model = reference_model() if mode == "event" else None
    detector = Detector(model.threshold) if model else None
    rng = random.Random(seed)
    for sequence, window in enumerate(windows):
        offset = sequence * N * 1000 // FS
        vector = features(window).tolist() if model else [0.0] * 33
        score = float(model.score(vector)) if model else 0.0
        kinds = []
        if mode == "raw":
            kinds.append("raw")
        else:
            if detector.update(score) and rng.random() < event_keep:
                kinds.append("event")
            if sequence % 30 == 0:
                kinds.append("heartbeat")
        for device in range(devices):
            device_id = f"{experiment}-{device + 1}"
            for kind in kinds:
                identity = json.dumps([experiment, session, device_id, sequence, kind])
                message = dict(schema_version=1, feature_version=FEATURE_VERSION, kind=kind,
                               event_id=uuid.uuid5(uuid.NAMESPACE_URL, identity).hex, device_id=device_id,
                               timestamp_ms=start_ms + offset, model_version="pca-sim-v1",
                               features=vector, anomaly_score=score, source=f"replay-{source}",
                               dataset_source=source, recording_session=session,
                               nominal_recording_timestamp_ms=start_ms + offset, window_seq=sequence)
                if model:
                    message["threshold"] = model.threshold
                if kind in ("raw", "event"):
                    message["raw"] = window.tolist()
                yield offset, validate(message)


def read_trace(path):
    trace = []
    previous = -1
    seen = set()
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            try:
                row = json.loads(line)
                offset = row["offset_ms"]
                if type(offset) is not int or offset < 0 or offset < previous:
                    raise ValueError("offsets must be nonnegative and nondecreasing")
                message = decode(encode(row["message"]))
                event_id = message["event_id"]
                if event_id in seen:
                    raise ValueError("duplicate event ID in trace")
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"trace row {number}: {error}") from error
            seen.add(event_id)
            trace.append((offset, message))
            previous = offset
    if not trace:
        raise ValueError("trace is empty")
    return trace


def publish(trace, broker, port, speed, experiment):
    import paho.mqtt.client as mqtt

    ready = Event()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"replay-{experiment}")
    client.reconnect_delay_set(min_delay=1, max_delay=10)

    def on_connect(client, userdata, flags, reason_code, properties):
        if not reason_code.is_failure:
            ready.set()

    def on_disconnect(client, userdata, flags, reason_code, properties):
        ready.clear()

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.connect_async(broker, port, keepalive=30)
    client.loop_start()
    try:
        if not ready.wait(10):
            raise RuntimeError("MQTT broker connection timed out")
        beginning = time.monotonic()
        for offset, message in trace:
            time.sleep(max(0, beginning + offset / (1000 * speed) - time.monotonic()))
            if not ready.wait(10):
                raise RuntimeError("MQTT reconnect timed out")
            topic = f"vibration/{message['device_id']}/{message['kind']}"
            live_message = {**message, "timestamp_ms": time.time_ns() // 1_000_000}
            delivery = client.publish(topic, encode(live_message), qos=1)
            delivery.wait_for_publish(10)
            if not delivery.is_published():
                raise RuntimeError(f"MQTT acknowledgement missing for {message['event_id']}")
    finally:
        client.disconnect()
        client.loop_stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, nargs="?", help="approved VibCloud capture CSV")
    parser.add_argument("--from-trace", type=Path, help="load a saved NDJSON event ledger without recalculating decisions")
    parser.add_argument("--experiment", required=True, help="stable identifier for a single recording/run")
    parser.add_argument("--mode", choices=("raw", "event"), default="raw")
    parser.add_argument("--devices", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--event-keep", type=float, default=1.0, help="deterministically retain this fraction of detected events")
    parser.add_argument("--allow-synthetic", action="store_true")
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--output", type=Path, help="write a new NDJSON trace instead of publishing")
    output.add_argument("--publish", action="store_true", help="publish QoS1 to the specified broker")
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args()
    if (not ID.fullmatch(args.experiment) or len(args.experiment) > 80 or not 1 <= args.devices <= 100 or
            not 0 <= args.event_keep <= 1 or not math.isfinite(args.speed) or args.speed <= 0):
        parser.error("invalid experiment, device count, event fraction or speed")
    if args.mode == "raw" and args.event_keep != 1:
        parser.error("event thinning requires event mode")
    if bool(args.recording) == bool(args.from_trace) or (args.from_trace and not args.publish):
        parser.error("provide a recording or use --from-trace with --publish")

    try:
        if args.from_trace:
            publish(read_trace(args.from_trace), args.broker, args.port, args.speed, args.experiment)
            return
        session, source, _, windows = load_session(args.recording, args.allow_synthetic)
        metadata = json.loads(args.recording.with_suffix(args.recording.suffix + ".json").read_text(encoding="utf-8"))
        start = datetime.fromisoformat(metadata["started_at_utc"].replace("Z", "+00:00"))
        start_ms = round(start.timestamp() * 1000)
        trace = messages(windows, session=session, source=source, experiment=args.experiment, mode=args.mode,
                         devices=args.devices, start_ms=start_ms, seed=args.seed, event_keep=args.event_keep)
        if args.publish:
            publish(trace, args.broker, args.port, args.speed, args.experiment)
        else:
            with args.output.open("x", encoding="utf-8", newline="\n") as handle:
                for offset, message in trace:
                    row = dict(offset_ms=offset, pacing="nominal_window_duration", message=message)
                    handle.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
    except (OSError, ImportError, KeyError, TypeError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Replay failed: {error}\n")


if __name__ == "__main__":
    main()

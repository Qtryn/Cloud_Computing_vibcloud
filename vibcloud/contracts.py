"""Version 1 MQTT/Kafka message contract for axis33-v1."""

import json
import math
import re
import time
import uuid

from .core import FEATURE_VERSION, N


ID = re.compile(r"^[a-zA-Z0-9_-]{1,100}$")
TOPICS = {"event": "vibration-events", "heartbeat": "vibration-heartbeat", "raw": "vibration-raw"}
MAX_PAYLOAD_BYTES = 200_000
MAX_TIMESTAMP_MS = 9_223_372_036_854  # Influx timestamps are stored as signed nanoseconds.


def make(device, kind, features, score, version, raw=None, **extra):
    message = dict(schema_version=1, feature_version=FEATURE_VERSION, event_id=uuid.uuid4().hex,
                   device_id=device, kind=kind, timestamp_ms=time.time_ns() // 1_000_000,
                   model_version=version, features=[float(x) for x in features], anomaly_score=float(score),
                   **extra)
    if raw is not None:
        message["raw"] = raw.tolist() if hasattr(raw, "tolist") else raw
    return validate(message)


def finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate(message):
    if (not isinstance(message, dict) or type(message.get("schema_version")) is not int or
            message["schema_version"] != 1 or message.get("feature_version") != FEATURE_VERSION):
        raise ValueError("unsupported schema or feature version")
    for key in ("device_id", "event_id", "model_version"):
        if not isinstance(message.get(key), str) or not ID.fullmatch(message[key]):
            raise ValueError(f"invalid {key}")
    kind = message.get("kind")
    timestamp = message.get("timestamp_ms")
    if not isinstance(kind, str) or kind not in TOPICS:
        raise ValueError("unsupported message kind")
    if type(timestamp) is not int or not 0 < timestamp <= MAX_TIMESTAMP_MS:
        raise ValueError("timestamp_ms is outside the supported UTC range")

    features = message.get("features")
    if not isinstance(features, list) or len(features) != 33 or not all(map(finite_number, features)):
        raise ValueError("features must contain 33 finite numbers")
    for key in ("anomaly_score", "threshold") if "threshold" in message else ("anomaly_score",):
        value = message.get(key)
        if not finite_number(value) or value < 0:
            raise ValueError(f"invalid {key}")
    if "source" in message and (not isinstance(message["source"], str) or not ID.fullmatch(message["source"])):
        raise ValueError("invalid source")

    if kind in ("event", "raw"):
        raw = message.get("raw")
        if not isinstance(raw, list) or len(raw) != N or any(
            not isinstance(row, list) or len(row) != 3 or not all(map(finite_number, row)) for row in raw
        ):
            raise ValueError("raw must contain 500 rows of three finite numbers")
    elif "raw" in message:
        raise ValueError("heartbeat must not contain raw")
    return message


def encode(message):
    payload = json.dumps(message, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError("payload too large")
    return payload


def decode(payload):
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError("payload too large")

    def reject_constant(token):
        raise ValueError(f"non-finite JSON constant {token}")

    try:
        message = json.loads(payload.decode("utf-8"), parse_constant=reject_constant)
    except (UnicodeError, RecursionError) as error:
        raise ValueError("invalid UTF-8 JSON payload") from error
    return validate(message)

from pathlib import Path

import pytest

from vibcloud.contracts import MAX_PAYLOAD_BYTES, decode, encode, make, validate


def test_heartbeat_json_round_trip():
    fixture = Path(__file__).with_name("fixtures") / "heartbeat-v1.json"
    message = decode(fixture.read_bytes())
    assert decode(encode(message)) == message


@pytest.mark.parametrize("field,value", [
    ("schema_version", True), ("kind", []), ("threshold", "0.8"),
    ("anomaly_score", 10 ** 400), ("timestamp_ms", 10 ** 15), ("source", {}),
])
def test_message_validation_rejects_invalid_fields(field, value):
    message = make("yolo-01", "heartbeat", [0] * 33, 0, "model-1")
    message[field] = value
    with pytest.raises(ValueError):
        validate(message)


def test_message_limit_and_json_constants():
    with pytest.raises(ValueError, match="too large"):
        decode(b" " * (MAX_PAYLOAD_BYTES + 1))
    with pytest.raises(ValueError, match="non-finite"):
        decode(b'{"anomaly_score": NaN}')

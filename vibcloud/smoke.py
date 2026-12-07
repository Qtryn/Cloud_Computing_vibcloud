"""Probe the complete local MQTT pipeline from the Compose network."""

import argparse
import json
import os
from threading import Event
import time

from .contracts import encode
from .simulator import window_messages


def publish(messages, device):
    import paho.mqtt.client as mqtt

    connected = Event()
    accepted = []
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=device)

    def on_connect(client, userdata, flags, reason, properties):
        accepted.append(not reason.is_failure)
        connected.set()

    client.on_connect = on_connect
    client.connect(os.getenv("MQTT_HOST", "mosquitto"), 1883, keepalive=20)
    client.loop_start()
    try:
        if not connected.wait(10) or not accepted[-1]:
            raise RuntimeError("broker did not accept the smoke MQTT session")
        for message in messages:
            info = client.publish(f"vibration/{device}/{message['kind']}", encode(message), qos=1)
            info.wait_for_publish(10)
            if not info.is_published():
                raise RuntimeError(f"MQTT publish was not acknowledged for {message['kind']}")
    finally:
        client.disconnect()
        client.loop_stop()


def verify(device, required, event, timeout):
    from influxdb_client import InfluxDBClient
    from minio import Minio
    from minio.error import S3Error
    import urllib3

    query = (
        'from(bucket: "vibration") |> range(start: -15m) '
        f'|> filter(fn: (r) => r._measurement == "vibration" and r._field == "event_id" and r.device_id == {json.dumps(device)})'
    )
    storage = Minio(os.getenv("MINIO_ENDPOINT", "minio:9000"), access_key=os.environ["MINIO_USER"],
                    secret_key=os.environ["MINIO_PASSWORD"], secure=False,
                    http_client=urllib3.PoolManager(timeout=5, retries=False))
    key = f"{device}/{event['event_id']}.json"
    stored = False
    observed = set()
    deadline = time.monotonic() + timeout
    with InfluxDBClient(url=os.getenv("INFLUX_URL", "http://influxdb:8086"),
                        token=os.environ["INFLUX_TOKEN"], org="vibration", timeout=5000) as db:
        while time.monotonic() < deadline:
            observed = {record.get_value() for table in db.query_api().query(query) for record in table.records}
            if not stored:
                try:
                    response = storage.get_object("samples", key)
                except S3Error as error:
                    if error.code != "NoSuchKey":
                        raise
                else:
                    try:
                        stored = response.read() == encode(event)
                    finally:
                        response.close()
                        response.release_conn()
                    if not stored:
                        raise RuntimeError(f"the MinIO smoke object samples/{key} differed from the published event")
            if stored and required <= observed:
                print(f"InfluxDB persisted event and heartbeat; MinIO persisted samples/{key}")
                return
            time.sleep(1)
    raise RuntimeError(f"pipeline evidence timed out (missing Influx IDs {required - observed}, MinIO stored={stored})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", required=True)
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    windows = window_messages(args.device, seed=42, prob=0, forced="imbalance")
    messages = [message for _ in range(3) for message in next(windows)]
    event = next(message for message in messages if message["kind"] == "event")
    publish(messages, args.device)
    verify(args.device, {message["event_id"] for message in messages}, event, args.timeout)


if __name__ == "__main__":
    main()

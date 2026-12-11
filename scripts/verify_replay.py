"""Compare a saved replay ledger with event IDs in both Compose storage sinks."""

import argparse
import json
import os
from pathlib import Path
import re
import time

from influxdb_client import InfluxDBClient
from minio import Minio


def verify(ledger, run, timeout):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run):
        raise ValueError("invalid replay run name")
    expected = set()
    with ledger.open(encoding="utf-8") as source:
        for line in source:
            message = json.loads(line)["message"]
            if not re.fullmatch(rf"{run}-[0-9]+", message["device_id"]):
                raise ValueError("ledger device IDs do not match the replay run")
            if message["kind"] == "event":
                expected.add(message["event_id"])
    if not expected:
        raise ValueError("ledger has no events")
    storage = Minio(os.environ["MINIO_ENDPOINT"], access_key=os.environ["MINIO_USER"],
                    secret_key=os.environ["MINIO_PASSWORD"], secure=False)
    query = ('from(bucket:"vibration") |> range(start:-7d) '
             '|> filter(fn:(r)=>r._measurement=="vibration" and r._field=="event_id" and r.kind=="event" '
             f'and r.device_id =~ /^{run}-[0-9]+$/)')
    start = time.monotonic()
    with InfluxDBClient(url=os.environ["INFLUX_URL"], token=os.environ["INFLUX_TOKEN"], org="vibration") as db:
        while True:
            influx = {row.get_value() for table in db.query_api().query(query) for row in table.records}
            archived = {Path(item.object_name).stem
                        for item in storage.list_objects("samples", prefix=run + "-", recursive=True)
                        if re.fullmatch(rf"{run}-[0-9]+/[^/]+\.json", item.object_name)}
            elapsed = time.monotonic() - start
            if expected == influx == archived:
                return {"run": run, "expected": len(expected), "influx": len(influx), "minio": len(archived),
                        "observation_seconds": round(elapsed, 3)}
            if elapsed >= timeout:
                raise RuntimeError(
                    f"{run}: InfluxDB {len(expected - influx)} missing, {len(influx - expected)} unexpected. "
                    f"MinIO {len(expected - archived)} missing, {len(archived - expected)} unexpected."
                )
            time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("run")
    parser.add_argument("--timeout", default=120, type=float)
    args = parser.parse_args()
    print(json.dumps(verify(args.ledger, args.run, args.timeout)))


if __name__ == "__main__":
    main()

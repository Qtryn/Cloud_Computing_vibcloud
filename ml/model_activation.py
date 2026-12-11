"""Host rehearsal of local model slots using a transactional model store."""

import hashlib
import json
from pathlib import Path
import sqlite3

from vibcloud.core import FEATURE_VERSION


class ModelSlots:
    def __init__(self, database):
        self.database = database
        self.connection = None

    def __enter__(self):
        self.connection = sqlite3.connect(self.database)
        with self.connection:
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS models "
                "(version TEXT PRIMARY KEY, manifest TEXT NOT NULL, blob BLOB NOT NULL)"
            )
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS slots "
                "(id INTEGER PRIMARY KEY CHECK (id = 1), active TEXT, previous TEXT)"
            )
            self.connection.execute("INSERT OR IGNORE INTO slots (id) VALUES (1)")
        return self

    def __exit__(self, *_):
        self.connection.close()

    def stage_and_activate(self, bundle: Path, self_test):
        manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("model manifest must be an object")
        blob = (bundle / "model.tflite").read_bytes()
        version = manifest.get("version")
        if not isinstance(version, str) or not version.strip():
            raise ValueError("model version is required")
        if manifest.get("feature_version") != FEATURE_VERSION:
            raise ValueError("model feature version mismatch")
        if (len(blob) != manifest.get("size_bytes") or blob[4:8] != b"TFL3"
                or hashlib.sha256(blob).hexdigest() != manifest.get("sha256")):
            raise ValueError("model identity mismatch")
        serial = json.dumps(manifest, sort_keys=True, allow_nan=False)
        if not self_test(blob, manifest):
            raise ValueError("candidate model failed self-test")
        with self.connection:
            # Acquire the write lock before reading slot state.
            self.connection.execute("BEGIN IMMEDIATE")
            existing = self.connection.execute(
                "SELECT manifest, blob FROM models WHERE version = ?", (version,),
            ).fetchone()
            if existing is None:
                self.connection.execute("INSERT INTO models VALUES (?, ?, ?)", (version, serial, blob))
            elif existing != (serial, blob):
                raise ValueError("model version already exists with different content")
            self.connection.execute(
                "UPDATE slots SET previous = active, active = ? "
                "WHERE id = 1 AND (active IS NULL OR active <> ?)", (version, version),
            )
        return version

    def rollback(self):
        with self.connection:
            result = self.connection.execute(
                "UPDATE slots SET active = previous, previous = NULL WHERE id = 1 AND previous IS NOT NULL"
            )
            if result.rowcount != 1:
                raise ValueError("no previous model available")
            return self.active_version()

    def active_version(self):
        return self.connection.execute("SELECT active FROM slots WHERE id = 1").fetchone()[0]

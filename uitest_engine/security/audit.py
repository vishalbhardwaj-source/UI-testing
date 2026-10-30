"""Cryptographic audit logger and run integrity attestation."""

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Dict, Any, List


class AuditLogger:
    """Maintains an append-only JSONL log of test operations with SHA-256 integrity."""

    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(self, event_type: str, details: Dict[str, Any]) -> str:
        record = {
            "timestamp": time.time(),
            "iso_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "event_type": event_type,
            "details": details,
        }
        serialized = json.dumps(record, sort_keys=True)
        record_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        record["sha256"] = record_hash

        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        return record_hash

    @classmethod
    def compute_file_hash(cls, path: Path) -> str:
        if not path.exists():
            return ""
        hasher = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

"""Retention controls for local operational JSONL logs."""

import json
import os
import tempfile

from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock


RETENTION_DAYS = 7

_LOCK = RLock()


def prune_log(path, *, now=None):
    """Remove expired or invalid records from one operational log."""

    path = Path(path)
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=RETENTION_DAYS)

    with _LOCK:
        try:
            lines = path.read_text(
                encoding="utf-8"
            ).splitlines()
        except FileNotFoundError:
            return 0

        kept = []

        for line in lines:
            try:
                record = json.loads(line)
                timestamp = datetime.fromisoformat(record["ts"])

                if timestamp.tzinfo is None:
                    continue

                if timestamp >= cutoff:
                    kept.append(line)

            except (ValueError, KeyError, TypeError):
                continue

        removed = len(lines) - len(kept)

        if not removed:
            return 0

        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                delete=False,
            ) as file:
                temporary = Path(file.name)

                for line in kept:
                    file.write(line + "\n")

            os.replace(temporary, path)

        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

        return removed


def append_log(path, record):
    """Apply retention before appending a new operational record."""

    path = Path(path)

    with _LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)

        prune_log(path)

        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record) + "\n")

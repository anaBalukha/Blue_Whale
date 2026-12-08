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


LOG_LOCATIONS = {
    "usage": ("BLUE_WHALE_USAGE_LOG", "logs/usage.jsonl"),
    "answers": ("BLUE_WHALE_ANSWER_LOG", "logs/answers.jsonl"),
    "tools": ("BLUE_WHALE_TOOL_LOG", "logs/tools.jsonl"),
    "drift": ("BLUE_WHALE_DRIFT_LOG", "logs/drift.jsonl"),
    "router": ("BLUE_WHALE_ROUTER_LOG", "logs/router.jsonl"),
}


def operational_logs():
    """Return the configured operational log locations."""
    return {
        name: Path(os.environ.get(variable, default))
        for name, (variable, default) in LOG_LOCATIONS.items()
    }


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(
        description="Manage Blue Whale operational logs."
    )

    parser.add_argument(
        "action",
        choices=["status", "prune", "delete"],
    )

    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Explicitly authorize deletion of operational logs.",
    )

    args = parser.parse_args(argv)

    if args.action == "delete" and not args.confirm:
        parser.error("Deletion requires --confirm.")

    for name, path in operational_logs().items():
        if args.action == "status":
            print(name, "exists" if path.is_file() else "absent")

        elif args.action == "prune":
            removed = prune_log(path)
            print(name, "expired records removed:", removed)

        elif args.action == "delete":
            with _LOCK:
                path.unlink(missing_ok=True)

            print(name, "deleted or already absent")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

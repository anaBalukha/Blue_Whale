"""Session-scoped, temporary trusted checkpoint storage.

Application-side component only. This module does not
authenticate callers or authorize model-generated writes.
"""

import hashlib
import math
import time
import secrets

from copy import deepcopy
from dataclasses import dataclass
from threading import RLock
from typing import Callable


SESSION_TTL_SECONDS = 3600


class StaleCheckpointError(ValueError):
    """The stored checkpoint changed after a preview."""


@dataclass(frozen=True)
class Checkpoint:
    version: int
    decisions: dict[str, str]
    generation: str


@dataclass
class _Entry:
    checkpoint: Checkpoint
    expires_at: float


class MemoryStore:
    """In-process storage isolated by conversation session."""

    def __init__(
        self,
        ttl_seconds: float = SESSION_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ):
        if not math.isfinite(ttl_seconds) or ttl_seconds <= 0:
            raise ValueError("TTL must be finite and positive.")

        self._ttl = ttl_seconds
        self._clock = clock
        self._entries: dict[str, _Entry] = {}
        self._lock = RLock()

    @staticmethod
    def _key(session: str) -> str:
        if not isinstance(session, str) or not session.strip():
            raise ValueError("A valid session is required.")

        return hashlib.sha256(
            session.encode("utf-8")
        ).hexdigest()

    def _expire_locked(self) -> int:
        now = self._clock()

        expired = [
            key
            for key, entry in self._entries.items()
            if entry.expires_at <= now
        ]

        for key in expired:
            del self._entries[key]

        return len(expired)

    def expire(self) -> int:
        with self._lock:
            return self._expire_locked()

    def recall(self, session: str) -> Checkpoint | None:
        key = self._key(session)

        with self._lock:
            self._expire_locked()

            entry = self._entries.get(key)

            if entry is None:
                return None

            return deepcopy(entry.checkpoint)

    def commit(
        self,
        session: str,
        decisions: dict[str, str],
        *,
        previous_version: int,
        previous_generation: str | None = None,
    ) -> Checkpoint:
        """Store an already-authorized checkpoint.

        Only a trusted application handler may call this.
        The caller must perform human authorization first.
        Version zero represents an empty session.
        """
        key = self._key(session)

        if type(previous_version) is not int or previous_version < 0:
            raise ValueError("Invalid checkpoint version.")

        if not isinstance(decisions, dict):
            raise ValueError("Decisions must be a dictionary.")

        if len(decisions) > 50:
            raise ValueError("Too many decisions.")

        for name, value in decisions.items():
            if (
                not isinstance(name, str)
                or not name.strip()
                or len(name) > 100
                or not isinstance(value, str)
                or not value.strip()
                or len(value) > 1000
            ):
                raise ValueError("Invalid checkpoint decision.")

        safe_decisions = deepcopy(decisions)

        with self._lock:
            self._expire_locked()

            existing = self._entries.get(key)

            current_version = (
                existing.checkpoint.version
                if existing else 0
            )

            if current_version != previous_version:
                raise StaleCheckpointError(
                    "Checkpoint version changed. "
                    "Create a new preview."
                )

            current_generation = (
                existing.checkpoint.generation
                if existing else None
            )

            if previous_generation != current_generation:
                raise StaleCheckpointError(
                    "Checkpoint generation changed. "
                    "Create a new preview."
                )

            checkpoint = Checkpoint(
                version=current_version + 1,
                decisions=safe_decisions,
                generation=(
                    current_generation
                    or secrets.token_hex(16)
                ),
            )

            self._entries[key] = _Entry(
                checkpoint=checkpoint,
                expires_at=self._clock() + self._ttl,
            )

            return deepcopy(checkpoint)

    def forget(self, session: str) -> int:
        key = self._key(session)

        with self._lock:
            self._expire_locked()

            return int(
                self._entries.pop(key, None) is not None
            )

    def count(self) -> int:
        with self._lock:
            self._expire_locked()
            return len(self._entries)

"""Application-side checkpoint proposal and confirmation.

No model may call confirm directly. The eventual application
handler must authenticate the session and obtain human approval.
"""

import hashlib
import math
import secrets
import time

from copy import deepcopy
from dataclasses import dataclass
from threading import RLock
from typing import Callable

from .memory import (
    Checkpoint,
    MemoryStore,
    StaleCheckpointError,
)


PROPOSAL_TTL_SECONDS = 300


class ProposalError(ValueError):
    """Invalid, expired or inaccessible proposal."""


@dataclass(frozen=True)
class Proposal:
    action_id: str
    previous_version: int
    previous_generation: str | None
    decisions: dict[str, str]


@dataclass
class _Pending:
    session_key: str
    proposal: Proposal
    expires_at: float


class ConfirmationGate:

    def __init__(
        self,
        memory: MemoryStore,
        ttl_seconds: float = PROPOSAL_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ):
        if not math.isfinite(ttl_seconds) or ttl_seconds <= 0:
            raise ValueError("TTL must be finite and positive.")

        self._memory = memory
        self._ttl = ttl_seconds
        self._clock = clock
        self._pending: dict[str, _Pending] = {}
        self._lock = RLock()

    @staticmethod
    def _session_key(session: str) -> str:
        if not isinstance(session, str) or not session.strip():
            raise ValueError("A valid session is required.")

        return hashlib.sha256(
            session.encode("utf-8")
        ).hexdigest()

    def expire(self) -> int:
        with self._lock:
            now = self._clock()

            expired = [
                key
                for key, entry in self._pending.items()
                if entry.expires_at <= now
            ]

            for key in expired:
                del self._pending[key]

            return len(expired)

    def propose(
        self,
        session: str,
        decisions: dict[str, str],
    ) -> Proposal:
        key = self._session_key(session)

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

        with self._lock:
            self.expire()

            current = self._memory.recall(session)

            proposal = Proposal(
                action_id=secrets.token_urlsafe(24),
                previous_version=(
                    current.version if current else 0
                ),
                previous_generation=(
                    current.generation if current else None
                ),
                decisions=deepcopy(decisions),
            )

            # Only one outstanding proposal per session.
            old = [
                action_id
                for action_id, entry in self._pending.items()
                if entry.session_key == key
            ]

            for action_id in old:
                del self._pending[action_id]

            self._pending[proposal.action_id] = _Pending(
                session_key=key,
                proposal=proposal,
                expires_at=self._clock() + self._ttl,
            )

            return deepcopy(proposal)

    def confirm(
        self,
        session: str,
        action_id: str,
    ) -> Checkpoint | None:
        """Called exclusively by a trusted human-approval handler."""
        key = self._session_key(session)

        with self._lock:
            self.expire()

            pending = self._pending.get(action_id)

            if pending is None:
                return None

            if pending.session_key != key:
                raise ProposalError(
                    "Proposal unavailable for this session."
                )

            # Consume before execution to prevent replay.
            del self._pending[action_id]

            proposal = pending.proposal

            try:
                return self._memory.commit(
                    session,
                    proposal.decisions,
                    previous_version=proposal.previous_version,
                    previous_generation=proposal.previous_generation,
                )
            except StaleCheckpointError as exc:
                raise ProposalError(
                    "Checkpoint changed. Request a new proposal."
                ) from exc

    def reject(
        self,
        session: str,
        action_id: str,
    ) -> bool:
        key = self._session_key(session)

        with self._lock:
            self.expire()

            entry = self._pending.get(action_id)

            if entry is None or entry.session_key != key:
                return False

            del self._pending[action_id]

            return True

    def forget(self, session: str) -> dict:
        """Remove session checkpoint and outstanding proposals."""
        key = self._session_key(session)

        with self._lock:
            self.expire()

            pending_ids = [
                action_id
                for action_id, entry in self._pending.items()
                if entry.session_key == key
            ]

            for action_id in pending_ids:
                del self._pending[action_id]

            return {
                "checkpoints_deleted": self._memory.forget(session),
                "proposals_deleted": len(pending_ids),
            }

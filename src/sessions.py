"""Temporary application-owned conversation sessions."""

import hashlib
import re
import secrets
import time

from copy import deepcopy
from dataclasses import dataclass, field
from threading import RLock

from .memory import Checkpoint, MemoryStore
from .agent import ConfirmationGate, ProposalError
from .contracts import DecisionMap
from .lexo_checkpoint_tool import MAX_VERSION
from pydantic import TypeAdapter


SESSION_TTL_SECONDS = 3600
MAX_SESSIONS = 128
MAX_EXCHANGES = 2
MAX_QUESTION_LENGTH = 500
MAX_ANSWER_LENGTH = 2000


class SessionError(ValueError):
    """Unknown, expired or unavailable session."""


# Conservative filter for obvious sensitive material.
# This is not a general secret-detection guarantee.
SENSITIVE = re.compile(
    r"(?i)\b(?:password|credentials?|"
    r"api[\s_-]*key|authorization|"
    r"private[\s_-]*key|access[\s_-]*token)\b"
    r"|sk-or-v1-|github_pat_|-----BEGIN"
)


@dataclass(frozen=True)
class SessionSnapshot:
    key: str
    revision: int
    turns: tuple[tuple[str, str], ...]
    checkpoint: Checkpoint | None


@dataclass
class _Session:
    expires_at: float
    revision: int = 0
    turns: list[tuple[str, str]] = field(
        default_factory=list
    )


class SessionStore:
    """Own session identity and temporary conversation context."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = RLock()
        self._sessions: dict[str, _Session] = {}

        self.memory = MemoryStore(clock=clock)
        self.gate = ConfirmationGate(
            self.memory,
            clock=clock,
        )

    @staticmethod
    def _key(token):
        if (
            not isinstance(token, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token)
        ):
            raise SessionError("Session unavailable.")

        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    def _expire_locked(self):
        now = self._clock()

        expired = [
            key
            for key, session in self._sessions.items()
            if session.expires_at <= now
        ]

        for key in expired:
            self.gate.forget(key)
            del self._sessions[key]

        self.memory.expire()
        self.gate.expire()

        return len(expired)

    def expire(self):
        with self._lock:
            return self._expire_locked()

    def create(self):
        with self._lock:
            self._expire_locked()

            if len(self._sessions) >= MAX_SESSIONS:
                raise SessionError(
                    "Session capacity reached."
                )

            while True:
                token = secrets.token_urlsafe(32)
                key = self._key(token)

                if key not in self._sessions:
                    break

            self._sessions[key] = _Session(
                expires_at=(
                    self._clock()
                    + SESSION_TTL_SECONDS
                ),
            )

            return token

    def snapshot(self, token):
        key = self._key(token)

        with self._lock:
            self._expire_locked()

            session = self._sessions.get(key)

            if session is None:
                raise SessionError("Session unavailable.")

            return SessionSnapshot(
                key=key,
                revision=session.revision,
                turns=tuple(session.turns),
                checkpoint=self.memory.recall(key),
            )

    def append_turn(self, snapshot, question, answer):
        """Retain only bounded completed exchanges."""

        if not isinstance(question, str):
            return False

        if not isinstance(answer, str):
            return False

        if (
            not question.strip()
            or not answer.strip()
            or len(question) > MAX_QUESTION_LENGTH
            or len(answer) > MAX_ANSWER_LENGTH
            or SENSITIVE.search(question)
            or SENSITIVE.search(answer)
        ):
            return False

        with self._lock:
            self._expire_locked()

            session = self._sessions.get(snapshot.key)

            if session is None:
                return False

            if session.revision != snapshot.revision:
                return False

            session.turns.append((question, answer))

            session.turns = session.turns[
                -MAX_EXCHANGES:
            ]

            session.revision += 1

            return True

    def inspect(self, token):
        snapshot = self.snapshot(token)

        checkpoint = snapshot.checkpoint

        return {
            "checkpoint": (
                {
                    "version": checkpoint.version,
                    "decisions": deepcopy(
                        checkpoint.decisions
                    ),
                }
                if checkpoint else None
            ),
            "turns": [
                {
                    "question": question,
                    "answer": answer,
                }
                for question, answer in snapshot.turns
            ],
            "delete_path": "/me/memory",
        }

    def forget(self, token):
        key = self._key(token)

        with self._lock:
            self._expire_locked()

            session = self._sessions.get(key)

            if session is None:
                raise SessionError("Session unavailable.")

            count = len(session.turns)

            session.turns.clear()

            # Invalidates turns that began before deletion.
            session.revision += 1

            result = self.gate.forget(key)

            result["exchanges_deleted"] = count

            return result

    def park_checkpoint(self, snapshot, changes):
        """Park a validated update without changing trusted memory."""

        changes = TypeAdapter(DecisionMap).validate_python(
            changes
        )

        with self._lock:
            self._expire_locked()

            session = self._sessions.get(snapshot.key)

            if (
                session is None
                or session.revision != snapshot.revision
            ):
                raise SessionError(
                    "Session changed. Create a new plan."
                )

            current = self.memory.recall(snapshot.key)

            if current != snapshot.checkpoint:
                raise SessionError(
                    "Checkpoint changed. Create a new plan."
                )

            previous = (
                current.decisions if current else {}
            )

            merged = {**previous, **changes}

            merged = TypeAdapter(
                DecisionMap
            ).validate_python(merged)

            if any(
                SENSITIVE.search(name)
                or SENSITIVE.search(value)
                for name, value in merged.items()
            ):
                raise SessionError(
                    "Sensitive decisions cannot be stored."
                )

            if merged == previous:
                return None

            if current and current.version >= MAX_VERSION:
                raise SessionError(
                    "Checkpoint version limit reached."
                )

            proposal = self.gate.propose(
                snapshot.key,
                merged,
            )

            # Invalidate older concurrent planning snapshots.
            session.revision += 1

            return proposal

    def confirm_checkpoint(self, token, action_id):
        """Confirm only an existing proposal for this session."""

        key = self._key(token)

        with self._lock:
            self._expire_locked()

            session = self._sessions.get(key)

            if session is None:
                raise SessionError("Session unavailable.")

            try:
                checkpoint = self.gate.confirm(
                    key,
                    action_id,
                )
            except ProposalError:
                # Do not disclose another session's proposal.
                return None

            if checkpoint is not None:
                session.revision += 1

            return checkpoint

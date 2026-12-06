"""Persistent, scoped commitments for agents and their host applications."""

from __future__ import annotations

from dataclasses import dataclass
from os import PathLike, fspath
from uuid import uuid4

from ._policy import transition
from ._store import Store
from ._types import Change, Commitment, Explanation, UnknownCommitmentError


def _text(name: str, value: str, *, identifier: bool = False) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")
    if "\x00" in value:
        raise ValueError(f"{name} contains a null character")
    if identifier and (value != value.strip() or not value.isprintable()):
        raise ValueError(f"{name} must be printable without surrounding whitespace")
    return value


def _number(name: str, value: int, minimum: int, maximum: int = 2**63 - 1) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer between {minimum} and {maximum}")
    return value


@dataclass(frozen=True, slots=True)
class Snapshot:
    """An identity's commitments and the exact history cursor that includes them."""

    identity_id: str
    sequence: int
    commitments: tuple[Commitment, ...]

    def context(self) -> dict[str, str]:
        """Current active values for the host agent to consume."""
        return {item.key: item.value for item in self.commitments if item.status == "active"}


class Identity:
    """Store commitments for one agent identity in a local SQLite database.

    Open the same path and identity ID to resume. Supply stable event IDs
    when retrying deliveries. Use a context manager to close the connection.
    """

    def __init__(self, path: str | PathLike[str], identity_id: str):
        self._identity_id = _text("identity_id", identity_id, identifier=True)
        if not fspath(path):
            raise ValueError("path must identify a database file or :memory:")
        self._store = Store(path, self._identity_id)

    @property
    def identity_id(self) -> str:
        return self._identity_id

    def close(self) -> None:
        self._store.close()

    def __enter__(self) -> Identity:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def commit(
        self, key: str, value: str, *, source: str, reason: str, event_id: str | None = None
    ) -> Change:
        """Declare a new active commitment. Existing keys require an explicit revision."""
        return self._write("commit", key, source, reason, event_id, value=_text("value", value))

    def observe(
        self, key: str, signal: str, *, source: str, reason: str,
        event_id: str | None = None, expected_version: int | None = None,
    ) -> Change:
        """Record a source's current support or challenge for the commitment.

        Supply expected_version when the observation concerns a value read
        earlier. Without a version the observation applies to the current value.
        """
        if signal not in ("support", "challenge"):
            raise ValueError("signal must be 'support' or 'challenge'")
        if expected_version is not None:
            _number("expected_version", expected_version, 1)
        return self._write("observe", key, source, reason, event_id, signal=signal,
                           expected_version=expected_version)

    def revise(
        self, key: str, value: str, *, source: str, reason: str,
        expected_version: int, event_id: str | None = None,
    ) -> Change:
        """Replace or explicitly reaffirm a commitment and begin a new evidence record."""
        return self._write("revise", key, source, reason, event_id, value=_text("value", value),
                           expected_version=_number("expected_version", expected_version, 1))

    def retire(
        self, key: str, *, source: str, reason: str,
        expected_version: int, event_id: str | None = None,
    ) -> Change:
        """Withdraw a commitment until the host explicitly revises it."""
        return self._write("retire", key, source, reason, event_id,
                           expected_version=_number("expected_version", expected_version, 1))

    def _write(
        self, op: str, key: str, source: str, reason: str, event_id: str | None, *,
        value: str | None = None, signal: str | None = None, expected_version: int | None = None,
    ) -> Change:
        command = {
            "op": op, "key": _text("key", key, identifier=True), "value": value,
            "signal": signal, "source": _text("source", source, identifier=True),
            "reason": _text("reason", reason),
            "event_id": uuid4().hex if event_id is None else _text("event_id", event_id, identifier=True),
            "expected_version": expected_version,
        }
        return Change.from_result(self._store.append(command, transition))

    def get(self, key: str) -> Commitment | None:
        state = self._store.state(_text("key", key, identifier=True))
        return None if state is None else Commitment.from_state(state)

    def snapshot(self, *, at: int | None = None) -> Snapshot:
        """Read the current identity or reconstruct it at an earlier event sequence."""
        if at is not None:
            _number("at", at, 0)
        sequence, states = self._store.snapshot(at=at)
        return Snapshot(self.identity_id, sequence, tuple(Commitment.from_state(s) for s in states))

    def context(self, *, at: int | None = None) -> dict[str, str]:
        """Return the active values at a cursor, or the latest ones by default."""
        return self.snapshot(at=at).context()

    def explain(self, key: str, *, at: int | None = None) -> Explanation:
        """Return the supporting evidence at the current or a saved sequence."""
        key = _text("key", key, identifier=True)
        if at is not None:
            _number("at", at, 0)
        state, rows = self._store.explain_data(key, at=at)
        if state is None:
            raise UnknownCommitmentError(f"unknown commitment: {key!r}")
        return Explanation.from_results(state, rows)

    def history(
        self, key: str | None = None, *, after: int = 0, limit: int = 100
    ) -> tuple[Change, ...]:
        """Read a page of changes after an identity-wide sequence, oldest first."""
        if key is not None:
            _text("key", key, identifier=True)
        rows = self._store.history(key, after=_number("after", after, 0),
                                   limit=_number("limit", limit, 1, 1000))
        return tuple(Change.from_result(row) for row in rows)

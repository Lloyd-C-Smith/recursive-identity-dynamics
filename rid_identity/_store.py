"""SQLite storage for commitments and persistent selves."""

from __future__ import annotations

from contextlib import contextmanager
import json
import sqlite3
from threading import RLock

from ._types import (
    EventConflictError, IdentityError, InvalidTransitionError, UnknownCommitmentError,
    VersionConflictError,
)


_APPLICATION_ID = 0x52494449  # "RIDI" in a SQLite header
_SCHEMA_VERSION = 2
_MAX_PAGE = 1000

_SCHEMA = (
    """CREATE TABLE rid_events (
        identity_id TEXT NOT NULL,
        sequence INTEGER NOT NULL,
        event_id TEXT NOT NULL,
        commitment_key TEXT NOT NULL,
        previous_sequence INTEGER,
        command_json TEXT NOT NULL,
        state_json TEXT NOT NULL,
        PRIMARY KEY (identity_id, sequence),
        UNIQUE (identity_id, event_id),
        FOREIGN KEY (identity_id, previous_sequence)
            REFERENCES rid_events(identity_id, sequence)
    ) WITHOUT ROWID""",
    """CREATE INDEX rid_key_history
        ON rid_events(identity_id, commitment_key, sequence)""",
    """CREATE TABLE rid_heads (
        identity_id TEXT NOT NULL,
        commitment_key TEXT NOT NULL,
        sequence INTEGER NOT NULL,
        PRIMARY KEY (identity_id, commitment_key),
        FOREIGN KEY (identity_id, sequence) REFERENCES rid_events(identity_id, sequence)
    ) WITHOUT ROWID""",
)

_SELF_SCHEMA = (
    """CREATE TABLE rid_self_events (
        identity_id TEXT NOT NULL,
        sequence INTEGER NOT NULL,
        event_id TEXT NOT NULL,
        operation TEXT NOT NULL,
        decision_id TEXT,
        command_json TEXT NOT NULL,
        result_json TEXT NOT NULL,
        PRIMARY KEY (identity_id, sequence),
        UNIQUE (identity_id, event_id),
        UNIQUE (identity_id, decision_id),
        FOREIGN KEY (identity_id, decision_id) REFERENCES rid_self_events(identity_id, event_id)
    ) WITHOUT ROWID""",
    """CREATE TABLE rid_selves (
        identity_id TEXT NOT NULL PRIMARY KEY,
        sequence INTEGER NOT NULL,
        state_json TEXT NOT NULL,
        FOREIGN KEY (identity_id, sequence) REFERENCES rid_self_events(identity_id, sequence)
    ) WITHOUT ROWID""",
)

_EVENT_SELECT = """
    SELECT e.sequence, e.command_json, prior.state_json, e.state_json
    FROM rid_events AS e
    LEFT JOIN rid_events AS prior
      ON prior.identity_id = e.identity_id AND prior.sequence = e.previous_sequence
"""
_HEAD_SELECT = """
    SELECT h.sequence, e.state_json
    FROM rid_heads AS h JOIN rid_events AS e
      ON e.identity_id = h.identity_id AND e.sequence = h.sequence
    WHERE h.identity_id = ?
"""


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _validate_page(after, limit):
    if type(after) is not int or not 0 <= after <= 2**63 - 1:
        raise ValueError("after must be a nonnegative SQLite event sequence")
    if type(limit) is not int or not 1 <= limit <= _MAX_PAGE:
        raise ValueError(f"limit must be an integer from 1 to {_MAX_PAGE}")


def _result(row):
    sequence, command, before, after = row
    return {
        "sequence": sequence,
        "command": json.loads(command),
        "before": json.loads(before) if before is not None else None,
        "after": json.loads(after),
    }


class Store:
    """One identity's namespace; different handles may share a database file."""

    def __init__(self, path, identity_id):
        self.identity_id = identity_id
        self._lock = RLock()
        self._db = sqlite3.connect(
            path, timeout=10, isolation_level=None, check_same_thread=False
        )
        try:
            self._db.execute("PRAGMA foreign_keys = ON")
            self._open_schema()
        except BaseException:
            self.close()
            raise

    def close(self):
        with self._lock:
            self._db.close()

    @contextmanager
    def _transaction(self, *, write=False):
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield
                self._db.commit()
            except BaseException:
                self._db.rollback()
                raise

    def _open_schema(self):
        # Serializing the header check with creation also protects two first-open
        # calls in different processes. No tables in an unrelated database are edited.
        with self._transaction(write=True):
            app_id = self._db.execute("PRAGMA application_id").fetchone()[0]
            version = self._db.execute("PRAGMA user_version").fetchone()[0]
            if app_id == _APPLICATION_ID:
                if version == _SCHEMA_VERSION:
                    return
                if version != 1:
                    raise IdentityError(f"Unsupported RID database version {version}")
                # Version 1 already has the complete commitment schema.
                statements = _SELF_SCHEMA
            else:
                objects = self._db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
                if app_id or version or objects:
                    raise IdentityError("This database already belongs to another application")
                statements = _SCHEMA + _SELF_SCHEMA
                self._db.execute(f"PRAGMA application_id = {_APPLICATION_ID}")
            for statement in statements:
                self._db.execute(statement)
            self._db.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")

    def load_self(self):
        with self._lock:
            row = self._db.execute(
                "SELECT state_json FROM rid_selves WHERE identity_id = ?", (self.identity_id,)
            ).fetchone()
            return json.loads(row[0]) if row else None

    def _decision_for_reflection(self, decision_id):
        args = (self.identity_id, decision_id)
        decision = self._db.execute(
            """SELECT result_json FROM rid_self_events
               WHERE identity_id = ? AND event_id = ? AND operation = 'choose'""", args
        ).fetchone()
        if decision is None:
            raise InvalidTransitionError(f"No decision with event ID {decision_id!r} for this identity")
        reflected = self._db.execute(
            "SELECT 1 FROM rid_self_events WHERE identity_id = ? AND decision_id = ?", args
        ).fetchone()
        if reflected is not None:
            raise InvalidTransitionError(f"Decision {decision_id!r} already has a reflection")
        return json.loads(decision[0])

    def apply_self(self, command, transition, *, origin=None):
        """Record a command, optionally forming a self atomically with its first choice."""
        command_json = _encode(command)
        event_id = command["event_id"]
        with self._transaction(write=True):
            existing = self._db.execute(
                """SELECT command_json, result_json FROM rid_self_events
                   WHERE identity_id = ? AND event_id = ?""", (self.identity_id, event_id)
            ).fetchone()
            if existing is not None:
                if existing[0] != command_json:
                    raise EventConflictError(f"Event ID {event_id!r} was used for a different command")
                return json.loads(existing[1])

            current = self._db.execute(
                "SELECT sequence, state_json FROM rid_selves WHERE identity_id = ?", (self.identity_id,)
            ).fetchone()
            sequence, previous = (current[0] + 1, json.loads(current[1])) if current else (1, None)
            if current is None and command["op"] == "choose" and origin is not None:
                if origin["op"] != "form":
                    raise InvalidTransitionError("The origin of a self must be a form command")
                if origin["event_id"] == event_id:
                    raise EventConflictError(f"Formation and choice share event ID {event_id!r}")
                previous, _ = self._advance_self(origin, _encode(origin), transition, sequence, previous)
                sequence += 1
            _, result = self._advance_self(command, command_json, transition, sequence, previous)
            return result

    def _advance_self(self, command, command_json, transition, sequence, previous):
        operation = command["op"]
        decision_id = command["decision_id"] if operation == "reflect" else None
        decision = self._decision_for_reflection(decision_id) if operation == "reflect" else None
        state, result = transition(previous, command, decision)
        state_json, result_json = _encode(state), _encode(result)
        self._db.execute(
            """INSERT INTO rid_self_events
               (identity_id, sequence, event_id, operation, decision_id, command_json, result_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (self.identity_id, sequence, command["event_id"], operation, decision_id, command_json, result_json),
        )
        self._db.execute(
            """INSERT INTO rid_selves (identity_id, sequence, state_json) VALUES (?, ?, ?)
               ON CONFLICT (identity_id) DO UPDATE SET
                   sequence = excluded.sequence, state_json = excluded.state_json""",
            (self.identity_id, sequence, state_json),
        )
        return state, json.loads(result_json)

    def self_history(self, *, after=0, limit=100):
        """Read a page of this self's accepted commands and their original receipts."""
        _validate_page(after, limit)
        with self._lock:
            rows = self._db.execute(
                """SELECT sequence, command_json, result_json FROM rid_self_events
                   WHERE identity_id = ? AND sequence > ? ORDER BY sequence LIMIT ?""",
                (self.identity_id, after, limit),
            )
            return [
                {"sequence": seq, "command": json.loads(cmd), "result": json.loads(receipt)}
                for seq, cmd, receipt in rows
            ]

    def append(self, command, transition):
        command_json = _encode(command)
        event_id = command["event_id"]
        key = command["key"]
        with self._transaction(write=True):
            existing = self._db.execute(
                _EVENT_SELECT + " WHERE e.identity_id = ? AND e.event_id = ?",
                (self.identity_id, event_id),
            ).fetchone()
            if existing is not None:
                if existing[1] != command_json:
                    raise EventConflictError(f"Event ID {event_id!r} was used for a different command")
                return _result(existing)

            head = self._db.execute(
                _HEAD_SELECT + " AND h.commitment_key = ?", (self.identity_id, key)
            ).fetchone()
            previous_sequence, previous_json = head if head else (None, None)
            previous = json.loads(previous_json) if previous_json is not None else None
            if previous is None and command["op"] != "commit":
                raise UnknownCommitmentError(f"No commitment named {key!r}.")
            version = previous["version"] if previous is not None else 0
            expected = command["expected_version"]
            if expected is not None and version != expected:
                raise VersionConflictError(f"{key!r} has version {version} (expected {expected})")

            after_json = _encode(transition(previous, command))
            sequence = self._db.execute(
                "SELECT COALESCE(MAX(sequence), 0) + 1 FROM rid_events WHERE identity_id = ?",
                (self.identity_id,),
            ).fetchone()[0]
            self._db.execute(
                """INSERT INTO rid_events
                   (identity_id, sequence, event_id, commitment_key, previous_sequence,
                    command_json, state_json) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (self.identity_id, sequence, event_id, key, previous_sequence, command_json, after_json),
            )
            self._db.execute(
                """INSERT INTO rid_heads (identity_id, commitment_key, sequence) VALUES (?, ?, ?)
                   ON CONFLICT (identity_id, commitment_key) DO UPDATE SET sequence = excluded.sequence""",
                (self.identity_id, key, sequence),
            )
            return _result((sequence, command_json, previous_json, after_json))

    def state(self, key):
        with self._lock:
            row = self._db.execute(
                _HEAD_SELECT + " AND h.commitment_key = ?", (self.identity_id, key)
            ).fetchone()
            return json.loads(row[1]) if row else None

    def states(self):
        with self._lock:
            rows = self._db.execute(
                _HEAD_SELECT + " ORDER BY h.commitment_key", (self.identity_id,)
            )
            return [json.loads(row[1]) for row in rows]

    def _latest_sequence(self, at):
        """Validate a requested cursor against the identity in the current transaction."""
        if at is not None and (type(at) is not int or not 0 <= at <= 2**63 - 1):
            raise ValueError("at must be a nonnegative SQLite event sequence")
        sequence = self._db.execute(
            "SELECT COALESCE(MAX(sequence), 0) FROM rid_events WHERE identity_id = ?",
            (self.identity_id,),
        ).fetchone()[0]
        if at is not None and at > sequence:
            raise ValueError(f"Requested sequence {at} exceeds latest sequence {sequence}")
        return sequence

    def snapshot(self, *, at=None):
        """Return this namespace's state at the requested accepted-event sequence."""
        with self._transaction():
            sequence = self._latest_sequence(at)
            if at is None or at == sequence:
                return sequence, self.states()
            if at == 0:
                return 0, []
            rows = self._db.execute(
                """SELECT e.state_json
                   FROM (SELECT commitment_key, MAX(sequence) AS sequence
                         FROM rid_events WHERE identity_id = ? AND sequence <= ?
                         GROUP BY commitment_key) AS h
                   JOIN rid_events AS e ON e.identity_id = ? AND e.sequence = h.sequence
                   ORDER BY h.commitment_key""",
                (self.identity_id, at, self.identity_id),
            )
            return at, [json.loads(row[0]) for row in rows]

    def history(self, key=None, *, after=0, limit=100):
        _validate_page(after, limit)
        sql = _EVENT_SELECT + " WHERE e.identity_id = ? AND e.sequence > ?"
        args = [self.identity_id, after]
        if key is not None:
            sql += " AND e.commitment_key = ?"
            args.append(key)
        with self._lock:
            rows = self._db.execute(sql + " ORDER BY e.sequence LIMIT ?", [*args, limit])
            return [_result(row) for row in rows]

    def explain_data(self, key, *, at=None):
        # The head and its supporting events must describe the same version,
        # including when another process revises the commitment mid-read.
        with self._transaction():
            if at is None:
                state = self.state(key)
            else:
                self._latest_sequence(at)
                row = self._db.execute(
                    """SELECT state_json FROM rid_events
                       WHERE identity_id = ? AND commitment_key = ? AND sequence <= ?
                       ORDER BY sequence DESC LIMIT 1""",
                    (self.identity_id, key, at),
                ).fetchone()
                state = json.loads(row[0]) if row is not None else None
            if state is None:
                return None, []
            event_ids = {state["declaration_id"]}
            event_ids.update(vote["event_id"] for vote in state["votes"].values())
            if state.get("retirement_id") is not None:
                event_ids.add(state["retirement_id"])
            ids = list(event_ids)
            results = []
            for offset in range(0, len(ids), 400):
                batch = ids[offset:offset + 400]
                placeholders = ",".join("?" for _ in batch)
                rows = self._db.execute(
                    "SELECT sequence, command_json FROM rid_events "
                    f"WHERE identity_id = ? AND event_id IN ({placeholders})",
                    [self.identity_id, *batch],
                )
                results.extend({"sequence": seq, "command": json.loads(command)}
                               for seq, command in rows)
            return state, sorted(results, key=lambda event: event["sequence"])

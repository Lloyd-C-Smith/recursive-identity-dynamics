import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

from rid_identity._store import Store
from rid_identity._types import EventConflictError, InvalidTransitionError


def event(operation, event_id, **fields):
    return {"op": operation, "event_id": event_id, **fields}


def advance(previous, command, decision):
    if command["op"] == "form":
        state = {"self_id": str(uuid4()), "count": 0}
    else:
        state = previous.copy()
        state["count"] += 1
    receipt = {"self_id": state["self_id"], "count": state["count"], "event_id": command["event_id"]}
    if decision is not None:
        receipt["original"] = decision
    return state, receipt


def create_v1(path):
    # The on-disk schema shipped in 2.1, with an existing event and head.
    with sqlite3.connect(path) as db:
        db.executescript("""
            PRAGMA application_id = 0x52494449;
            PRAGMA user_version = 1;
            CREATE TABLE rid_events (
                identity_id TEXT NOT NULL, sequence INTEGER NOT NULL, event_id TEXT NOT NULL,
                commitment_key TEXT NOT NULL, previous_sequence INTEGER,
                command_json TEXT NOT NULL, state_json TEXT NOT NULL,
                PRIMARY KEY (identity_id, sequence), UNIQUE (identity_id, event_id),
                FOREIGN KEY (identity_id, previous_sequence)
                    REFERENCES rid_events(identity_id, sequence)
            ) WITHOUT ROWID;
            CREATE INDEX rid_key_history ON rid_events(identity_id, commitment_key, sequence);
            CREATE TABLE rid_heads (
                identity_id TEXT NOT NULL, commitment_key TEXT NOT NULL, sequence INTEGER NOT NULL,
                PRIMARY KEY (identity_id, commitment_key),
                FOREIGN KEY (identity_id, sequence) REFERENCES rid_events(identity_id, sequence)
            ) WITHOUT ROWID;
        """)
        command = {"event_id": "origin", "key": "tone", "op": "commit", "expected_version": None}
        state = {"key": "tone", "value": "direct", "version": 1}
        db.execute("INSERT INTO rid_events VALUES ('worker', 1, 'origin', 'tone', NULL, ?, ?)",
                   (json.dumps(command, sort_keys=True, separators=(",", ":")), json.dumps(state)))
        db.execute("INSERT INTO rid_heads VALUES ('worker', 'tone', 1)")
    return command, state


class SelfStorageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "identity.sqlite"

    def open(self, name="worker"):
        store = Store(self.path, name)
        self.addCleanup(store.close)
        return store

    def test_v1_migration_keeps_commitments_and_both_sequences(self):
        old_command, old_state = create_v1(self.path)
        store = self.open()
        self.assertEqual(store.snapshot(), (1, [old_state]))
        self.assertEqual(store.append(old_command, None)["sequence"], 1)
        self.assertIsNone(store.load_self())
        formed = store.apply_self(event("form", "origin"), advance)
        self.assertEqual(store.self_history()[0]["result"], formed)
        result = store.append(dict(old_command, event_id="next"), lambda old, _: dict(old, version=2))
        self.assertEqual(result["sequence"], 2)
        self.assertEqual(store.snapshot(at=1), (1, [old_state]))
        self.assertEqual([row["sequence"] for row in store.self_history()], [1])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (2,))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_interrupted_migration_leaves_v1_intact(self):
        _, state = create_v1(self.path)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE rid_selves (existing TEXT)")
        with self.assertRaises(sqlite3.OperationalError):
            self.open()
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (1,))
            self.assertEqual(db.execute(
                "SELECT name FROM sqlite_master WHERE name = 'rid_self_events'"
            ).fetchall(), [])
            self.assertEqual(json.loads(db.execute("SELECT state_json FROM rid_events").fetchone()[0]), state)

    def test_restart_idempotency_namespace_and_cursor(self):
        store = self.open()
        form = event("form", "1", traits={"b": 2, "a": 1})
        original = store.apply_self(form, advance)
        choice = event("choose", "2", options=["first", "second"])
        decided = store.apply_self(choice, advance)
        store.close()
        store = self.open()
        self.assertEqual(store.load_self(), {"self_id": original["self_id"], "count": 1})
        self.assertEqual(store.apply_self(event("form", "1", traits={"a": 1, "b": 2}), None), original)
        with self.assertRaises(EventConflictError):
            store.apply_self(dict(choice, options=["second", "first"]), None)
        with self.assertRaises(EventConflictError):
            store.apply_self(event("reorient", "2"), None)
        self.assertEqual(store.self_history(after=1, limit=1), [
            {"sequence": 2, "command": choice, "result": decided}
        ])
        for args in ({"after": False}, {"after": -1}, {"after": 2**63}, {"limit": 0}, {"limit": 1001}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                store.self_history(**args)
        self.assertEqual(store.self_history(after=2), [])
        other = self.open("other")
        self.assertIsNone(other.load_self())
        self.assertEqual(other.self_history(), [])
        self.assertNotEqual(other.apply_self(form, advance)["self_id"], original["self_id"])

    def test_reflect_requires_own_unreviewed_choice_and_replays_original(self):
        store = self.open()
        other = self.open("other")
        store.apply_self(event("form", "name"), advance)
        other.apply_self(event("form", "name"), advance)
        other.apply_self(event("choose", "away"), advance)
        for target in ("away", "missing", "name"):
            with self.subTest(target=target), self.assertRaises(InvalidTransitionError):
                store.apply_self(event("reflect", "feedback", decision_id=target), None)
        decision = store.apply_self(event("choose", "choice"), advance)
        feedback = event("reflect", "feedback", decision_id="choice", outcome=1)
        accepted = store.apply_self(feedback, advance)
        self.assertEqual(accepted["original"], decision)
        store.apply_self(event("reorient", "afterwards"), advance)
        self.assertEqual(store.apply_self(feedback, None), accepted)
        with self.assertRaises(EventConflictError):
            store.apply_self(dict(feedback, outcome=-1), None)
        with self.assertRaises(InvalidTransitionError):
            store.apply_self(dict(feedback, event_id="duplicate"), None)
        self.assertEqual(len(store.self_history()), 4)

    def test_sql_failure_rolls_back_event_and_state(self):
        store = self.open()
        store.apply_self(event("form", "origin"), advance)
        before = store.load_self()
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TRIGGER fail BEFORE UPDATE ON rid_selves
                          BEGIN SELECT RAISE(ABORT, 'rollback'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            store.apply_self(event("choose", "retry"), advance)
        self.assertEqual(store.load_self(), before)
        self.assertEqual(len(store.self_history()), 1)
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TRIGGER fail")
        store.apply_self(event("choose", "retry"), advance)
        self.assertEqual([row["sequence"] for row in store.self_history()], [1, 2])

    def test_first_choice_forms_the_self_in_one_transaction(self):
        store = self.open()
        origin = event("form", "implicit")
        choose = event("choose", "decision")
        with self.assertRaises(EventConflictError):
            store.apply_self(choose, advance, origin=dict(origin, event_id="decision"))

        def reject_choice(previous, command, decision):
            if command["op"] == "choose":
                self.assertIsNotNone(previous)
                raise ValueError("invalid choice")
            return advance(previous, command, decision)

        with self.assertRaisesRegex(ValueError, "invalid choice"):
            store.apply_self(choose, reject_choice, origin=origin)
        self.assertIsNone(store.load_self())
        self.assertEqual(store.self_history(), [])
        receipt = store.apply_self(choose, advance, origin=origin)
        self.assertEqual([row["command"] for row in store.self_history()], [origin, choose])
        self.assertEqual(receipt["self_id"], store.load_self()["self_id"])
        fresh_origin = dict(origin, event_id="new-attempt")
        self.assertEqual(store.apply_self(choose, None, origin=fresh_origin), receipt)
        store.apply_self(event("choose", "another"), advance, origin=fresh_origin)
        self.assertEqual([row["command"]["op"] for row in store.self_history()],
                         ["form", "choose", "choose"])

    def test_racing_form_retries_and_reflections(self):
        clients = [self.open(), self.open()]
        start = Barrier(2)

        def run(index, command):
            start.wait(timeout=5)
            try:
                return clients[index].apply_self(command, advance)
            except InvalidTransitionError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            formed = list(executor.map(run, (0, 1), [event("form", "same")] * 2))
            self.assertEqual(formed[0], formed[1])
            clients[0].apply_self(event("choose", "choice"), advance)
            results = list(executor.map(run, (0, 1), [
                event("reflect", event_id, decision_id="choice") for event_id in ("a", "b")
            ]))
        self.assertEqual(results.count(None), 1)
        self.assertEqual([row["sequence"] for row in clients[0].self_history()], [1, 2, 3])

    def test_racing_first_choices_share_one_formation(self):
        clients = [self.open(), self.open()]
        start = Barrier(2)

        def first_choice(index):
            start.wait(timeout=5)
            return clients[index].apply_self(
                event("choose", f"choice-{index}"), advance, origin=event("form", f"origin-{index}")
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            receipts = list(executor.map(first_choice, (0, 1)))
        self.assertEqual(receipts[0]["self_id"], receipts[1]["self_id"])
        self.assertEqual([row["command"]["op"] for row in clients[0].self_history()],
                         ["form", "choose", "choose"])

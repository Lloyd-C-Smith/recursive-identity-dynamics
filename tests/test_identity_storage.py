import json
import multiprocessing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from rid_identity._store import Store
from rid_identity._types import EventConflictError, IdentityError, UnknownCommitmentError, VersionConflictError


def command(event_id, *, key="language", value="English", expected=None):
    return {
        "event_id": event_id, "op": "commit", "key": key, "value": value,
        "signal": None, "source": "client", "reason": "fixture", "expected_version": expected,
    }


def transition(previous, cmd):
    return {
        "key": cmd["key"], "value": cmd["value"], "status": "active",
        "version": previous["version"] + 1 if previous else 1,
        "declaration_id": cmd["event_id"], "votes": {}, "retirement_id": None,
    }


def competing_write(path, start, results, event_id):
    store = Store(path, "worker")
    try:
        start.wait(timeout=15)
        change = store.append(command(event_id, expected=1), transition)
        results.put(("accepted", change["sequence"]))
    except VersionConflictError:
        results.put(("stale", 0))
    finally:
        store.close()


class StoreTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "identity.sqlite"
        self.store = Store(self.path, "worker")
        self.addCleanup(self.store.close)

    def test_restart_idempotence_isolation_and_cursor(self):
        cmd = command("original", expected=0)
        original = self.store.append(cmd, transition)
        self.store.append(command("new", value="French", expected=1), transition)
        self.store.append(command("style", key="tone", value="formal"), transition)
        self.store.close()
        self.store = Store(self.path, "worker")
        self.addCleanup(self.store.close)
        self.assertEqual(self.store.append(cmd, transition), original)
        with self.assertRaises(EventConflictError):
            self.store.append(dict(cmd, reason="different"), transition)
        with self.assertRaises(VersionConflictError):
            self.store.append(command("newer", expected=1), transition)
        seq, states = self.store.snapshot()
        self.assertEqual((seq, [s["key"] for s in states]), (3, ["language", "tone"]))
        self.assertEqual(self.store.state("language")["value"], "French")
        self.assertEqual(self.store.history(after=1, limit=1)[0]["sequence"], 2)
        self.assertEqual([e["sequence"] for e in self.store.history("language")], [1, 2])
        self.assertEqual(self.store.history(after=seq), [])
        other = Store(self.path, "other")
        self.addCleanup(other.close)
        self.assertEqual(other.snapshot(), (0, []))
        self.assertEqual(other.append(cmd, transition), original)
        self.assertEqual(len(self.store.history()), 3)

    def test_historical_snapshots_use_last_accepted_event_per_key_and_identity(self):
        for i, key in enumerate(("zebra", "apple", "zebra", "date", "apple"), start=1):
            self.store.append(command(str(i), key=key, value=str(i)), transition)
        other = Store(self.path, "another")
        self.addCleanup(other.close)
        other.append(command("1", key="foreign"), transition)
        self.assertEqual(self.store.snapshot(at=0), (0, []))
        self.assertEqual(self.store.snapshot(at=5), self.store.snapshot())
        at, states = self.store.snapshot(at=3)
        self.assertEqual(at, 3)
        self.assertEqual([(s["key"], s["value"]) for s in states],
                         [("apple", "2"), ("zebra", "3")])
        for invalid in (6, -1, 0.5, False):
            with self.subTest(at=invalid), self.assertRaises(ValueError):
                self.store.snapshot(at=invalid)
        with self.assertRaises(ValueError):
            other.snapshot(at=2)

    def test_policy_or_sql_failure_leaves_no_partial_state(self):
        self.store.append(command("first"), transition)

        def failed(previous, cmd):
            previous["value"] = "mutated"
            raise ValueError("invalid edit")

        with self.assertRaises(ValueError):
            self.store.append(command("retry"), failed)
        with sqlite3.connect(self.path) as writer:
            writer.execute("""CREATE TRIGGER reject_update BEFORE UPDATE ON rid_heads
                              BEGIN SELECT RAISE(ABORT, 'blocked'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.append(command("retry"), transition)
        self.assertEqual(self.store.snapshot()[0], 1)
        self.assertEqual(self.store.state("language")["value"], "English")
        with sqlite3.connect(self.path) as writer:
            writer.execute("DROP TRIGGER reject_update")
        self.assertEqual(self.store.append(command("retry"), transition)["sequence"], 2)

    def test_concurrent_processes_use_expected_version_and_can_retry(self):
        self.store.append(command("first"), transition)
        ctx = multiprocessing.get_context("spawn")
        start = ctx.Barrier(2)
        results = ctx.Queue()
        workers = [
            ctx.Process(target=competing_write, args=(self.path, start, results, event))
            for event in ("a", "b")
        ]
        for worker in workers:
            worker.start()
        try:
            outcomes = [results.get(timeout=20) for _ in workers]
            for worker in workers:
                worker.join(timeout=10)
                self.assertEqual(worker.exitcode, 0)
        finally:
            for worker in workers:
                if worker.is_alive():
                    worker.terminate()
                    worker.join()
            results.close()
        self.assertEqual(sorted(outcomes), [("accepted", 2), ("stale", 0)])
        events = self.store.history()
        self.assertEqual([e["after"]["version"] for e in events], [1, 2])
        self.assertEqual(events[1]["before"], events[0]["after"])

    def test_unknown_key_precedes_update_version_check(self):
        missing = dict(command("revision", expected=1), op="revise")
        with self.assertRaises(UnknownCommitmentError):
            self.store.append(missing, transition)
        self.assertEqual(self.store.snapshot(), (0, []))

    def test_explanation_uses_current_decision_and_latest_votes(self):
        self.store.append(command("declared"), transition)

        def vote(previous, cmd):
            previous["votes"][cmd["source"]] = {"signal": "support", "event_id": cmd["event_id"]}
            previous["version"] += 1
            return previous

        self.store.append(command("old"), vote)
        self.store.append(command("latest"), vote)
        self.store.append(dict(command("second"), source="external"), vote)
        state, basis = self.store.explain_data("language")
        self.assertEqual(state["version"], 4)
        self.assertEqual([e["command"]["event_id"] for e in basis],
                         ["declared", "latest", "second"])
        self.assertEqual(self.store.explain_data("unknown"), (None, []))
        self.assertEqual(self.store.history()[1]["before"]["votes"], {})

    def test_refuses_foreign_or_future_database_without_altering_it(self):
        foreign = self.path.parent / "notes.sqlite"
        with sqlite3.connect(foreign) as writer:
            writer.execute("CREATE TABLE user_notes (title TEXT)")
            writer.execute("INSERT INTO user_notes VALUES ('keep me')")
        with self.assertRaises(IdentityError):
            Store(foreign, "test")
        with sqlite3.connect(foreign) as reader:
            self.assertEqual(reader.execute("SELECT * FROM user_notes").fetchall(), [("keep me",)])
            self.assertEqual(reader.execute("SELECT name FROM sqlite_master").fetchall(),
                             [("user_notes",)])
        with sqlite3.connect(self.path) as writer:
            writer.execute("PRAGMA user_version = 888")
        with self.assertRaisesRegex(IdentityError, "888"):
            Store(self.path, "test")
        with sqlite3.connect(self.path) as reader:
            self.assertEqual(reader.execute("PRAGMA user_version").fetchone(), (888,))

    def test_memory_store_and_bounded_paging(self):
        store = Store(":memory:", "local")
        self.addCleanup(store.close)
        self.assertEqual(store.snapshot(), (0, []))
        self.assertEqual(store.state("unknown"), None)
        for options in ({"limit": 1001}, {"limit": True}, {"after": -1}, {"after": 1.2}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                store.history(**options)
        result = store.append(command("hello"), transition)
        self.assertEqual(json.loads(json.dumps(result)), result)

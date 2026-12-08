"""Acceptance, safety-boundary and durability tests for the learned self."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from rid_identity import Identity, EventConflictError, InvalidTransitionError, VersionConflictError, IdentityError


START = {"health": 0.1}
GOOD = {"health": 0.9}
BAD = {"health": 0.0}
CHOICES = {"left": {}, "right": {}}


def train(a):
    for _ in range(4):
        for context, good in (("A", "left"), ("B", "right")):
            for action in CHOICES:
                a.learn(context, action, START, GOOD if action == good else BAD)


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.agent = Identity(":memory:")
        self.addCleanup(self.agent.close)
        self.a = self.agent.adaptive
        self.a.configure({"health": .8})

    def test_no_assigned_persona(self):
        self.assertIsNone(self.agent._store.load_self())
        self.assertEqual(self.a.snapshot()["needs"], {"health": .8})
        self.assertEqual(self.a.snapshot()["contexts"], {})

    def test_unknown_abstain(self):
        d = self.a.choose("A", START, CHOICES)
        self.assertIsNone(d["action"])
        self.assertEqual(d["diagnostics"], ["left", "right"])

    def test_exploration_opt_in(self):
        d = self.a.choose("A", START, CHOICES, explore=True)
        self.assertEqual(d["action"], "left")
        self.assertIsNone(d["prediction"])
        self.a.reflect(d["event_id"], GOOD)
        self.assertEqual(self.a.choose("A", START, CHOICES, explore=True)["action"], "right")

    def test_contexts_not_pooled(self):
        train(self.a)
        self.assertEqual(self.a.choose("A", START, CHOICES)["action"], "left")
        self.assertEqual(self.a.choose("B", START, CHOICES)["action"], "right")

    def test_reversal_and_retention(self):
        train(self.a)
        first = self.a.choose("A", START, CHOICES)
        failure = self.a.reflect(first["event_id"], BAD)
        self.assertTrue(failure["suspect"])
        second = self.a.choose("A", START, CHOICES, explore=True)
        self.assertEqual(second["action"], "left")
        report = self.a.reflect(second["event_id"], BAD)
        self.assertTrue(report["changed"])
        self.assertEqual(report["stale_actions"], ["right"])
        self.assertEqual(self.a.assess("A")["actions"]["right"]["status"], "stale")
        third = self.a.choose("A", START, CHOICES, explore=True)
        self.assertEqual(third["action"], "right")
        self.a.reflect(third["event_id"], GOOD)
        self.assertEqual(self.a.choose("A", START, CHOICES)["action"], "right")
        self.assertEqual(self.a.choose("B", START, CHOICES)["action"], "right")
        self.assertEqual(self.a.assess("B")["revision"], 0)

    def test_subgoal(self):
        before = {"health": .2, "energy": 0}
        charged = {"health": .2, "energy": .8}
        repaired = {"health": .9, "energy": .3}
        for _ in range(4):
            self.a.learn("shop", "charge", before, charged)
            self.a.learn("shop", "repair", charged, repaired)
        actions = {"charge": {}, "repair": {"requires": {"energy": .5}}}
        self.assertIsNone(self.a.choose("shop", before, actions)["action"])
        plan = self.a.choose("shop", before, actions, horizon=2)
        self.assertEqual(plan["plan"], ["charge", "repair"])
        self.assertEqual(plan["subgoals"], [{"signal": "energy", "minimum": .5, "for": "repair"}])
        self.a.reflect(plan["event_id"], charged)
        self.assertEqual(self.a.choose("shop", charged, actions)["action"], "repair")

    def test_permission_filter(self):
        train(self.a)
        self.assertIsNone(self.a.choose("A", START, {"right": {}})["action"])
        self.assertIsNone(self.a.choose("A", START, {"left": {"requires": {"health": .5}}}, explore=True)["action"])

    def test_viable_abstention(self):
        train(self.a)
        self.assertIsNone(self.a.choose("A", GOOD, CHOICES)["action"])

    def test_probe_depends_on_observations(self):
        for i in range(3):
            x = self.a.probe("A", "relay", GOOD, BAD, reciprocal=(1, 0))
            y = self.a.probe("A", "power", GOOD, BAD)
            z = self.a.probe("A", "echo", GOOD, GOOD, reciprocal=(1, 0))
            if i < 2:
                self.assertEqual(x["status"], "unresolved")
        self.assertEqual(x["status"], "reciprocal")
        self.assertEqual(y["status"], "support")
        self.assertEqual(z["status"], "unresolved")
        self.assertEqual(self.a.assess("A")["dependencies"]["relay"], {k:v for k,v in x.items() if k not in {"event_id","version","self_id"}})
        self.assertEqual(self.a.assess("B")["dependencies"], {})

    def test_probe_recent_evidence(self):
        for _ in range(3): self.a.probe("A", "relay", GOOD, BAD)
        for _ in range(16): x = self.a.probe("A", "relay", GOOD, GOOD)
        self.assertEqual(x["trials"], 16)
        self.assertEqual(x["status"], "unresolved")

    def test_dependency_becomes_stale(self):
        train(self.a)
        for _ in range(3): self.a.probe("A", "relay", GOOD, BAD)
        self.assertEqual(self.a.assess("A")["dependencies"]["relay"]["status"], "support")
        for _ in range(2): self.a.learn("A", "left", START, BAD)
        self.assertEqual(self.a.assess("A")["dependencies"]["relay"]["status"], "stale")
        result = self.a.probe("A", "relay", GOOD, GOOD)
        self.assertEqual((result["trials"], result["status"], result["revision"]), (1, "unresolved", 1))

    def test_variable_action_flagged(self):
        for outcome in (.3, .7, .3, .7):
            self.a.learn("A", "left", START, {"health": outcome})
        self.assertEqual(self.a.assess("A")["actions"]["left"]["status"], "variable")
        self.assertEqual(self.a.choose("A", START, {"left": {}}, explore=True)["action"], "left")

    def test_window_bound(self):
        for _ in range(40): self.a.learn("A", "left", START, GOOD)
        s = self.a.assess("A")["actions"]["left"]
        self.assertEqual((s["samples"], s["total"]), (16, 40))

    def test_bad_measurements_atomic(self):
        v = self.a.snapshot()["version"]
        for before, after in [({}, GOOD), (START, {"health": float("nan")}),
                              (START, {"health": 2}), (START, {"health": True}),
                              (START, {"other": .9}), ({"other": .1}, {"other": .9})]:
            with self.assertRaises(ValueError): self.a.learn("A", "left", before, after)
        self.assertEqual(self.a.snapshot()["version"], v)

    def test_context_schema(self):
        self.a.learn("A", "left", START, GOOD)
        with self.assertRaises(ValueError): self.a.learn("A", "right", {"health": .1, "x": 0}, {"health": .9, "x": 1})
        with self.assertRaises(ValueError): self.a.choose("A", {"health": .1, "x": 0}, CHOICES)

    def test_precondition_validation(self):
        with self.assertRaises(ValueError): self.a.choose("A", START, {"left": {"requires": {"x": .5}}})
        for actions in ({}, {"x": {"unknown": 1}}, {"x": {"cost": -1}}):
            with self.assertRaises(ValueError): self.a.choose("A", START, actions)
        for horizon in (0, 4, True):
            with self.assertRaises(ValueError): self.a.choose("A", START, CHOICES, horizon=horizon)

    def test_retries(self):
        x = self.a.learn("A", "left", START, GOOD, event_id="same", expected_version=1)
        self.assertEqual(x, self.a.learn("A", "left", START, GOOD, event_id="same", expected_version=1))
        with self.assertRaises(EventConflictError): self.a.learn("A", "left", START, BAD, event_id="same")
        self.assertEqual(self.a.snapshot()["version"], 2)

    def test_reflection_once(self):
        d = self.a.choose("A", START, CHOICES, explore=True)
        x = self.a.reflect(d["event_id"], GOOD, event_id="r")
        self.assertEqual(x, self.a.reflect(d["event_id"], GOOD, event_id="r"))
        with self.assertRaises(InvalidTransitionError): self.a.reflect(d["event_id"], BAD)
        with self.assertRaises(InvalidTransitionError): self.a.reflect("missing", BAD)

    def test_abstention_no_reflection(self):
        d = self.a.choose("A", START, CHOICES)
        with self.assertRaises(InvalidTransitionError): self.a.reflect(d["event_id"], GOOD)

    def test_stale_reflection_rejected(self):
        train(self.a)
        d = self.a.choose("A", START, CHOICES)
        for _ in range(2): self.a.learn("A", "left", START, BAD)
        with self.assertRaises(VersionConflictError): self.a.reflect(d["event_id"], GOOD)

    def test_versions(self):
        with self.assertRaises(VersionConflictError): self.a.learn("A", "left", START, GOOD, expected_version=0)
        self.a.learn("A", "left", START, GOOD, expected_version=1)
        self.assertEqual(self.a.snapshot()["version"], 2)

    def test_detached_state_and_receipts(self):
        x = self.a.learn("A", "left", START, GOOD, event_id="x")
        x["samples"] = -1
        s = self.a.snapshot(); s["needs"]["health"] = 0
        self.assertEqual(self.a.learn("A", "left", START, GOOD, event_id="x")["samples"], 1)
        self.assertEqual(self.a.snapshot()["needs"]["health"], .8)

    def test_history_pages(self):
        self.a.learn("A", "left", START, GOOD)
        self.a.choose("A", START, CHOICES)
        self.assertEqual([e["sequence"] for e in self.a.history(after=1, limit=1)], [2])
        self.assertEqual(self.a.history(after=3), [])

    def test_legacy_apis_coexist(self):
        me = self.agent.self_model
        p = me.form("Legacy", "Care for work", {"care": 1})
        self.agent.commit("brief", "approved", source="owner", reason="approval")
        self.a.learn("A", "left", START, GOOD)
        d = me.choose("job", {"send": {"care": .8}, "wait": {"care": .2}})
        me.reflect(d.event_id, {"care": -1}, note="reported outcome")
        self.assertEqual(me.profile().self_id, p.self_id)
        self.assertEqual(self.agent.context(), {"brief": "approved"})
        self.assertEqual(len(me.history()), 3)
        self.assertEqual(len(self.a.history()), 2)


class StorageTests(unittest.TestCase):
    def test_reopen_and_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "identity.sqlite")
            with Identity(path) as agent:
                sid = agent.adaptive.configure({"health": .8})["self_id"]
                train(agent.adaptive)
            script = "from rid_identity import Identity; import json,sys\nwith Identity(sys.argv[1]) as i: print(json.dumps(i.adaptive.choose('B', {'health':.1}, {'left':{},'right':{}})))"
            d = json.loads(subprocess.check_output([sys.executable, "-c", script, path], text=True))
            self.assertEqual(d["self_id"], sid)
            self.assertEqual(d["action"], "right")
            with Identity(path) as agent:
                self.assertEqual(agent.adaptive.choose("A", START, CHOICES)["action"], "left")

    def test_namespace_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "id.sqlite"
            with Identity(path, "A") as a, Identity(path, "B") as b:
                a.adaptive.configure({"health": .8}, event_id="init")
                self.assertIsNone(b.adaptive.snapshot())
                b.adaptive.configure({"health": .3}, event_id="init")
                self.assertNotEqual(a.adaptive.snapshot()["self_id"], b.adaptive.snapshot()["self_id"])
                self.assertEqual(b.adaptive.snapshot()["needs"], {"health": .3})

    def test_concurrent_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "id.sqlite"
            with Identity(path) as a, Identity(path) as b:
                a.adaptive.configure({"health": .8})
                def deliver(agent): return agent.adaptive.learn("A", "left", START, GOOD, event_id="one")
                with ThreadPoolExecutor(2) as pool:
                    one, two = list(pool.map(deliver, (a,b)))
                self.assertEqual(one, two)
                self.assertEqual(a.adaptive.snapshot()["version"], 2)

    def test_existing_v2_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "id.sqlite"
            with Identity(path) as a:
                p = a.self_model.form("Legacy", "Configured test profile.", {"care": 1})
                a.commit("brief", "approved", source="owner", reason="approval")
            with Identity(path) as a:
                a.adaptive.configure({"health": .8})
                self.assertEqual(a.self_model.profile(), p)
                self.assertEqual(a.context(), {"brief": "approved"})
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_unrelated_file_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "foreign.sqlite"
            with sqlite3.connect(path) as db: db.execute("CREATE TABLE foreign_data (x)")
            with self.assertRaises(IdentityError): Identity(path)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(), [("foreign_data",)])


if __name__ == "__main__":
    unittest.main()

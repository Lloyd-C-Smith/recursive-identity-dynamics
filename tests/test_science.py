"""Scientific acceptance, persistence, inference and resource-boundary tests."""
import math
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rid_identity import Identity, Scientist, EventConflictError, InvalidTransitionError, VersionConflictError


def train_affine(me, context="reservoir", action="swap"):
    for x in [0.0, 0.25, 0.75, 1.0] * 4:
        me.learn(context, action, {"health": 0.4, "purity": x}, {"health": 0.1 + 0.8*x, "purity": 0.3})


def study_spec():
    return {
        "shape": {"cost": {"energy": 1}, "likelihoods": {"repair": {"yes": 1, "no": 0}, "reset": {"yes": 1, "no": 0}}},
        "coherence": {"cost": {"energy": 2}, "likelihoods": {"repair": {"yes": 1, "no": 0}, "reset": {"yes": 0, "no": 1}}},
        "noisy": {"cost": {"energy": 1}, "likelihoods": {"repair": {"yes": 0.8, "no": 0.2}, "reset": {"yes": 0.2, "no": 0.8}}},
    }


class ScienceTests(unittest.TestCase):
    def setUp(self):
        self.agent = Identity(":memory:")
        self.addCleanup(self.agent.close)
        self.me = self.agent.science
        self.me.configure({"health": 0.8}, event_id="origin")

    def test_public_api_and_empty_history(self):
        self.assertIsInstance(self.me, Scientist)
        self.assertEqual(len(self.me.history()), 1)
        self.assertIsNone(self.me.predict("new", "left", {"health": 0.1}))
        self.assertEqual(self.me.dependencies("new"), [])
        self.assertIsNone(self.me.choose("new", {"health": 0.1}, {"left": {}})["action"])

    def test_affine_quantum_acceptance(self):
        train_affine(self.me)
        for i in range(1, 100):
            x = i / 100
            p = self.me.predict("reservoir", "swap", {"health": 0.4, "purity": x})
            self.assertEqual(p["family"], "affine")
            self.assertLess(abs(p["prediction"]["health"] - (0.1+0.8*x)), 1e-12)
            self.assertFalse(p["outside_support"])
        self.assertGreater(self.me.assess("reservoir", {"health": 0.4, "purity": 0.9})["actions"]["swap"]["disagreement"], 0.1)

    def test_quantum_reservoir_replay_fixture(self):
        data = json.loads((Path(__file__).parent / "fixtures" / "quantum_reservoir.json").read_text(encoding="utf-8"))
        signals = data["signals"]
        for _ in range(data["training_repeats"]):
            for b, a in data["training"]:
                self.me.learn("quantum", "swap", dict(zip(signals, b)), dict(zip(signals, a)))
        idle = data["idle_health"]
        for b, a in data["test"]:
            p = self.me.predict("quantum", "swap", dict(zip(signals, b)))
            self.assertEqual(p["family"], "affine")
            self.assertFalse(p["outside_support"])
            self.assertLess(abs(p["prediction"]["health"] - a[0]), 1e-12)
            self.assertEqual(p["prediction"]["health"] > idle, a[0] > idle)

    def test_nonlinear_model_selection(self):
        for i in range(11):
            x = i / 10
            self.me.learn("curve", "apply", {"health": 0.2, "x": x}, {"health": 0.1+0.7*x*x, "x": x})
        p = self.me.predict("curve", "apply", {"health": 0.2, "x": 0.37})
        self.assertEqual(p["family"], "quadratic")
        self.assertAlmostEqual(p["prediction"]["health"], 0.1+0.7*0.37**2, places=10)

    def test_constant_effect_wins_tie(self):
        for x in [0.1, 0.2, 0.3, 0.4] * 2:
            self.me.learn("constant", "add", {"health": x}, {"health": x+0.2})
        p = self.me.predict("constant", "add", {"health": 0.25})
        self.assertEqual(p["family"], "constant")
        self.assertAlmostEqual(p["prediction"]["health"], 0.45)

    def test_no_validation_for_repeated_state(self):
        for _ in range(8):
            self.me.learn("one", "fix", {"health": 0.1}, {"health": 0.9})
        p = self.me.predict("one", "fix", {"health": 0.1})
        self.assertIsNone(p["validation_mae"])
        self.assertEqual(p["distinct_states"], 1)
        self.assertEqual(p["family"], "constant")

    def test_joint_extrapolation_is_flagged(self):
        for x in [0.1, 0.3, 0.6, 0.8] * 2:
            self.me.learn("joint", "apply", {"health": 0.1, "x": x, "y": x}, {"health": 0.9, "x": x, "y": x})
        before = {"health": 0.1, "x": 0.3, "y": 0.6}
        p = self.me.predict("joint", "apply", before)
        self.assertEqual(p["outside_ranges"], [])
        self.assertTrue(p["outside_affine_hull"])
        self.assertTrue(p["outside_support"])
        d = self.me.choose("joint", before, {"apply": {}})
        self.assertIsNone(d["action"])
        self.assertIn("apply", d["diagnostics"])
        self.assertEqual(self.me.choose("joint", before, {"apply": {}}, allow_extrapolation=True)["action"], "apply")

    def test_state_range_extrapolation(self):
        train_affine(self.me)
        p = self.me.predict("reservoir", "swap", {"health": 0.7, "purity": 0.8})
        self.assertEqual(p["outside_ranges"], ["health"])
        self.assertTrue(p["outside_support"])

    def test_learns_new_state_without_claiming_regime_change(self):
        train_affine(self.me)
        r = self.me.learn("reservoir", "swap", {"health": 0.8, "purity": 0.8}, {"health": 0.2, "purity": 0.4})
        self.assertFalse(r["changed"])
        self.assertFalse(r["suspect"])

    def test_context_reversal_and_stale_reflection(self):
        before = {"health": 0.1}
        for _ in range(8):
            for c, action, after in [("A", "left", 0.9), ("A", "right", 0.1), ("B", "left", 0.1), ("B", "right", 0.9)]:
                self.me.learn(c, action, before, {"health": after})
        decision = self.me.choose("A", before, {"left": {}, "right": {}})
        self.assertEqual(decision["action"], "left")
        for i in range(3):
            self.me.probe("A", ["link"], str(i), {"health": 1}, {"health": 0})
        r = self.me.learn("A", "left", before, {"health": 0})
        self.assertTrue(r["suspect"])
        self.assertIsNone(self.me.choose("A", before, {"left": {}})["action"])
        r = self.me.learn("A", "left", before, {"health": 0})
        self.assertTrue(r["changed"])
        self.assertEqual(self.me.dependencies("A"), [])
        with self.assertRaises(VersionConflictError):
            self.me.reflect(decision["event_id"], {"health": 0})
        for _ in range(4):
            self.me.learn("A", "right", before, {"health": 0.9})
        self.assertEqual(self.me.choose("A", before, {"left": {}, "right": {}})["action"], "right")
        self.assertEqual(self.me.choose("B", before, {"left": {}, "right": {}})["action"], "right")
        self.assertEqual(self.me.assess("B", before)["revision"], 0)

    def _train_plan(self):
        for h in [0.1, 0.2, 0.3]:
            for e in [0.1, 0.2, 0.4]:
                self.me.learn("machine", "charge", {"health": h, "energy": e}, {"health": h, "energy": e+0.4})
            for e in [0.5, 0.7, 0.9]:
                self.me.learn("machine", "repair", {"health": h, "energy": e}, {"health": h+0.7, "energy": e-0.5})
        return {"health": 0.1, "energy": 0.1}, {"charge": {"cost": {"fuel": 1}}, "repair": {"cost": {"fuel": 1}, "requires": {"energy": 0.5}}}

    def test_resource_plan_and_derived_goal(self):
        before, actions = self._train_plan()
        d = self.me.choose("machine", before, actions, budget={"fuel": 2}, horizon=2)
        self.assertEqual(d["plan"], ["charge", "repair"])
        self.assertEqual(d["projected_remaining"], {"fuel": 0})
        self.assertEqual(d["subgoals"], [{"signal": "energy", "minimum": 0.5, "for": "repair"}])
        self.assertAlmostEqual(d["predicted_final"]["health"], 0.8)
        self.assertIsNone(self.me.choose("machine", before, actions, budget={"fuel": 1}, horizon=2)["action"])
        self.assertIsNone(self.me.choose("machine", before, actions, budget={"fuel": 2}, horizon=1)["action"])

    def test_guards_and_allowlist(self):
        before, actions = self._train_plan()
        d = self.me.choose("machine", before, actions, budget={"fuel": 2}, guards={"energy": 0.2}, horizon=2)
        self.assertIsNone(d["action"])
        d = self.me.choose("machine", before, {"charge": actions["charge"]}, budget={"fuel": 2}, horizon=2)
        self.assertIsNone(d["action"])

    def test_state_conditioned_choice(self):
        train_affine(self.me)
        for x in [0, 0.25, 0.75, 1] * 4:
            self.me.learn("reservoir", "idle", {"health": 0.4, "purity": x}, {"health": 0.45, "purity": x})
        for x, expected in [(0.15, "idle"), (0.9, "swap")]:
            d = self.me.choose("reservoir", {"health": 0.4, "purity": x}, {"swap": {}, "idle": {}})
            self.assertEqual(d["action"], expected)

    def test_collective_dependence_matched_controls(self):
        for i in range(4):
            block = f"trial-{i}"
            for parts, h in [(["A"], 1), (["B"], 1), (["B", "A"], 0.2)]:
                self.me.probe("memory", parts, block, {"health": 1}, {"health": h})
        reports = {tuple(r["parts"]): r for r in self.me.dependencies("memory")}
        self.assertEqual(reports[("A",)]["status"], "unresolved")
        self.assertEqual(reports[("A", "B")]["status"], "support")
        self.assertEqual(reports[("A", "B")]["matched_blocks"], 4)
        self.assertAlmostEqual(reports[("A", "B")]["joint_excess"]["health"], 0.8)

    def test_collective_evidence_does_not_pool_unmatched_trials(self):
        for part, block, h in [(["A"], "x", 0.9), (["B"], "y", 0.9), (["A", "B"], "z", 0.2)]:
            self.me.probe("m", part, block, {"health": 1}, {"health": h})
        joint = next(r for r in self.me.dependencies("m") if len(r["parts"]) == 2)
        self.assertIsNone(joint["joint_excess"])
        self.assertEqual(joint["matched_blocks"], 0)

    def test_reject_duplicate_or_inconsistent_matched_probe(self):
        self.me.probe("m", ["A", "B"], "x", {"health": 1}, {"health": 0.2})
        with self.assertRaises(InvalidTransitionError):
            self.me.probe("m", ["B", "A"], "x", {"health": 1}, {"health": 0.2})
        with self.assertRaises(ValueError):
            self.me.probe("m", ["A"], "x", {"health": 0.9}, {"health": 0.8})

    def test_model_guided_trials_respect_budget(self):
        train_affine(self.me)
        v = self.me.snapshot()["version"]
        ranked = self.me.rank_trials("reservoir", {
            "known": {"action": "swap", "before": {"health": 0.4, "purity": 0.5}, "cost": {"fuel": 1}},
            "unseen": {"action": "swap", "before": {"health": 0.8, "purity": 0.5}, "cost": {"fuel": 1}},
            "unaffordable": {"action": "new", "before": {"health": 0.4, "purity": 0.5}, "cost": {"fuel": 2}},
        }, budget={"fuel": 1})
        self.assertEqual([r["trial"] for r in ranked], ["unseen", "known"])
        self.assertEqual(self.me.snapshot()["version"], v)

    def _study(self, budget=3):
        return self.me.define_study("repair", {"repair": 0.5, "reset": 0.5}, study_spec(), {"energy": budget})

    def test_bayesian_experiment_selection(self):
        self._study()
        scores = self.me.experiment_scores("repair", ["shape", "coherence", "noisy"])
        self.assertEqual(scores[0]["experiment"], "coherence")
        self.assertAlmostEqual(scores[0]["information_bits"], 1)
        self.assertEqual(scores[-1]["information_bits"], 0)
        d = self.me.recommend_experiment("repair", ["shape", "coherence", "noisy"])
        r = self.me.record_experiment(d["event_id"], "yes")
        self.assertEqual(r["posterior"], {"repair": 1, "reset": 0})
        self.assertEqual(r["remaining"], {"energy": 1})
        self.assertIsNone(self.me.recommend_experiment("repair", ["shape", "noisy"])["experiment"])

    def test_budget_and_experiment_allowlist(self):
        self._study(1)
        self.assertEqual(self.me.recommend_experiment("repair", ["coherence", "shape", "noisy"])["experiment"], "noisy")
        self.assertIsNone(self.me.recommend_experiment("repair", ["coherence", "shape"])["experiment"])
        self.assertIsNone(self.me.recommend_experiment("repair", [])["experiment"])
        with self.assertRaises(ValueError):
            self.me.recommend_experiment("repair", ["invented"])

    def test_posterior_accumulation_and_resource_exhaustion(self):
        self._study(3)
        for i in range(3):
            d = self.me.recommend_experiment("repair", ["noisy"])
            r = self.me.record_experiment(d["event_id"], "yes")
            odds = 4**(i+1)
            self.assertAlmostEqual(r["posterior"]["repair"], odds/(1+odds))
            self.assertEqual(r["remaining"]["energy"], 2-i)
        self.assertIsNone(self.me.recommend_experiment("repair", ["noisy"])["experiment"])

    def test_hypothesis_family_can_be_falsified(self):
        spec = {"probe": {"cost": {"token": 1}, "likelihoods": {"A": {"a": 1, "b": 0, "other": 0}, "B": {"a": 0, "b": 1, "other": 0}}}}
        self.me.define_study("unknown", {"A": 0.5, "B": 0.5}, spec, {"token": 2})
        d = self.me.recommend_experiment("unknown", ["probe"])
        r = self.me.record_experiment(d["event_id"], "other")
        self.assertTrue(r["contradicted"])
        self.assertIsNone(r["posterior"])
        self.assertEqual(r["remaining"], {"token": 1})
        self.assertIsNone(self.me.recommend_experiment("unknown", ["probe"])["experiment"])

    def test_experiment_receipts_and_stale_recommendation(self):
        self._study()
        a = self.me.recommend_experiment("repair", ["coherence"], event_id="a")
        b = self.me.recommend_experiment("repair", ["noisy"], event_id="b")
        r = self.me.record_experiment(a["event_id"], "yes", event_id="result")
        self.assertEqual(self.me.record_experiment(a["event_id"], "yes", event_id="result"), r)
        with self.assertRaises(EventConflictError):
            self.me.record_experiment(a["event_id"], "no", event_id="result")
        with self.assertRaises(InvalidTransitionError):
            self.me.record_experiment(a["event_id"], "yes")
        with self.assertRaises(VersionConflictError):
            self.me.record_experiment(b["event_id"], "yes")
        self.assertEqual(self.me.study("repair")["remaining"], {"energy": 1})

    def test_invalid_study_rolls_back(self):
        bad = study_spec()
        bad["shape"]["likelihoods"]["repair"]["yes"] = 0.5
        v = self.me.snapshot()["version"]
        with self.assertRaises(ValueError):
            self.me.define_study("bad", {"repair": 0.5, "reset": 0.5}, bad, {"energy": 2})
        self.assertEqual(self.me.snapshot()["version"], v)

    def test_exact_resource_units(self):
        for cost in (-1, 1.5, True, math.inf, 2**53):
            with self.assertRaises(ValueError):
                self.me.choose("x", {"health": 0.1}, {"left": {"cost": {"fuel": cost}}}, budget={"fuel": 3})
        with self.assertRaises(ValueError):
            self.me.choose("x", {"health": 0.1}, {"left": {"cost": {"fuel": 1}}})

    def test_validation_and_rollback(self):
        v = self.me.snapshot()["version"]
        for before, after in [({"health": math.nan}, {"health": 1}), ({"health": 1}, {"x": 1}), ({"x": 1}, {"x": 0})]:
            with self.assertRaises(ValueError):
                self.me.learn("x", "left", before, after)
        self.assertEqual(self.me.snapshot()["version"], v)
        with self.assertRaises(VersionConflictError):
            self.me.learn("x", "left", {"health": 0}, {"health": 1}, expected_version=v-1)

    def test_reflect_records_original_prediction(self):
        train_affine(self.me)
        before = {"health": 0.4, "purity": 0.9}
        d = self.me.choose("reservoir", before, {"swap": {}}, event_id="choice")
        self.assertEqual(d["action"], "swap")
        actual = {"health": 0.75, "purity": 0.3}
        r = self.me.reflect("choice", actual, event_id="feedback")
        self.assertAlmostEqual(r["decision_error"], 0.07)
        self.assertEqual(self.me.reflect("choice", actual, event_id="feedback"), r)
        with self.assertRaises(InvalidTransitionError):
            self.me.reflect("choice", actual)
        self.assertEqual(self.me.history()[-1]["command"]["after"], actual)

    def test_abstention_wrong_type_and_detached_data(self):
        d = self.me.choose("x", {"health": 0.1}, {"left": {}})
        with self.assertRaises(InvalidTransitionError):
            self.me.reflect(d["event_id"], {"health": 0.9})
        with self.assertRaises(InvalidTransitionError):
            self.me.record_experiment(d["event_id"], "yes")
        s = self.me.snapshot()
        s["needs"]["health"] = 0
        self.assertEqual(self.me.snapshot()["needs"], {"health": 0.8})


class DurabilityTests(unittest.TestCase):
    def test_adopt_adaptive_identity_without_reinterpreting_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rid.sqlite"
            with Identity(path, "relay") as a:
                old = a.adaptive.configure({"health": 0.8})
                a.adaptive.learn("c", "left", {"health": 0.1}, {"health": 0.9})
                self.assertIsNone(a.science.snapshot())
                with self.assertRaises(ValueError):
                    a.science.configure({"health": 0.7})
                new = a.science.configure(event_id="adopt")
                self.assertEqual(new["self_id"], old["self_id"])
                self.assertTrue(new["adopted_adaptive"])
                self.assertIsNone(a.science.predict("c", "left", {"health": 0.1}))
                train_affine(a.science)
                a.commit("rule", "safe", source="host", reason="approved")
                identity = a.self_model.form("Legacy", "Configured test profile.", {"care": 1}).self_id
            with Identity(path, "relay") as a:
                self.assertEqual(a.science.configure(event_id="adopt"), new)
                self.assertEqual(a.adaptive.snapshot()["self_id"], old["self_id"])
                self.assertEqual(a.self_model.profile().self_id, identity)
                self.assertEqual(a.context(), {"rule": "safe"})
                self.assertAlmostEqual(a.science.predict("reservoir", "swap", {"health": 0.4, "purity": 0.6})["prediction"]["health"], 0.58)
            with Identity(path, "other") as b:
                self.assertIsNone(b.science.snapshot())
                self.assertNotEqual(b.science.configure({"health": 0.8})["self_id"], new["self_id"])

    def test_study_continuity_and_exact_once_concurrent_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "science.sqlite"
            with Identity(path) as a:
                m = a.science
                m.configure({"health": 0.9})
                m.define_study("s", {"repair": 0.5, "reset": 0.5}, study_spec(), {"energy": 2})
                d = m.recommend_experiment("s", ["coherence"])
            def deliver(_):
                with Identity(path) as a:
                    return a.science.record_experiment(d["event_id"], "yes", event_id="same-result")
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(deliver, range(8)))
            self.assertTrue(all(r == results[0] for r in results))
            with Identity(path) as a:
                self.assertEqual(a.science.study("s")["remaining"], {"energy": 0})
                self.assertEqual(a.science.study("s")["observations"], 1)
                self.assertEqual(len(a.science.history()), 4)
                self.assertEqual(a.science.history(after=2, limit=1)[0]["sequence"], 3)

    def test_configuration_required(self):
        with Identity(":memory:") as a:
            self.assertIsNone(a.science.snapshot())
            self.assertEqual(a.science.history(), [])
            with self.assertRaises(ValueError):
                a.science.configure()
            with self.assertRaises(InvalidTransitionError):
                a.science.learn("x", "left", {"health": 0.1}, {"health": 1})


if __name__ == "__main__":
    unittest.main()

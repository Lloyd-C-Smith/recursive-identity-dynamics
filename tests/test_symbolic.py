import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / "recursive_identity_dynamics"
sys.path.insert(0, str(SOURCE))
try:
    from recursive_identity_dynamics import RecursiveIdentityDynamics
    from contradiction_engine import ContradictionEngine
    from goal_loop import GoalLoop
    from integrity_filter import IntegrityFilter
    from symbol_graph import SymbolGraph
finally:
    sys.path.remove(str(SOURCE))


class SymbolicTests(unittest.TestCase):
    def setUp(self):
        # The public driver logs initialisation and commitment.
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.engine = RecursiveIdentityDynamics({"seed": 7})

    def test_bias_changes_goal_progress_and_preserves_observed_relations(self):
        goal = "Evaluate symbolic recursion"
        interpreter = self.engine.interpreter
        original = interpreter.interpret("loop returns origin")
        self.engine.meaning_store.reinforce_token("loop", amount=2.0)
        biased = interpreter.interpret("loop returns origin")
        self.assertEqual(biased["goal_evidence"][goal], 2)
        self.assertEqual(original["goal_evidence"][goal], 1)
        self.assertEqual(biased["relations"], original["relations"])
        self.engine.step("loop returns origin")
        self.engine.step("loop returns origin")
        loop_goal = next(g for g in self.engine.goal_loop.goals if g["goal"] == goal)
        self.assertEqual(loop_goal["state"], "achieved")
        self.assertEqual(loop_goal["attempts"], 2)

    def test_goals_resolve_on_evidence_and_can_recur(self):
        goals = GoalLoop()
        for items in (["a"], [], [], ["a"]):
            goals.update_from_interpretation({"goals": items})
        self.assertEqual(goals.evaluate(), ["a"])
        goals.update_from_interpretation({"goals": ["a"]})
        self.assertEqual(goals.consume_events()["achieved"], ["a"])
        goals.update_from_interpretation({"goals": []})
        goals.update_from_interpretation({"goals": ["a"]})
        self.assertEqual(goals.evaluate(), ["a"])
        self.assertEqual(goals.goals[0]["evidence"], 1)

    def test_coherence_measures_observed_structure(self):
        goals = GoalLoop()
        goals.ensure_self_goal()
        for _ in range(20):
            goals.update_from_interpretation({"goals": []})
        self.assertEqual(goals.coherence_score(), 0)
        for _ in range(20):
            goals.update_from_interpretation({"goals": ["a", "b"]})
        self.assertEqual(goals.coherence_score(), 1)
        for i in range(20):
            goals.update_from_interpretation({"goals": ["a" if i % 2 else "b"]})
        self.assertEqual(goals.coherence_score(), 0)

    def test_graph_deduplicates_edges_and_transitive_contradictions(self):
        graph = SymbolGraph()
        for _ in range(2):
            graph.relate("x", "implies", "y")
            graph.relate("y", "implies", "z")
            graph.relate("x", "contradicts", "z")
        self.assertEqual(graph.summary()["edge_count"], 3)
        self.assertEqual(ContradictionEngine(graph).detect(), [("x", "z")])

    def test_integrity_filter_uses_elapsed_turns(self):
        gate = IntegrityFilter()
        gate.observe(.6, "narrowing", [], [])
        gate.observe(.5, "narrowing", [], [])
        gate.observe(.4, "narrowing", [], [])
        self.assertEqual(gate.evaluate()["action"], "block_reinforcement")
        for _ in range(gate.cooldown_turns - 1):
            gate.observe(.4, "narrowing", [], [])
            self.assertEqual(gate.evaluate()["action"], "none")
        gate.observe(.4, "narrowing", [], [])
        self.assertEqual(gate.evaluate()["action"], "downgrade_mode")

    def test_all_interventions_change_the_live_engine(self):
        engine = self.engine
        commands = [
            {"action": "inject_goal", "goal": "Re-open interpretive space"},
            {"action": "downgrade_mode", "target_mode": "exploratory"},
            {"action": "block_reinforcement", "duration": 2},
        ]
        with patch.object(engine.integrity_filter, "evaluate", side_effect=commands):
            engine.step("origin")
            self.assertIn("Re-open interpretive space", engine.goal_loop.evaluate())
            engine.step("origin")
            self.assertEqual(engine.self_model.state["mode"], "exploratory")
            engine.step("origin")
        with patch.object(engine.integrity_filter, "evaluate", return_value={"action": "none"}):
            engine.step("mirror")
            engine.step("mirror")
            self.assertEqual(engine.meaning_store.symbol_strength("mirror"), 0)
            engine.step("mirror")
            self.assertGreater(engine.meaning_store.symbol_strength("mirror"), 0)
        self.assertEqual(len(engine.observer.history), 6)

    def test_actual_commitment_releases_and_recovers_with_default_thresholds(self):
        engine = self.engine
        for i in range(1223):
            engine.step(f"self anchors topic_{i % 8}")
        self.assertIsNone(engine.self_model.locked_invariant)
        self.assertEqual(engine.step("self anchors topic_7")["invariant"], "self")
        before = engine.meaning_store.symbol_strength("self")
        for _ in range(100):
            engine.step("origin anchors other")
        self.assertLess(engine.meaning_store.symbol_strength("self"), before)
        self.assertIsNone(engine.self_model.locked_invariant)
        self.assertIsNone(engine.meaning_store.invariant_symbol)
        self.assertIsNone(engine.observer.invariant)
        for i in range(200):
            engine.step(f"self anchors topic_{i % 8}")
        self.assertEqual(engine.self_model.locked_invariant, "self")
        self.assertEqual(engine.meaning_store.invariant_symbol, "self")
        self.assertEqual(engine.observer.invariant, "self")
        transitions = [e["type"] for e in engine.observer.history if e["type"] != "observation"]
        self.assertEqual(transitions, ["invariant_locked", "invariant_released", "invariant_locked"])
        with tempfile.TemporaryDirectory() as work:
            summary = Path(work) / "summary.json"
            engine.export_summary(summary)
            events = json.loads(summary.read_text(encoding="utf-8"))["commitment_events"]
        self.assertEqual([event["type"] for event in events], transitions)
        self.assertEqual(events[0]["turn"], 1224)

    def test_cli_seed_and_explicit_input_replay(self):
        with tempfile.TemporaryDirectory() as work:
            work = Path(work)
            output = work / "result.json"
            command = [sys.executable, str(SOURCE / "recursive_identity_dynamics.py"),
                       "--summary", str(output)]
            config = work / "params.yaml"
            config.write_text("seed: 8\n", encoding="utf-8")

            def run(*args):
                subprocess.run(command + list(args), cwd=work, capture_output=True, check=True)
                return json.loads(output.read_text(encoding="utf-8"))

            reference = run("--config", str(config), "--steps", "40")
            self.assertEqual(run("--seed", "8", "--steps", "40"), reference)
            generated = run("--steps", "15")
            self.assertEqual(run("--seed", str(generated["seed"]), "--steps", "15"), generated)
            stimuli = work / "inputs.txt"
            stimuli.write_text("self reflects loop\n\norigin anchors loop\n", encoding="utf-8")
            replay = run("--stimuli", str(stimuli), "--no-late-bias")
            self.assertEqual(replay["steps"], 3)
            self.assertFalse(replay["late_bias"])
            self.assertEqual(replay["meaning_summary"]["usage_counts"]["origin"], 1)
            self.assertEqual(run("--stimuli", str(stimuli), "--steps", "2")["steps"], 2)

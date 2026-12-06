import json
import subprocess
import sys
import unittest

from rid_v2.experiments import CONDITIONS, run_scenario, run_suite


class ExperimentTests(unittest.TestCase):
    def test_every_comparison_has_identical_pre_event_history(self):
        for scenario, arms in CONDITIONS.items():
            with self.subTest(scenario=scenario):
                run = run_scenario(scenario, 12, 51, include_trace=True)
                split = run["event_turn"] - 1
                traces = [run["arms"][arm]["trace"] for arm in arms]
                for trace in traces[1:]:
                    self.assertEqual(traces[0][:split], trace[:split])
                    self.assertEqual(traces[0][split]["before"], trace[split]["before"])

    def test_reversal_and_stable_control(self):
        run = run_scenario("reversal", 42, 160)
        learned = run["arms"]["learned"]["post_event"]
        fixed = run["arms"]["fixed_prior"]["post_event"]
        adaptive = run["arms"]["trial_and_error"]["post_event"]
        self.assertLess(learned["mean_abs_state_error"], fixed["mean_abs_state_error"])
        self.assertIsNotNone(learned["recovery_turns"])
        self.assertIsNotNone(adaptive["recovery_turns"])
        self.assertIsNone(fixed["recovery_turns"])
        stable = run_scenario("stable", 42, 160)
        self.assertIsNotNone(stable["arms"]["fixed_prior"]["post_event"]["recovery_turns"])

    def test_commitment_gates_next_action_without_using_future_evidence(self):
        run = run_scenario("reversal", 3, 150, include_trace=True)
        trace = run["arms"]["commitment_gated"]["trace"]
        split = run["event_turn"] - 1
        prior_moves = learned_moves = 0
        for i in range(split, len(trace)):
            row = trace[i]
            prior_action = max(-1.0, min(1.0, -row["before"][0] / 0.5))
            was_committed = trace[i - 1]["observations"][0]["committed"]
            if was_committed:
                if abs(row["actions"][0] - prior_action) > 0.01:
                    learned_moves += 1
            else:
                self.assertEqual(row["actions"][0], prior_action)
                prior_moves += 1
        self.assertGreater(prior_moves, 0)
        self.assertGreater(learned_moves, 0)

    def test_disturbances_are_paired_and_replayable(self):
        a = run_scenario("memory", 8, 32, include_trace=True)
        self.assertEqual(a, run_scenario("memory", 8, 32, include_trace=True))
        self.assertEqual(a["forcing_sha256"], run_scenario("stable", 8, 32)["forcing_sha256"])
        self.assertNotEqual(a["forcing_sha256"], run_scenario("memory", 9, 32)["forcing_sha256"])
        # Physical gain is +0.5 in both arms, so unobserved forcing can be
        # recovered from the actual state transitions, even after paths diverge.
        def external(trace):
            return [r["after"][0] - r["before"][0] - 0.5 * r["actions"][0] for r in trace]

        intact = external(a["arms"]["intact"]["trace"])
        damaged = external(a["arms"]["corrupted"]["trace"])
        for left, right in zip(intact, damaged):
            self.assertAlmostEqual(left, right)

    def test_suite_validates_inputs_and_preserves_failed_recoveries(self):
        with self.assertRaises(ValueError):
            run_suite([], 10)
        with self.assertRaises(ValueError):
            run_suite([3, 3], 10)
        with self.assertRaises(ValueError):
            run_scenario("unknown", 1)
        with self.assertRaises(ValueError):
            run_scenario("memory", 1, 5)
        suite = run_suite([2, 3], 40, ["reversal"])
        fixed = suite["summary"]["reversal"]["fixed_prior"]
        self.assertEqual(fixed["recovered_seeds"], 0)
        self.assertIsNone(fixed["median_turns_among_recoveries"])
        self.assertNotIn("trace", suite["runs"][0]["arms"]["learned"])

    def test_command_line_json_and_invalid_arguments(self):
        command = [sys.executable, "-m", "rid_v2", "--seeds", "7", "--scenario", "memory"]
        result = subprocess.run(command + ["--steps", "13", "--trace"],
                                check=True, capture_output=True, text=True)
        data = json.loads(result.stdout)
        self.assertEqual(len(data["runs"][0]["arms"]["intact"]["trace"]), 13)
        invalid = subprocess.run(command + ["--steps", "1"], capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)

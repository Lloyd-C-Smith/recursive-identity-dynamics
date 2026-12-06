import copy
import sys
import unittest
from uuid import UUID

from rid_identity._self_dynamics import transition
from rid_identity._types import InvalidTransitionError, VersionConflictError


def form(**changes):
    command = dict(op="form", event_id="birth", name="Aster", purpose="Keep promises",
                   priorities={"accuracy": 3, "speed": 1})
    command.update(changes)
    return transition(None, command)


def option(key, **impacts):
    return {"key": key, "impacts": impacts}


def choose(state, options, event_id="d1"):
    return transition(state, dict(op="choose", event_id=event_id, situation="Deliver a report",
                                  options=options))


def reflect(state, decision, outcomes, event_id="lesson"):
    return transition(state, dict(op="reflect", event_id=event_id, decision_id=decision["decision_id"],
                                  outcomes=outcomes, note="Observed after delivery"), decision)


def reorient(state, **changes):
    command = dict(op="reorient", event_id="change", expected_version=state["version"],
                   name="Aster", purpose="Deliver promptly", reason="Emergency response",
                   priorities={"speed": 1})
    command.update(changes)
    return transition(state, command)


class SelfDynamicsTests(unittest.TestCase):
    def test_identity_forms_normalizes_and_can_be_renamed_without_replacing_self(self):
        state, profile = form()
        self.assertEqual(UUID(profile["self_id"]).version, 4)
        self.assertNotEqual(profile["self_id"], form()[1]["self_id"])
        self.assertEqual((state["version"], state["decision_count"], state["reflection_count"]),
                         (1, 0, 0))
        self.assertEqual(profile["priorities"], {"accuracy": .75, "speed": .25})
        with self.assertRaises(InvalidTransitionError):
            transition(state, dict(op="form", event_id="birth-again"))
        with self.assertRaisesRegex(VersionConflictError, "version"):
            reorient(state, expected_version=2)
        next_state, result = reorient(state, name="Sage")
        self.assertEqual(next_state["self_id"], state["self_id"])
        self.assertEqual((result["name"], result["version"]), ("Sage", 2))
        self.assertEqual(state["name"], "Aster")
        self.assertEqual(result["priorities"], {"speed": 1})

    def test_same_options_different_values_yield_different_choices(self):
        options = [option("review", accuracy=1, speed=-1), option("release", accuracy=-1, speed=1)]
        state, _ = form()
        state, first = choose(state, options)
        self.assertEqual(first["action"], "review")
        self.assertEqual(first["scores"], {"review": .5, "release": -.5})
        self.assertEqual(first["contributions"], {"accuracy": .75, "speed": -.25})
        state, _ = reorient(state)
        # Removed priorities are no longer valid dimensions for new forecasts.
        with self.assertRaisesRegex(ValueError, "unknown priority"):
            choose(state, options)
        state, _ = reorient(state, priorities={"accuracy": 1, "speed": 3})
        _, second = choose(state, options, "d2")
        self.assertEqual(second["action"], "release")

    def test_sparse_forecasts_keep_original_weights_and_first_option_wins_ties(self):
        state, _ = form()
        options = [option("quick fix", speed=.75), option("review", accuracy=.25)]
        _, decision = choose(state, options)
        self.assertEqual(decision["action"], "quick fix")
        self.assertEqual(decision["predicted"], {"accuracy": 0, "speed": .75})
        self.assertEqual(decision["scores"], {"quick fix": .1875, "review": .1875})
        _, reversed_order = choose(state, list(reversed(options)))
        self.assertEqual(reversed_order["action"], "review")
        self.assertEqual(reversed_order["runner_up"], "quick fix")
        self.assertIsNone(reversed_order["deciding_priority"])

    def test_explanation_uses_the_decisive_difference_from_the_first_runner_up(self):
        state, _ = form(priorities={"accuracy": 4, "speed": 1})
        options = [option("discard", accuracy=-1), option("fax", accuracy=.75, speed=-1),
                   option("post", accuracy=.75, speed=-1), option("email", accuracy=.75, speed=1)]
        _, decision = choose(state, options)
        self.assertEqual((decision["action"], decision["runner_up"]), ("email", "fax"))
        # Accuracy contributes more to the winning total, but both options are equally accurate.
        self.assertGreater(decision["contributions"]["accuracy"], decision["contributions"]["speed"])
        self.assertEqual(decision["deciding_priority"], "speed")
        state, _ = form(priorities={"speed": 1, "accuracy": 1})
        _, equal_differences = choose(state, [option("A", accuracy=1, speed=1),
                                              option("B", accuracy=.5, speed=.5)])
        self.assertEqual(equal_differences["deciding_priority"], "accuracy")
        _, only = choose(state, [option("A", speed=1)])
        self.assertIsNone(only["runner_up"])
        self.assertIsNone(only["deciding_priority"])

    def test_actual_outcome_changes_next_choice_for_same_options_and_estimates(self):
        state, _ = form()
        options = [option("rush", accuracy=.8, speed=.6), option("review", accuracy=.5, speed=.2)]
        chosen_state, decision = choose(state, options)
        self.assertEqual(decision["action"], "rush")
        self.assertEqual(decision["experience_counts"], {})
        snapshot = copy.deepcopy(chosen_state)
        learned, recorded = reflect(chosen_state, decision, {"accuracy": -1})
        self.assertEqual(recorded["expected"], {"accuracy": .8})
        self.assertEqual(recorded["outcomes"], {"accuracy": -1})
        self.assertEqual(recorded["action"], "rush")
        self.assertEqual(chosen_state, snapshot)
        self.assertEqual(learned["experiences"], {"rush": {"accuracy": {"count": 1, "mean": -1}}})
        after, reconsidered = choose(learned, options, "d2")
        self.assertEqual(reconsidered["action"], "review")
        self.assertEqual(reconsidered["experience_counts"], {"rush": {"accuracy": 1}})
        self.assertAlmostEqual(reconsidered["scores"]["rush"], .075)
        self.assertEqual((after["version"], after["decision_count"], after["reflection_count"]),
                         (4, 2, 1))
        self.assertEqual(chosen_state["last_reflection"], None)

    def test_learning_accumulates_only_observed_dimensions_and_the_selected_action(self):
        state, _ = form()
        state, first = choose(state, [option("rush", speed=.5)])
        state, _ = reflect(state, first, {"accuracy": -.5})
        prior_snapshot = copy.deepcopy(state)
        state, second = choose(state, [option("rush", accuracy=.5)], "d2")
        self.assertEqual(second["predicted"], {"accuracy": 0, "speed": 0})
        state, _ = reflect(state, second, {"accuracy": 1, "speed": -.25}, "lesson2")
        self.assertEqual(state["experiences"]["rush"],
                         {"accuracy": {"count": 2, "mean": .25}, "speed": {"count": 1, "mean": -.25}})
        self.assertEqual(prior_snapshot["experiences"]["rush"], {"accuracy": {"count": 1, "mean": -.5}})
        _, third = choose(state, [option("rush", accuracy=1)], "d3")
        self.assertEqual(third["predicted"], {"accuracy": .5, "speed": -.125})
        self.assertEqual(third["experience_counts"], {"rush": {"accuracy": 2, "speed": 1}})

    def test_reflection_uses_priorities_and_forecast_of_its_original_decision(self):
        state, _ = form()
        state, decision = choose(state, [option("review", accuracy=.5)])
        state, _ = reorient(state, priorities={"speed": 1, "cost": .5})
        with self.assertRaisesRegex(ValueError, "unknown priority"):
            reflect(state, decision, {"cost": 1})
        state, lesson = reflect(state, decision, {"accuracy": -1})
        self.assertEqual(lesson["expected"], {"accuracy": .5})
        self.assertEqual(state["priorities"], {"speed": 2 / 3, "cost": 1 / 3})
        self.assertEqual(state["self_id"], decision["self_id"])
        state, _ = reorient(state, priorities={"accuracy": 1})
        _, next_decision = choose(state, [option("review", accuracy=.5)], "d2")
        self.assertEqual(next_decision["scores"], {"review": -.25})

    def test_missing_history_wrong_self_and_nondecision_cannot_supply_a_receipt(self):
        state, profile = form()
        command = dict(op="reflect", event_id="lesson", decision_id="d1",
                       outcomes={"accuracy": 1}, note="Verified")
        other, _ = form()
        _, other_decision = choose(other, [option("review", accuracy=1)])
        _, mismatch = choose(state, [option("review", accuracy=1)], "d2")
        for receipt in (None, profile, other_decision, mismatch):
            with self.subTest(receipt=receipt), self.assertRaises(InvalidTransitionError):
                transition(state, command, receipt)

    def test_numerical_and_input_validation(self):
        state, _ = form()
        _, receipt = choose(state, [option("check", speed=1)])
        for bad in (float("nan"), float("inf"), -float("inf"), True, "1", None, 10**800):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                form(priorities={"speed": bad})
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                choose(state, [option("check", speed=bad)])
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reflect(state, receipt, {"speed": bad})
        for bad in ({}, {"speed": 0}, {"accuracy": -1}, {" accuracy": 1}):
            with self.subTest(priorities=bad), self.assertRaises(ValueError):
                form(priorities=bad)
        for options in ([], [{}], [option("none")], [option("check", unknown=0)],
                        [option("check", speed=1.1)], [option("check", accuracy=-1.1)],
                        [option("check", accuracy=.1), option("check", speed=-1)]):
            with self.subTest(options=options), self.assertRaises(ValueError):
                choose(state, options)
        for outcomes in ({}, {"typo": 1}, {"accuracy": -.2, "speed": 1.01}):
            with self.subTest(outcomes=outcomes), self.assertRaises(ValueError):
                reflect(state, receipt, outcomes)
        with self.assertRaises(ValueError):
            form(name="  ")
        with self.assertRaises(ValueError):
            reorient(state, expected_version=True)
        with self.assertRaises(ValueError):
            reorient(state, reason=" ")
        with self.assertRaises(InvalidTransitionError):
            choose(None, [option("check", speed=1)])

    def test_large_positive_weights_survive_normalization(self):
        largest = sys.float_info.max
        _, profile = form(priorities={"a": largest, "b": largest})
        self.assertEqual(profile["priorities"], {"a": .5, "b": .5})
        with self.assertRaisesRegex(ValueError, "weight ratio"):
            form(priorities={"a": largest, "b": sys.float_info.min})

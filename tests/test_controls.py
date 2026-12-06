import unittest

from rid_v2.controls import DirectionController
from rid_v2.model import Agent


class TestDirectionController(unittest.TestCase):
    def test_initial_policy_matches_fixed_prior_including_saturation(self):
        for prior in (-1.0, 0.0, 0.5):
            policy = DirectionController(target=1.5, prior_gain=prior)
            shadow = Agent(target=1.5, prior_gain=prior)
            for state in (-4.0, 1.4, 1.5, 1.8, 10.0):
                self.assertEqual(policy.act(state), shadow.act(state, feedback=False))

    def test_recovers_under_reversed_and_restored_actuator(self):
        policy = DirectionController(prior_gain=0.5)
        for actuator_gain in (-0.5, 0.5):
            state = 1.5
            for _ in range(12):
                action = policy.act(state)
                after = state + actuator_gain * action
                policy.observe(state, action, after)
                state = after
            self.assertEqual(state, 0.0)
            self.assertEqual(policy.direction, 1.0 if actuator_gain > 0 else -1.0)

    def test_worsening_must_be_consecutive_and_informative(self):
        policy = DirectionController()
        for ambiguous in (
            (1.0, -1.0, -1.5),  # Overshoot.
            (1.0, -0.01, 2.0),  # Weak applied action.
            (1.0, -1.0, 1.02),  # Small change.
            (1.0, 1.0, 1.5),    # Non-corrective applied action.
            (1.0, -1.0, 0.5),   # Improvement.
        ):
            policy.observe(1.0, -1.0, 1.5)
            policy.observe(*ambiguous)
            self.assertEqual(policy.direction, 1.0)
        policy.observe(1.0, -1.0, 1.5)
        self.assertEqual(policy.direction, 1.0)
        policy.observe(1.5, -1.0, 2.0)
        self.assertEqual(policy.direction, -1.0)

    def test_invalid_transition_preserves_pending_evidence(self):
        policy = DirectionController()
        policy.observe(1.0, -1.0, 1.5)
        with self.assertRaises(ValueError):
            policy.observe(1.5, -2.0, 2.5)
        policy.observe(1.5, -1.0, 2.0)
        self.assertEqual(policy.direction, -1.0)

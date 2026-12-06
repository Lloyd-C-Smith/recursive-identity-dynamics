import unittest

from rid_v2.model import Agent


class TestAgent(unittest.TestCase):
    def test_prediction_is_scored_before_learning(self):
        agent = Agent(prior_gain=0.5)
        sample = agent.observe(before=2.0, action=-0.5, after=1.25, external_change=-0.25)
        self.assertEqual(sample.passive_prediction, 1.75)
        self.assertEqual(sample.prediction, 1.5)
        self.assertEqual(sample.error, -0.25)
        self.assertGreater(agent.gain, 0.5)
        self.assertLess(agent.gain, 1.0)

    def test_gain_learning_ignores_accounted_external_change(self):
        agent = Agent(prior_gain=0.5)
        for step in range(80):
            action = 0.5 if step % 2 else -0.5
            external = 1.5 if step % 2 else -0.25
            agent.observe(3.0, action, 3.0 - 0.75 * action + external, external_change=external)
        self.assertAlmostEqual(agent.gain, -0.75, places=6)
        self.assertEqual(agent.invariant, "self")
        self.assertGreater(agent.coherence, 0.99)

    def test_commitment_releases_and_recovers_without_reset(self):
        agent = Agent(prior_gain=1.0)
        for _ in range(20):
            agent.observe(0.0, 0.75, 0.75)
        self.assertTrue(agent.committed)
        for _ in range(30):
            agent.observe(0.0, 0.0, 0.0)
        self.assertIsNone(agent.invariant)
        self.assertEqual(agent.gain, 1.0)
        self.assertGreater(agent.coherence, 0.99)
        for _ in range(20):
            agent.observe(0.0, 0.75, 0.75)
        self.assertEqual(agent.invariant, "self")

    def test_passive_accuracy_is_insufficient_for_self_evidence(self):
        agent = Agent(prior_gain=0.0)
        for _ in range(100):
            reading = agent.observe(3.0, 1.0, 4.0, external_change=1.0)
        self.assertGreater(reading.coherence, 0.99)
        self.assertLess(reading.strength, 0.01)
        self.assertFalse(reading.committed)

    def test_reversal_can_displace_and_rebuild_identity_under_active_control(self):
        agent = Agent(prior_gain=1.0, learning_rate=0.05)
        for _ in range(50):
            agent.observe(0.0, 1.0, 1.0)
        self.assertTrue(agent.committed)
        # The same motor command now moves the plant in the opposite direction.
        for _ in range(15):
            agent.observe(0.0, 1.0, -1.0)
        self.assertIsNone(agent.invariant)
        for _ in range(100):
            agent.observe(0.0, 1.0, -1.0)
        self.assertEqual(agent.invariant, "self")
        self.assertAlmostEqual(agent.gain, -1.0, delta=0.01)

    def test_learned_gain_changes_action_and_independent_target_error(self):
        agent = Agent(target=2.0, prior_gain=0.5)
        for _ in range(60):
            agent.observe(1.0, 0.5, 0.5)
        before = 1.75
        learned = agent.act(before)
        prior = agent.act(before, feedback=False)
        # Independent plant with actuator gain -1.
        self.assertLess(abs(before - learned - agent.target), 0.00001)
        self.assertGreater(abs(before - prior - agent.target), abs(before - agent.target))

    def test_memory_intervention_changes_only_learned_readout(self):
        agent = Agent(prior_gain=0.5)
        prior_action = agent.act(0.25, feedback=False)
        agent.perturb_memory(-1.0)
        self.assertEqual(agent.act(0.25), 0.25)
        self.assertEqual(agent.act(0.25, feedback=False), prior_action)
        self.assertEqual(agent.strength, 0.2)
        self.assertFalse(agent.committed)
        agent.perturb_memory(0.0)
        self.assertEqual(abs(agent.act(0.25)), 1.0)

    def test_invalid_transition_is_rejected_before_state_changes(self):
        agent = Agent()
        for action, after in ((1.5, 1.0), (0.5, float("nan"))):
            with self.assertRaises(ValueError):
                agent.observe(0.0, action, after)
        self.assertEqual(agent.gain, agent.prior_gain)
        self.assertEqual(agent.strength, 0.2)
        with self.assertRaises(ValueError):
            Agent(learning_rate=1.2)


if __name__ == "__main__":
    unittest.main()

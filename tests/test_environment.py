import random
import unittest

from rid_v2.environment import World, make_schedule
from rid_v2.model import Agent


class TestWorld(unittest.TestCase):
    def test_independent_controller_selects_actions_while_agent_learns(self):
        class FixedPolicy:
            def __init__(self):
                self.decision_states = []
                self.observations = []

            def act(self, state):
                self.decision_states.append(state)
                return 0.5

            def observe(self, before, action, after):
                self.observations.append((before, action, after))

        world = World([-1.0], initial_states=[1.0])
        agent = Agent(prior_gain=1.0)
        policy = FixedPolicy()
        self.assertLess(agent.act(1.0), 0.0)
        row = world.step([agent], [0.0], controllers=[policy])
        self.assertEqual(row.actions, (0.5,))
        self.assertEqual(row.after, (0.5,))
        self.assertEqual(row.predictions, (1.5,))
        self.assertEqual(row.observations[0].error, -1.0)
        self.assertLess(agent.gain, agent.prior_gain)
        self.assertEqual(policy.decision_states, [1.0])
        self.assertEqual(policy.observations, [(1.0, 0.5, 0.5)])

    def test_invalid_controller_assignment_is_rejected_before_transition(self):
        world = World([1.0, 1.0])
        agents = [Agent(), Agent()]
        control = Agent()
        for controls in ([control], [control, control], [control, agents[0]]):
            with self.assertRaises(ValueError):
                world.step(agents, [0.0, 0.0], controllers=controls)
        self.assertEqual(world.states, (0.0, 0.0))
        self.assertEqual([a.strength for a in agents], [0.2, 0.2])

    def test_schedule_is_repeatable_and_uses_private_random_generator(self):
        global_state = random.getstate()
        draws = make_schedule(42, 32, 2)
        self.assertEqual(draws, make_schedule(42, 32, 2))
        self.assertNotEqual(draws, make_schedule(43, 32, 2))
        self.assertEqual(random.getstate(), global_state)
        self.assertTrue(all(len(row) == 2 for row in draws))
        self.assertTrue(all(abs(x) <= 0.12 for row in draws for x in row))

    def test_probe_schedule_can_be_replayed_exactly(self):
        schedule = make_schedule(321, 80, 3)
        def run():
            world = World([1.0, -0.65, 0.8], coupling=0.12)
            agents = [Agent() for _ in world.states]
            return [world.step(agents, row) for row in schedule]

        self.assertEqual(run(), run())

    def test_simultaneous_coupling_and_forecasts_are_distinct(self):
        agents = [Agent(prior_gain=1.0), Agent(prior_gain=1.0)]
        world = World([1.0, 1.0], initial_states=[0.5, -0.25], coupling=0.5)
        row = world.step(agents, [0.125, 0.0])
        self.assertEqual(row.actions, (-0.5, 0.25))
        self.assertEqual(row.peer_actions, (0.25, -0.5))
        # Neither the partner's first move nor the forcing is known in advance.
        self.assertEqual(row.predicted_peer_actions, (0.0, 0.0))
        self.assertEqual(row.predictions, (0.0, 0.0))
        self.assertEqual(row.after, (0.25, -0.25))
        self.assertEqual(row.in_band, (True, True))
        self.assertEqual(row.mean_abs_error, 0.25)
        # After the step, the first agent can attribute only the forcing to
        # unexplained change after accounting for its peer's observed action.
        self.assertEqual(row.observations[0].error, 0.125)

    def test_peer_model_changes_later_decisions_under_same_disturbances(self):
        def paired(model_peers):
            world = World(
                [1.0, 1.0], initial_states=[0.5, 0.5],
                coupling=0.3, model_peers=model_peers,
            )
            agents = [Agent(prior_gain=1.0), Agent(prior_gain=1.0)]
            return [world.step(agents, (0.0, 0.0)) for _ in range(2)]

        active = paired(True)
        disabled = paired(False)
        self.assertEqual(active[0], disabled[0])
        self.assertEqual(active[1].before, disabled[1].before)
        self.assertGreater(active[1].predicted_peer_actions[0], 0.0)
        self.assertEqual(disabled[1].predicted_peer_actions, (0.0, 0.0))
        self.assertNotEqual(active[1].actions, disabled[1].actions)
        self.assertNotEqual(active[1].after, disabled[1].after)

    def test_target_measurement_and_gain_intervention_do_not_read_commitment(self):
        world = World([1.0], initial_states=[2.0], target_band=0.01)
        agent = Agent(target=1.5, prior_gain=1.0)
        row = world.step([agent], [0.0])
        self.assertFalse(agent.committed)
        self.assertEqual(row.mean_abs_error, 0.0)
        self.assertEqual(row.in_band, (True,))
        world.displace([0.5])
        world.set_gains([-1.0])
        altered = world.step([agent], [0.0])
        self.assertEqual(altered.before, (2.0,))
        self.assertEqual(altered.after, (2.5,))
        self.assertEqual(altered.in_band, (False,))
        self.assertEqual(altered.mean_abs_error, 1.0)

    def test_rejected_inputs_preserve_world_and_agents(self):
        world = World([1.0, 2.0])
        with self.assertRaises(ValueError):
            world.displace([1.0])
        with self.assertRaises(ValueError):
            world.set_gains([0.5, float("inf")])
        self.assertEqual(world.gains, (1.0, 2.0))
        agents = [Agent(), Agent()]
        with self.assertRaises(ValueError):
            world.step(agents, [0.0, float("nan")])
        self.assertEqual(world.states, (0.0, 0.0))
        self.assertEqual([a.strength for a in agents], [0.2, 0.2])


if __name__ == "__main__":
    unittest.main()

"""C56 field checks against the countercurrent gas and an independent reduction."""

import unittest
from collections import Counter
from itertools import product

from rid_identity import countercurrent as gas
from rid_identity.reconstruction import prepare_field, run_field


DOWN = ((1, -1),) * 4
UP = ((1, 1),) * 3 + ((1, -1),)
PACKETS = ((-1, 1, 1, -1, -1),) * 3


def inventory(state):
    return gas.counts(state), Counter(track for x, y, track in state)


class ReconstructionTests(unittest.TestCase):
    def test_same_stock_for_five_preparations(self):
        pairs, probes = DOWN * 8, (PACKETS[0],) * 8
        state = prepare_field(1, pairs, probes)
        self.assertEqual((len(state), len(gas.counts(state))), (2630, 2579))
        self.assertEqual(set(state), set(state.values()))
        for policy in ("retain", "invert", "reflex", "older", "newer"):
            other = prepare_field(1, UP * 8, probes, policy=policy)
            self.assertEqual(inventory(state), inventory(other))

    def test_all_index_and_pair_inputs(self):
        for i, q, r in product(range(4), gas.S, gas.S):
            with self.subTest(index=i, q=q, r=r):
                newer = min(3, max(0, i + q * r)) < 2
                # Here the two records disagree and the challenge favours newer.
                self.assertEqual(run_field(i, [(q, r)], PACKETS[:1]), ((newer, newer),))

    def test_controls_and_disturbance(self):
        probes = (PACKETS[0], (1, -1, 1, 1, 1), (1, 1, 1, -1, 1))
        for policy in ("retain", "reflex", "invert", "older", "newer"):
            # The forced disturbance spends stock regardless of the first
            # result. An opposed challenge then prevents the next inward front.
            newer = policy in ("reflex", "invert", "newer")
            self.assertEqual(
                run_field(1, UP, probes, policy=policy),
                ((newer, newer), (True, False), (False, True)),
            )

    def test_physical_transfer_and_failed_coupling(self):
        self.assertEqual(UP[-1], DOWN[-1])
        successes = run_field(1, DOWN, PACKETS)
        failures = run_field(1, UP, PACKETS)
        self.assertEqual(successes, ((True, True),) * 3)
        self.assertEqual(failures, ((False, False),) * 3)
        self.assertEqual(run_field(1, UP, PACKETS, donor=DOWN), successes)
        self.assertEqual(run_field(1, DOWN, PACKETS, donor=UP), failures)
        for pairs in (UP, DOWN):
            self.assertEqual(run_field(1, pairs, PACKETS, mirror=False), failures)

    def test_fresh_sign_changes_subsequent_access(self):
        reversed_first = ((-1, 1, 1, -1, 1),) + PACKETS[1:]
        original = prepare_field(1, DOWN, PACKETS)
        altered = prepare_field(1, DOWN, reversed_first)
        self.assertEqual(inventory(original), inventory(altered))
        self.assertEqual(run_field(1, DOWN, reversed_first),
                         ((True, True), (False, False), (False, False)))

    def test_probe_intervention_agrees_with_full_replay(self):
        # A whole-run change to the first sign preserves earlier movement.
        for pair in ((1, 1), (1, -1)):
            forward = prepare_field(1, [pair], PACKETS[:1])
            reverse = prepare_field(1, [pair], [(-1, 1, 1, -1, 1)])
            for _ in range(1 + 44 + 100 + 20):
                forward, reverse = gas.step(forward), gas.step(reverse)
                self.assertEqual(gas.counts(forward), gas.counts(reverse))
            changed = gas.counts(gas.step(forward)) != gas.counts(gas.step(reverse))
            self.assertEqual(changed, run_field(1, [pair], PACKETS[:1])[0].responds)

    def test_input_validation(self):
        for bad_index in (-1, 4, True):
            with self.assertRaises(ValueError):
                prepare_field(bad_index, DOWN, PACKETS)
        for bad in ([], [(1, 0)], [(False, 1)], [(1, 1, 1)]):
            with self.assertRaises(ValueError):
                prepare_field(1, bad, PACKETS)
        for bad in ([], [(1, 1, 1, 1, 1)], [(1, -1, 1, -1, 0)]):
            with self.assertRaises(ValueError):
                prepare_field(1, DOWN, bad)
        with self.assertRaises(ValueError):
            run_field(1, DOWN, PACKETS, donor=UP[:-1])
        with self.assertRaises(ValueError):
            prepare_field(1, DOWN, PACKETS, policy="other")


if __name__ == "__main__":
    unittest.main()

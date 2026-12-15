"""Independent checks of C48 encounter mechanics and causal comparisons."""

from hashlib import sha256
from itertools import product
import json
from random import Random
import unittest

from examples import material_turnover_lab as lab
from rid_identity import countercurrent as gas


class CountercurrentTests(unittest.TestCase):
    def test_original_law(self):
        # Computed from C48/main/gas.py, including track velocities, charges,
        # spectators, tracer matching and inverse reactions. Independent of
        # dictionary iteration order and of the source code's formatting.
        entries = sorted(
            (sorted(ports), kind, pairs)
            for ports, (kind, pairs) in gas.TABLE.items()
        )
        raw = json.dumps((dict(gas.V), entries), sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(raw.encode("ascii")).hexdigest(),
                         "0f502db12f064495a21560f3a169f5e47a9e0a2ce03bdc67afd2cbc5c117f2da")
        self.assertEqual((len(gas.V), len(gas.TABLE)), (34, 424))

    def test_involution_population_charge_and_tag_velocity(self):
        for ports in gas.TABLE:
            origin = {(0, 0, k): k for k in ports}
            after = gas.collide(origin)
            self.assertNotEqual(origin, after)
            self.assertEqual(gas.collide(after), origin)
            self.assertEqual(gas.inverse(gas.step(origin)), origin)
            self.assertEqual(set(after.values()), ports)
            self.assertEqual(gas.tallies(origin), gas.tallies(after))
            for (_, _, k), previous in after.items():
                self.assertEqual(gas.V[k][1], gas.V[previous][1])

    def test_contact_map_over_signed_inputs(self):
        for a, b, c in product(gas.S, repeat=3):
            state = gas.stock(range(-2, 3), range(-4, 5), {(0, 0): c},
                              seed=((0, 0, a), (0, 0, b)))
            events = []
            first = gas.stream(gas.collide(state, events))
            self.assertEqual(len(events), 1)
            x, y, kind, participants = events[0]
            self.assertEqual((x, y, kind), (0, 0, "two" if a == b else "three"))
            self.assertEqual((0, 0, gas.K) in participants, a != b)
            self.assertNotIn((0, 0, gas.U), participants)
            self.assertGreater(gas.counts(first)[c, -1], gas.counts(first)[-c, -1])
            second = gas.step(first)
            self.assertEqual(second[c, 0, gas.A[b]], (c, -2, gas.U))
            self.assertEqual(second[c, 0, gas.B[c]], (0, -2, gas.U))
            arbitrary_labels = {key: [] for key in state}
            self.assertEqual(gas.step(arbitrary_labels).keys(), first.keys())

    def test_unlisted_configuration_is_fixed(self):
        state = gas.stock([0], [0])
        self.assertNotEqual(gas.collide(state), state)
        state[0, 0, gas.Z] = "extra"
        events = []
        self.assertEqual(gas.collide(state, events), state)
        self.assertEqual(events, [])

    def test_periodic_inverse(self):
        rng = Random(48)
        for shape in ((1, 1), (3, 5), (7, 2)):
            sites = tuple(product(range(shape[0]), range(shape[1])))
            for _ in range(16):
                state = {
                    (x, y, k): (x, y, k)
                    for x, y in sites
                    for k in rng.choice(tuple(gas.TABLE))
                }
                future = gas.step(state, shape)
                self.assertEqual(gas.tallies(future), gas.tallies(state))
                self.assertEqual(gas.inverse(future, shape), state)
                self.assertEqual(gas.step(gas.inverse(state, shape), shape), state)

    def test_reject_silent_aliasing_and_invalid_inputs(self):
        state = {(0, 0, gas.K): 0, (2, 0, gas.K): 1}
        for shape in ((2, 2), (0, 2), (3.5, 4), (True, 2)):
            with self.assertRaises(ValueError):
                gas.step(state, shape)
        with self.assertRaises(ValueError):
            gas.stock([0], [0], {(0, 0): 0})
        with self.assertRaises(ValueError):
            gas.collide({(0, 0, "?"): 7})
        with self.assertRaises(ValueError):
            gas.stream(state, 0)

    def test_role_exchange(self):
        start = gas.stock([0, 1], [0], seed=((0, 0, 1), (1, 0, -1)))
        edited = gas.mode_exchange(start, [(0, 0)])
        self.assertIn((0, 0, gas.B[1]), edited)
        self.assertIn((1, 0, gas.B[-1]), edited)
        self.assertEqual(gas.mode_exchange(edited, [(0, 0)]), start)
        self.assertEqual(gas.counts(start), gas.counts(edited))
        self.assertEqual(gas.tallies(start), gas.tallies(edited))

    def test_matched_charge_transfer(self):
        future = dict.fromkeys(lab.FUTURE, -1)
        before = [lab.prepare(s, future, True, balance=True) for s in gas.S]
        after = lab.exchange_charge(*before)
        for first, second in zip(before, after):
            self.assertEqual(gas.counts(first), gas.counts(second))
            self.assertNotEqual(gas.tallies(first)[2], gas.tallies(second)[2])
            self.assertEqual(set(first.values()), set(second.values()))
        self.assertEqual(sum(gas.tallies(s)[2] for s in before),
                         sum(gas.tallies(s)[2] for s in after))

    def test_all_64_matched_futures(self):
        self.assertEqual(lab.run(), {
            "stock": (8, 8),
            "inert": (8, 1),
            "balanced inert": (8, 1),
            "balanced inert, A swapped": (1, 8),
        })


if __name__ == "__main__":
    unittest.main()

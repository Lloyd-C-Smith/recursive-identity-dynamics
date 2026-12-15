import unittest
from itertools import permutations, product

from examples.historical_access_lab import bond_census, compare_routes, diagnostics, receiver_trace
from rid_identity.transport import Transport


class TransportTests(unittest.TestCase):
    def test_canonical_addresses_and_validation(self):
        ring = Transport("01234567", period=4)
        self.assertEqual(ring.slot(-1, "R"), (3, "R"))
        self.assertEqual(ring.state([(-1, "R")]), {(3, "R")})
        with self.assertRaises(ValueError):
            ring.state([(-1, "R"), (3, "R")])
        with self.assertRaises(ValueError):
            ring.state([(0, "X")])
        with self.assertRaises(ValueError):
            ring.trace(frozenset(), -1)
        for bad in ("", "01234566", "10234567"):
            with self.assertRaises(ValueError):
                Transport(bad)
        for period in (True, 2, 3.0):
            with self.assertRaises(ValueError):
                Transport("01234567", period)

    def test_periodic_seam_and_empty_line(self):
        for period, destination in ((None, -1), (4, 3)):
            world = Transport("01234567", period)
            state = world.state([(0, "L"), (0, "S"), (0, "R")])
            later = world.step(state)
            self.assertEqual(later, {(destination, "L"), (0, "S"), (1, "R")})
            self.assertEqual(world.inverse(later), state)
            self.assertEqual(world.trace(state, 1), (state, later))
            self.assertEqual(world.step(frozenset()), frozenset())

    def test_every_local_conservative_permutation(self):
        for singles, doubles in product(permutations("124"), permutations("356")):
            a, b, c = singles
            d, e, f = doubles
            world = Transport(f"0{a}{b}{d}{c}{e}{f}7")
            for index in range(8):
                state = world.state((0, ch) for j, ch in enumerate("SLR") if index & (1 << j))
                after = world.step(state)
                self.assertEqual(len(after), len(state))
                self.assertEqual(world.inverse(after), state)
                self.assertEqual(world.step(world.inverse(state)), state)

    def test_balanced_flip_respects_deadline(self):
        ring = Transport("02164357", 8)
        state = ring.state([(-3, "L"), (0, "S")])
        flipped = ring.balanced_flip(state, (0, "R"), receiver=0, ticks=2)
        self.assertEqual(state ^ flipped, {(5, "L"), (0, "R")})
        self.assertEqual(len(state), len(flipped))
        with self.assertRaises(ValueError):
            ring.balanced_flip(state, (0, "R"), receiver=0, ticks=3)

    def test_reciprocal_roles_and_no_unique_bond(self):
        for rule, context in (("02164537", (0, 0, 1, 1)), ("04231657", (1, 1, 0, 0))):
            result = bond_census(rule)
            self.assertEqual(result["contexts"], {context})
            self.assertEqual(result["transitions"],
                             {(False, False): 3648, (False, True): 192,
                              (True, False): 192, (True, True): 64})
            self.assertEqual(result["losses_after_swap"], 64)
            self.assertEqual(result["silent_pairs"], 64)
            self.assertEqual(len(result["ambiguous"]), 32)
            if rule == "02164537":
                self.assertIn(325, result["ambiguous"])
                self.assertEqual(325 >> 6, 325 & 63)  # the half-turn fixes this state
        self.assertFalse(Transport("01234567").reciprocal_contexts())

    def test_c42_all_inputs_and_early_edits(self):
        self.assertEqual(compare_routes(), {
            "matching_traces": 128, "separated_by_challenge": {"L": 16, "R": 16},
        })
        # The same receiver trace masks the change in which vacancy enables D.
        word = (1, 0, 0, 0, 1)
        self.assertEqual(receiver_trace(word), receiver_trace(word, bypass=True))
        self.assertEqual(receiver_trace(word, challenge="L")[26], (1, 1, 0))
        self.assertEqual(receiver_trace(word, challenge="L", bypass=True)[26], (0, 1, 0))

    def test_c43_diagnostic_windows(self):
        self.assertEqual(diagnostics(), {
            "ring_first_differences": (87, 94, 96, 97, 91, 97, 96, 94),
            "line_separated_at_28": 4,
        })


if __name__ == "__main__":
    unittest.main()

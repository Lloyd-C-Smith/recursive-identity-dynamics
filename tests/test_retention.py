"""Cross-check calculated rates, projected contact laws and null interventions."""

import unittest
from fractions import Fraction
from itertools import product

from examples.retention_lab import run
from rid_identity.retention import (
    AgeState, _advance, delayed_reception, donor_access, independent_clock_bound,
    lag_profile, matched_retention, reception_witness,
)


SIGNS = (-1, 1)
PAIRS = tuple(product(SIGNS, repeat=2))
CONTACTS = tuple(product(SIGNS, repeat=3))


def passages(start, word):
    state = start
    for contact in word:
        state, hit = state.receive(*contact)
        yield hit


class RetentionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = run()

    def test_matched_interventions(self):
        rates = self.results["holds"]
        self.assertEqual(rates["intact"], (Fraction(11, 16), Fraction(9, 16)))
        self.assertEqual(rates["invert"], rates["intact"][::-1])
        for control in ("erase", "scramble"):
            self.assertEqual(rates[control], (Fraction(5, 8),) * 2)
        self.assertTrue(all(sum(v) == Fraction(5, 4) for v in rates.values()))

    def test_effect_arrives_after_the_launch(self):
        # Fixed medium, full writes. A direct reflex can exploit the
        # first return one launch earlier than the stored pair can.
        half = Fraction(1, 2)
        self.assertEqual(delayed_reception(4, switch=0), (half, half, half, Fraction(9, 16)))
        self.assertEqual(delayed_reception(3, switch=0, reflex=True),
                         (half, half, Fraction(3, 4)))
        self.assertEqual(delayed_reception(24, switch=half), (half,) * 24)
        rates = self.results["delayed"]
        self.assertEqual(rates["no writes"], half)
        self.assertAlmostEqual(float(rates["every write"]), .52970837, places=8)
        self.assertAlmostEqual(float(rates["half writes"]), .53324826, places=8)
        self.assertAlmostEqual(float(rates["synchronous reflex"]), .67296787, places=8)

    def test_clock_and_transfer_comparisons(self):
        ages = self.results["ages"]
        self.assertEqual(ages["feedback"], Fraction(220620601085886321324715749032487339635,
                                                    340282366920938463463374607431768211456))
        self.assertEqual(ages["independent clock upper bound"], Fraction(2718442979, 2**32))
        self.assertLess(ages["always older"], ages["always newer"])
        self.assertLess(ages["always newer"], ages["independent clock upper bound"])
        self.assertGreater(ages["feedback"], ages["independent clock upper bound"])
        transfer = self.results["transfer"]
        self.assertEqual(transfer["matched route frequency"], Fraction(19, 32))
        self.assertAlmostEqual(float(transfer["same source class"]), .62602166, places=8)
        self.assertLess(transfer["opposite source class"], transfer["matched route frequency"])

    def test_unpredictable_medium(self):
        half = Fraction(1, 2)
        for lag in (3, 4):
            self.assertEqual(lag_profile(lag, 10, error=half).reception, (half,) * 10)
        self.assertEqual(independent_clock_bound(10, error=half), half)
        self.assertEqual(donor_access(0, 1, error=half), half)

    def test_every_sign_update_agrees_with_projection(self):
        for q in product(PAIRS, repeat=4):
            for route in PAIRS:
                state = AgeState(q, route)
                for medium, payload, impulse in CONTACTS:
                    after, admitted = state.receive(medium, payload, impulse)
                    x, y = q[0 if route[0] == route[1] else 1]
                    self.assertEqual(admitted, x * y == medium)
                    self.assertEqual(after.products,
                                     _advance(state.products, medium, payload * impulse))
        self.assertEqual(self.results["payload"], (2048, 2048, 0))

    def test_a_blocked_payload_can_change_passage(self):
        state = AgeState(((1, 1), (1, -1), (1, 1), (1, 1)), (1, 1))
        a, first = state.receive(-1, 1, 1)
        b, second = state.receive(-1, -1, 1)
        self.assertFalse(first or second)
        word = reception_witness(a, b)
        self.assertEqual(len(word), 1)
        self.assertNotEqual(list(passages(a, word)), list(passages(b, word)))

    def test_silence_can_end(self):
        a = AgeState(((-1, 1),) * 4, (-1, 1))
        b = AgeState(a.records, (1, 1))
        witness = reception_witness(a, b)
        self.assertEqual(len(witness), 4)
        self.assertNotEqual(list(passages(a, witness)), list(passages(b, witness)))
        for word in product(CONTACTS, repeat=3):
            self.assertEqual(list(passages(a, word)), list(passages(b, word)))

    def test_validation(self):
        for bad in (True, 0, -1, 2.5):
            with self.assertRaises(ValueError):
                delayed_reception(bad)
            with self.assertRaises(ValueError):
                lag_profile(bad)
        for bad in (-1, 2, Fraction(3, 2), True, .25):
            with self.assertRaises(ValueError):
                independent_clock_bound(error=bad)
        with self.assertRaises(ValueError):
            lag_profile(3, fixed_age=1)
        with self.assertRaises(ValueError):
            AgeState(((1, 1),) * 4, (1, 0))
        with self.assertRaises(ValueError):
            matched_retention("other")


if __name__ == "__main__":
    unittest.main()

"""Material access under the C53–C55 cuts, including passive defeats."""

from collections import Counter
from fractions import Fraction
from itertools import combinations, product
import unittest

from examples.reconstruction_competition_lab import (
    _arm_field, depth_comparison, placement_census,
)
from rid_identity import countercurrent as gas
from rid_identity.competition import (
    PASSIVE, REGENERATING, common_depth, competing_field, competing_trials,
    coordinated_access, passive_limits, restoration_counts,
)


class SupplyTests(unittest.TestCase):
    def test_only_first_available_depth_matters(self):
        self.assertEqual(common_depth([5, 3], [3]), 3)
        self.assertIsNone(common_depth([1, 3], [3]))
        self.assertIsNone(common_depth([], []))
        self.assertEqual(depth_comparison(), (Fraction(31, 32), Fraction(341, 1024), 0))
        with self.assertRaises(ValueError):
            common_depth([0], [1])

    def test_c54_bias_reverses_the_effect(self):
        self.assertEqual(coordinated_access(), Fraction(9, 16))
        for side, middle in product((Fraction(i, 4) for i in range(5)), repeat=2):
            half = Fraction(1, 2)
            self.assertEqual(coordinated_access(side, middle), half + (side-half)*(middle-half))
        with self.assertRaises(ValueError):
            coordinated_access(Fraction(5, 4))

    def test_c54_early_and_late_motion_on_matched_fields(self):
        # Flip only the selected probe and its remote compensators.
        for order, tick, index in [((0, 1, 2, 3, 4, 5), 4, 8),
                                   ((1, 2, 5, 0, 3, 4), 10, 9)]:
            word = (1,) * 10
            other = word[:index] + (-1,) + word[index+1:]
            a, b = _arm_field(word, order), _arm_field(other, order)
            for _ in range(-4, tick):
                a, b = gas.step(a), gas.step(b)
                self.assertEqual(gas.counts(a), gas.counts(b))
            self.assertNotEqual(gas.counts(gas.step(a)), gas.counts(gas.step(b)))


class CompetitionTests(unittest.TestCase):
    def test_budget_and_inverse(self):
        def inventory(state):
            return gas.counts(state), Counter(k for _, _, k in state)

        baseline = competing_field((1,) * 7)
        self.assertEqual(len(baseline), 39)
        for slots in combinations(range(8), 3):
            state = competing_field((-1,) * 7, slots)
            self.assertEqual(inventory(state), inventory(baseline))
            for _ in range(6):
                step = gas.step(state)
                self.assertEqual(gas.inverse(step), state)
                state = step

    def test_matched_access_and_competing_use(self):
        active = competing_trials()
        self.assertEqual(len(active), 128)
        for trial in active:
            self.assertTrue(trial.regenerated)
            c = trial.word[1]
            d = trial.word[2 + int(c == 1)]
            expected = [-1, 0, None, None, None, None, None]
            expected[2 + int(c == 1)] = 2
            expected[5 + (c+d)//2] = 4
            self.assertEqual(trial.first_changes, tuple(expected))
        for control in ("displace_residue", "exchange_supply"):
            for old, changed in zip(active, competing_trials(control=control), strict=True):
                self.assertEqual(old.word, changed.word)
                self.assertEqual(old.first_changes[:4], changed.first_changes[:4])
                # Displacement still makes U, but on the wrong side.
                c = old.word[1]
                self.assertEqual(old.conversions, ((2, c, -2),))
                side = -c if control == "displace_residue" else c
                self.assertEqual(changed.conversions, ((2, side, -2),))
                self.assertEqual(changed.rows, {-1, 1, 3})
        for trial in competing_trials(PASSIVE):
            self.assertFalse(trial.regenerated)
            self.assertEqual(len(trial.rows) == 4, trial.word[:2] != (-1, 1))
        for trial in competing_trials(PASSIVE, control="disable_neighbour"):
            self.assertEqual(trial.rows, {1, 3, 5})
            self.assertFalse(trial.regenerated)

    def test_all_placements_include_failures(self):
        census = placement_census()
        self.assertEqual(len(census), 56)
        self.assertEqual({p for p, (score, _) in census.items() if score == 128},
                         {REGENERATING, (1, 2, 4)})
        passive = [score for score, regenerated in census.values() if not regenerated]
        self.assertEqual((len(passive), max(passive)), (30, 96))

    def test_invalid_preparations(self):
        for slots in ((0, 1, 1), (-1, 1, 2), (0, 1), (False, 1, 2)):
            with self.assertRaises(ValueError):
                competing_field((1,) * 7, slots)
        for word in ((1,) * 6, (1,) * 6 + (0,), (True,) * 7):
            with self.assertRaises(ValueError):
                competing_field(word)
        with self.assertRaises(ValueError):
            competing_trials(PASSIVE, control="exchange_supply")
        with self.assertRaises(ValueError):
            competing_trials(control="unknown")

    def test_wider_field_against_enumeration(self):
        for m in (1, 2, 3):
            for hazards in product(gas.S, repeat=m):
                by_repairs = Counter()
                for word in product(gas.S, repeat=4*m):
                    b, repairs = 1, 0
                    for j, side in enumerate(hazards):
                        s, turn, p, back = word[4*j:4*j+4]
                        if turn != -s or back != -p or (s == side and b != 1):
                            break
                        repairs += s == side
                        b = -p
                    else:
                        by_repairs[repairs] += 1
                self.assertEqual(tuple(by_repairs[k] for k in range(m+1)), restoration_counts(m))
        counts = restoration_counts(12)
        self.assertEqual((sum(counts), sum(counts[3:])), (708588, 599020))
        blind, informed = passive_limits(12)
        self.assertEqual((blind, informed), (65536, 1048576))
        self.assertLess(blind, sum(counts))
        self.assertLess(sum(counts), informed)
        self.assertLess(Fraction(sum(counts), 16**12), Fraction(1, 10**8))
        with self.assertRaises(ValueError):
            passive_limits(2)
        with self.assertRaises(ValueError):
            restoration_counts(0)

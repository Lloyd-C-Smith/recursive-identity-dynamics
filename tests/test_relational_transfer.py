"""C49D/C50 exact comparisons in the five-site rotor reduction."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
import unittest

from examples import relational_transfer_lab as lab


class RelationalTransferTests(unittest.TestCase):
    def test_joint_change_without_marginal_change(self):
        result = lab.bridge()
        for edge in lab.HELD_OUT:
            self.assertEqual(result[edge], F(1, 3))
        self.assertEqual(result["joint"], F(1, 54))
        self.assertEqual(result["both updates"], F(3, 8))
        for key in ("omit first", "omit middle", "blind middle"):
            self.assertEqual(result[key], F(1, 3))
        self.assertEqual(result["changed by flip"], F(1, 4))

    def test_sign_blind_rival_has_same_averaged_transition(self):
        # Independent fair coin. Ignore the payload and sometimes hold on a match.
        for x, edge in product(lab.STATES, lab.EXPOSURE):
            rival = Counter()
            for (i, j), coin, kick in product((edge, edge[::-1]), lab.SIGNS, lab.SIGNS):
                stay = x[i] == x[j] and coin == 1
                rival[lab.contact(x, i, j, 0, 0 if stay else kick)] += 1
            self.assertEqual(rival, Counter(lab.outcomes(x, edge)))

    def test_all_future_words(self):
        first, baseline = lab.scores(lab.train(0))
        self.assertEqual((first, baseline[0], baseline[5]), (F(1, 3), F(227, 1728), F(373, 82944)))
        mass = lab.train(20)
        self.assertEqual(sum(mass.values()), 81 * 40**20)
        first, hist = lab.scores(mass)
        self.assertEqual(sum(hist), 1)
        self.assertEqual(first, F(54030841449036138000670403, 157286400000000000000000000))
        self.assertEqual(hist[5], F(342369946395279797588936218337, 34789235097600000000000000000000))
        self.assertGreater(hist[0], baseline[0])
        self.assertAlmostEqual(float(hist[0]), 0.1321458321, places=10)

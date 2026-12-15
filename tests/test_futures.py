"""Exact ensemble results and an independent check from finite regime words."""

import unittest
from fractions import Fraction as Q
from itertools import product

from rid_identity.futures import ReconstructionEnsemble, forecast, reversal_census
from rid_identity.reconstruction import run_field


class FuturesTests(unittest.TestCase):
    def test_intervention_and_failure_ensemble(self):
        model = ReconstructionEnsemble()
        scores = {k: model.profile(k) for k in (
            "retain", "reflex", "shuffle", "scramble", "invert", "no_feedback", "hold"
        )}
        for row in scores.values():
            self.assertEqual(sum(row.by_count), 1)
            self.assertEqual(sum(j*p for j, p in enumerate(row.by_count)), sum(row.by_probe))
            self.assertTrue(all(isinstance(p, Q) for p in row.by_probe + row.by_count))
        live = scores["retain"]
        self.assertAlmostEqual(float(live.by_probe[0]), .7933467741, places=9)
        self.assertAlmostEqual(float(live.by_probe[1]), .7170109902, places=9)
        self.assertAlmostEqual(float(live.mean), .7135518113, places=9)
        self.assertAlmostEqual(float(live.complete), .0722549813, places=9)
        self.assertAlmostEqual(float(live.by_count[0]), .0000811344, places=9)
        self.assertEqual(scores["reflex"].by_probe[0], Q(197, 256))
        self.assertAlmostEqual(float(scores["shuffle"].mean), .7046884958, places=9)
        self.assertEqual(scores["scramble"].by_probe[0], Q(11, 16))
        self.assertEqual(scores["invert"].by_probe[0] + live.by_probe[0], Q(11, 8))
        self.assertEqual(scores["no_feedback"].by_probe[1:], (Q(11, 16),)*7)
        self.assertGreater(live.mean, scores["no_feedback"].mean)
        self.assertLess(live.mean, scores["hold"].mean)
        self.assertLess(live.complete, scores["hold"].complete)

    def test_uninterrupted_access_reverses_the_ranking(self):
        model = ReconstructionEnsemble()
        active = model.profile()
        plans = [model.precommitted(p) for p in product((-1, 1), repeat=8)]
        self.assertEqual({x.mean for x in plans}, {Q(11, 16)})
        best = max(x.complete for x in plans)
        self.assertEqual(best, model.precommitted([1]*8).complete)
        self.assertAlmostEqual(float(best), .1337903095, places=9)
        self.assertLess(active.complete, best)
        self.assertGreater(active.mean, plans[0].mean)

    def test_path_sum(self):
        # Condition on every regime sequence. Propagate the two live masses
        # only along uninterrupted paths, independently of the count recursion.
        model = ReconstructionEnsemble()
        a = model.alignment()
        total = Q()
        for h in product((-1, 1), repeat=8):
            r = sum(left != right for left, right in zip(h, h[1:]))
            weight = model.hazard**r * (1 - model.hazard)**(7-r) / 2
            old, new = (a, 1-a) if h[0] == 1 else (1-a, a)
            for regime in h:
                old *= Q(7, 8) if regime == 1 else Q(1, 2)
                new *= Q(1, 2) if regime == 1 else Q(7, 8)
                old, new = Q(5, 8)*old + Q(5, 16)*new, Q(3, 8)*old + Q(11, 16)*new
            total += weight * (old + new)
        self.assertEqual(total, model.profile().complete)

    def test_reversals(self):
        uninformative = ReconstructionEnsemble(hazard=Q(1, 2))
        for policy in ("retain", "reflex", "invert", "hold", "shuffle"):
            row = uninformative.profile(policy)
            self.assertEqual(row.by_probe, (Q(11, 16),)*8)
            self.assertEqual(row.complete, Q(11, 16)**8)
        faster = ReconstructionEnsemble(hazard=Q(1, 4))
        self.assertLess(faster.alignment(), faster.alignment("reflex"))
        misleading = ReconstructionEnsemble(quality=Q(1, 4))
        self.assertEqual(misleading.profile(), ReconstructionEnsemble().profile("invert"))
        census = reversal_census()
        self.assertEqual((census.timings, census.above_blind, census.above_reflex),
                         (4960, 4960, 3173))
        self.assertEqual((census.above_blind_every_visit, census.missing_first_visit),
                         (666, 465))

    def test_physical_measurement(self):
        pairs = [(1, -1)] * 4
        offers = [(-1, 1, 1, -1, -1)] * 3
        for z in (-1, 1):
            offers[0] = (*offers[0][:-1], z)
            self.assertEqual(run_field(1, pairs, offers), forecast(1, pairs, offers))

    def test_validation(self):
        for kw in ({"exposures": 0}, {"hazard": 0.2}, {"quality": -1}, {"quality": True}):
            with self.assertRaises(ValueError):
                ReconstructionEnsemble(**kw)
        model = ReconstructionEnsemble()
        for bad in ([], [1, 0], [True]):
            with self.assertRaises(ValueError):
                model.precommitted(bad)
        with self.assertRaises(ValueError):
            model.profile("unknown")
        with self.assertRaises(ValueError):
            model.profile(probes=0)
        with self.assertRaises(ValueError):
            forecast(0, [(1, -1)], [(1, 1, 1, 1, -1)])
        with self.assertRaises(ValueError):
            reversal_census(2)

from collections import Counter
from fractions import Fraction
from unittest import TestCase

from rid_identity import studies
from rid_identity.access import access_bounds
from rid_identity.experiment import Effects


class StudyTests(TestCase):
    def test_cache_against_eviction_order_and_control(self):
        c = studies.cache()
        self.assertEqual(c.curve, ((0, 1), (1, 4), (2, 12), (3, 24)))
        for history, row in zip(c.histories, c.rows):
            for (n, query), found in zip(c.probes, row):
                self.assertEqual(found, history.index(query) >= n)
        reset = studies.cache(reset=True)
        self.assertEqual(len(reset.groups()), 1)
        self.assertEqual(c.effects(reset, success=bool), Effects(276, 60, 60, 84))
        self.assertTrue(c.sufficient(lambda h: h[0], 1))
        self.assertFalse(c.sufficient(lambda h: h[0], 2))
        self.assertEqual(c.witness("ABCDE", "BACDE").probe, (1, "A"))

    def test_relays_read_each_bit_after_its_delay(self):
        line = studies.network()
        self.assertEqual(line.curve, ((0, 1), (1, 2), (2, 4)))
        for h, row in zip(line.histories, line.rows):
            self.assertEqual(row, (0, int(h[0]), int(h[1])))
        blank = studies.network(erase=True)
        self.assertEqual(set(blank.rows), {(0, 0, 0)})
        self.assertEqual(line.effects(blank, success=bool), Effects(0, 4, 0, 8))
        self.assertEqual([line.continuity(line, d).bijections for d in range(3)], [24, 4, 1])

    def test_same_information_helpful_or_harmful(self):
        for reversal in (False, True):
            c = studies.controller(reversal=reversal)
            value = c.value_of_information(lambda h: h[1], lambda h: h[0], score=int)
            self.assertEqual(value.gain, Fraction(1, 2))
            follow = c.decide(tuple, score=int, policy=lambda h: h[0] ^ h[1])
            self.assertEqual(follow.actual, int(not reversal))
            self.assertEqual(follow.with_view, 1)
            self.assertEqual(follow.fixed, Fraction(1, 2))

    def test_particles_and_recovery(self):
        turns = studies.particles()
        self.assertEqual(turns.rows, ((3, 0), (0, 3)))
        value = turns.decide(lambda h: 0, score=int, policy=lambda key: "right")
        self.assertEqual(value.actual, Fraction(3, 2))
        self.assertEqual(value.full, 3)
        delays = studies.recovery_times()
        self.assertEqual(delays.curve, ((3, 1), (7, 2), (14, 2), (19, 3), (26, 3)))
        self.assertIsNone(delays.witness("front removed", "back removed"))
        self.assertEqual(delays.witness("ordinary", "delayed").depth, 7)

    def test_generic_decisions_recover_the_full_c72_sweep(self):
        t = studies.turn_sweep()
        self.assertEqual(len(t.histories), 3744)
        self.assertEqual(len({h[1:] for h in t.histories}), 936)

        def local(h):
            return h[1], h[2] & 1

        for metric, weights in [("mean", (0, 1, 2, 3)), ("any", (0, 1, 1, 1)), ("three", (0, 0, 0, 1))]:
            def score(row):
                return Fraction(sum(a*b for a, b in zip(row, weights)), 8)
            ref = access_bounds(metric)
            d = t.decide(local, score=score, policy=lambda k: 2*k[1] - 1)
            self.assertEqual((d.fixed, d.actual, d.with_view), (ref["fixed"], ref["native"], ref["local"]))
            for name, view in [("bit", lambda h: (local(h), (h[3] >> 11) & 1)),
                               ("pattern", lambda h: (local(h), h[3])),
                               ("history", lambda h: h[2])]:
                self.assertEqual(t.decide(view, score=score).with_view, ref[name])
            if metric == "mean":
                v = t.value_of_information(local, lambda h: h[3], score=score)
                self.assertEqual(v.gain, Fraction(223, 936))
                self.assertEqual(set(v.conflicts), set(d.best_actions))
                self.assertEqual(len(v.conflicts), 8)

                def one_bit(h):
                    return local(h), (h[3] >> 11) & 1

                finer = t.value_of_information(one_bit, lambda h: h[3], score=score)
                self.assertEqual(len(finer.conflicts), 12)
                self.assertEqual(len(t.decide(one_bit, score=score).best_actions), 16)
                decisions = t.decide(lambda h: (local(h), h[3]), score=score)
                self.assertEqual(Counter(decisions.best_actions.values()),
                                 {(-1,): 277, (1,): 277, (-1, 1): 74})

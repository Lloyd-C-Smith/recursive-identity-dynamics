from collections import Counter
from fractions import Fraction
from unittest import TestCase

from rid_identity import studies
from rid_identity.access import replay, spares
from rid_identity.evidence import exploration, rescue, revision_scores
from rid_identity.retry import retry


class ParticleTests(TestCase):
    def test_window_times(self):
        for n, expected in ((75, (23, 29)), (77, (0, 2, 19, 21, 61)),
                            (78, (5, 53)), (84, (0, 7, 23, 48, 55, 71))):
            times = tuple(t for t, _, _, k in replay(n) if k in ("two", "three"))
            self.assertEqual(times[-len(expected):], expected)

    def test_spares_and_veto(self):
        for n, addr, results in (
            (78, 9, ((173, 255), (None, 210), (None, 210), (53, 255))),
            (79, 12, ((None, 1595), (1217, 2035), (1481, 2035), (None, 1485))),
        ):
            for i, (time, period) in enumerate(results):
                orbit = spares(n, alternate=i >= 2, omit=bool(i % 2))
                self.assertEqual(orbit.period, period)
                self.assertEqual(dict(orbit.first_reads).get(addr), time)
        self.assertEqual([r[4] for r in studies.spare_positions().rows], [True, False])
        self.assertEqual([r[4] for r in studies.spare_positions(omit=True).rows], [False, True])

    def test_same_input_under_changed_conditions(self):
        contact = retry()
        self.assertEqual(contact.first_reads, ((0, 0), (7, 7), (5, 23)))
        self.assertEqual(contact.period, 48)
        before, after = contact.crossings
        self.assertEqual((before.tick, after.tick), (2, 23))
        self.assertEqual((before.signs, after.signs), ((-1, 1), (1, 1)))
        self.assertEqual((before.admitted, after.admitted), (False, True))
        self.assertFalse(before.reserve or after.reserve)
        self.assertEqual(before.carriers[0], after.carriers[0])
        self.assertNotEqual(before.carriers[1], after.carriers[1])
        for tick in (12, 18):
            edited = retry(redirect=tick)
            self.assertEqual(edited.period, 12)
            self.assertEqual(edited.first_reads, contact.first_reads[:2])

    def test_entire_sign_family(self):
        counts = Counter()
        for word in range(1, 512, 2):
            times = dict(retry(word).first_reads)
            counts[word >> 7 & 1, times.get(5), len(times)] += 1
        self.assertEqual(counts, {(1, 23, 3): 128, (0, None, 4): 128})

    def test_retry_report(self):
        study = studies.retry_times()
        self.assertEqual(study.curve, ((2, 1), (7, 1), (9, 2), (23, 2)))
        self.assertEqual(study.rows[0][-3:], ("Received", "Unread", "3"))
        self.assertEqual(study.rows[1][-3:], ("Unread", "Received", "4"))
        edited = studies.retry_times(redirect=12)
        self.assertEqual(edited.rows[0][-3:], ("Unread", "Unread", "2"))
        self.assertEqual(edited.rows[1][-3:], ("Unread", "Unread", "3"))

    def test_invalid(self):
        for word in (-1, 0, 2, 513, True, 1.0):
            with self.assertRaises(ValueError):
                retry(word)
        with self.assertRaises(ValueError):
            retry(redirect=13)


class EvidenceTests(TestCase):
    def test_revision_and_its_reversal(self):
        ordinary = revision_scores("ordinary")
        self.assertEqual(ordinary, revision_scores("ordinary", contrast=1))
        live, locked = revision_scores(), revision_scores("freeze_middle")
        self.assertEqual(live[0], locked[0])
        self.assertGreater(live[1], locked[1])
        self.assertLess(live[2], locked[2])
        self.assertEqual([round(float(sum(x)), 7) for x in
                          (live, ordinary, locked, revision_scores(contrast=1))],
                         [62.0256717, 60.933587, 60.6322676, 60.0045489])
        with self.assertRaises(ValueError):
            revision_scores("unknown")

    def test_evidence_has_a_price(self):
        scores = exploration()
        left, right = scores["ordinary left"], scores["best after right"]
        self.assertEqual(left[0], Fraction(583, 1040))
        self.assertEqual(right, (Fraction(5, 8), Fraction(5, 4), Fraction(15, 8)))
        self.assertLess(left[1], right[1])
        self.assertEqual(left[2] - right[2], Fraction(1571, 33280))
        for name in ("hide first result", "suppress first write"):
            self.assertEqual(left[0], scores[name][0])
            self.assertLess(scores[name][2], right[2])
        self.assertLess(left[2], scores["best after left"][2])

    def test_guarded_reader_and_position_swaps(self):
        cases = rescue()
        self.assertEqual([c.response for c in cases], ["LR", "RL", "RR"])
        self.assertEqual({c.actions for c in cases}, {"LLRLLLLRLL"})
        self.assertEqual({(c.outcomes.count("1"), c.outcomes[-2:]) for c in cases}, {(6, "10")})
        self.assertAlmostEqual(float(sum(c.mass for c in cases)), 0.000005615676, places=11)
        for i, c in enumerate(cases):
            self.assertEqual(c.best_responses, (c.response,) * 3)
            for scores in (c.intake, c.survival):
                self.assertGreater(scores[i], max(x for k, x in enumerate(scores) if i != k))
        self.assertEqual([round(float(c.intake[i]), 5) for i, c in enumerate(cases)],
                         [1.57882, 1.59536, 1.51615])

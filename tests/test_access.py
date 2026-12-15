from fractions import Fraction
from unittest import TestCase

from rid_identity.access import access_bounds, recovery, replay, turn


class AccessTests(TestCase):
    def test_all_cuts(self):
        for n in range(57, 85):
            with self.subTest(checkpoint=n):
                self.assertTrue(replay(n))

    def test_recruitment_and_delay(self):
        for n in range(5):
            self.assertEqual(recovery(delays=n), {4: 3, 8: 7+12*n, 3: 14+12*n})
        for role in ("front", "back"):
            self.assertEqual(recovery(role), {4: 3})

    def test_turn(self):
        a, b = turn("A"), turn("B")
        self.assertEqual(a.local, b.local)
        self.assertEqual((a.native, b.native), (1, 1))
        self.assertEqual(a.reads, ())
        self.assertEqual(b.reads, (22, 24, 26))
        self.assertEqual(turn("A", -1).reads, (27, 29, 38))
        self.assertEqual(turn("B", -1).reads, ())

    def test_access(self):
        bounds = access_bounds()
        self.assertEqual(bounds["native"], bounds["local"])
        for key, value in zip(("native", "bit", "pattern", "history"),
                              (57320, 61320, 64456, 64472)):
            self.assertEqual(bounds[key], Fraction(value, 29952))
        for metric in ("any", "three"):
            values = access_bounds(metric)
            self.assertLess(values["local"], values["pattern"])
            self.assertLessEqual(values["history"], 1)

    def test_invalid(self):
        for fn, arg in ((replay, 56), (replay, 85), (turn, "C"), (recovery, "bad"), (access_bounds, "max")):
            with self.assertRaises(ValueError):
                fn(arg)

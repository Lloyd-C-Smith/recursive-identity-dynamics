"""Closed C56 census and direct sign substitutions on the shared gas."""

import unittest
from collections import Counter

from examples import closed_reception_lab as lab


class ClosedReceptionTests(unittest.TestCase):
    def test_first_effects_and_separate_cuts(self):
        self.assertEqual(len(lab.prepare(lab.EXAMPLE, 33)), 37)
        received, movie = lab.trace(lab.EXAMPLE, 33)
        self.assertEqual(received, {0: 0, 5: 2, 7: 4, 3: 6})
        for index in range(9):
            _, alternative = lab.trace(lab.EXAMPLE, 33 ^ (1 << index))
            first_diff = next((t for t, pair in enumerate(zip(movie, alternative))
                               if pair[0] != pair[1]), None)
            self.assertEqual(first_diff, received.get(index))
        for tick in (2, 4):
            altered, _ = lab.trace(lab.EXAMPLE, 33, cut=tick)
            self.assertEqual(altered, {i: t for i, t in received.items() if t <= tick})

    def test_compressed_prefix_against_full_words(self):
        # Count paired outcomes on one entire sign cube by two paths.
        exact = Counter()
        compressed = Counter()
        for word in range(512):
            pair = []
            for cut in (None, 4):
                first, _ = lab.trace(lab.EXAMPLE, word, cut=cut, deadline=16)
                pair.append(min((v for v in first.values() if v >= 5), default=17))
            exact[tuple(pair)] += 1
        for history, seen in lab._prefix(lab.prepare(lab.EXAMPLE, 511)):
            post, events = history[4]
            sites = {(x, y) for x, y, k, _ in events if k == "reverse front"}
            pair = tuple(lab._first_fresh(s, seen) for s in (post, lab._undo(post, sites)))
            compressed[pair] += 1 << (9 - len(seen))
        self.assertEqual(compressed, exact)

    def test_complete_census(self):
        counts = lab.census()
        self.assertEqual(counts["starts"], 344064)
        self.assertEqual(counts["three"], 71680)
        self.assertEqual(counts["chain"], 896)
        self.assertEqual(counts[13, "loss"], 7808)
        self.assertEqual(counts[13, "rescue"], 7936)
        for end, regular, vetoed in ((7, 115072, 108800), (10, 128128, 130560),
                                      (13, 148352, 148480), (16, 168704, 163456)):
            self.assertEqual((counts[end, "ordinary"], counts[end, "edited"]), (regular, vetoed))
            self.assertEqual(regular - vetoed, counts[end, "loss"] - counts[end, "rescue"])


if __name__ == "__main__":
    unittest.main()

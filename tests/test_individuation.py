import unittest
from itertools import permutations, product

from examples import individuation_lab as lab
from rid_identity.individuation import (
    ContinuationCounts, continuation_counts, invariant_blocks,
    necessity_edges, response_partition,
)


class ContinuationTests(unittest.TestCase):
    def test_reflection_obstruction_and_breaking(self):
        edges = [[0, 1], [0, 1]]
        flip = [((0, 1), (1, 0))]
        self.assertEqual(continuation_counts(edges, 2), ContinuationCounts(4, 2))
        self.assertEqual(continuation_counts(edges, 2, flip), ContinuationCounts(0, 0))
        self.assertEqual(
            continuation_counts(edges, 2, [((1, 0), (1, 0))]),
            ContinuationCounts(2, 2),
        )
        # Fix one child and allow the other two to swap.
        self.assertEqual(
            continuation_counts([[0, 1, 2]], 3, [((0,), (1, 0, 2))]),
            ContinuationCounts(1, 0),
        )

    def test_generated_stabiliser(self):
        # No generator fixes parent 0. Applying the generator twice fixes it
        # and moves every child, making all single-valued choices impossible.
        self.assertEqual(
            continuation_counts([range(3)] * 2, 3, [((1, 0), (1, 2, 0))]),
            ContinuationCounts(0, 0),
        )

    def test_all_small_relations_against_enumeration(self):
        for m, n in ((2, 3), (3, 2), (3, 3)):
            for bits in range(1 << (m*n)):
                rows = [{j for j in range(n) if bits & (1 << (i*n + j))}
                        for i in range(m)]
                group = [
                    (p, q) for p in permutations(range(m)) for q in permutations(range(n))
                    if all({q[j] for j in row} == rows[p[i]] for i, row in enumerate(rows))
                ]
                fixed = [f for f in product(*rows)
                         if all(f[p[i]] == q[f[i]] for p, q in group for i in range(m))]
                total = sum(len(set(f)) == n == m for f in fixed)
                self.assertEqual(continuation_counts(rows, n, group),
                                 ContinuationCounts(len(fixed), total))

    def test_invariant_blocks_and_empty_domains(self):
        blocks = invariant_blocks([(2, 0, 1), (2, 1, 0)])
        self.assertEqual(blocks, (({0}, {2}), ({1, 2}, {0, 1})))
        self.assertEqual(continuation_counts([], 0), ContinuationCounts(1, 1))
        self.assertEqual(continuation_counts([[]], 0), ContinuationCounts(0, 0))
        self.assertEqual(continuation_counts([], 2), ContinuationCounts(1, 0))
        with self.assertRaises(ValueError):
            invariant_blocks([])
        with self.assertRaises(ValueError):
            invariant_blocks([(0, 1), (1, 1)])

    def test_reject_bad_indices_and_non_symmetries(self):
        for row in ([-1], [2], [True], [0.0]):
            with self.assertRaises(ValueError):
                continuation_counts([row], 2)
        with self.assertRaises(ValueError):
            continuation_counts([], -1)
        for g in [((0,), (1, 0)), ((0,), (0, 0)), ((1,), (0, 1))]:
            with self.assertRaises(ValueError):
                continuation_counts([[0]], 2, [g])

    def test_necessity_and_response_panels(self):
        self.assertEqual(necessity_edges([True, False], [[False, True], [True, False]]),
                         ({0}, set()))
        for row in ([True], [1, 0]):
            with self.assertRaises(ValueError):
                necessity_edges([True, True], [row])
        with self.assertRaises(ValueError):
            necessity_edges([1], [[False]])
        cases = [(1, 2), (1, 3), (1, 2)]
        self.assertEqual(response_partition(cases, iter([0, 1]), tuple.__getitem__), (0, 1, 0))
        self.assertEqual(response_partition(cases, [], tuple.__getitem__), (0, 0, 0))


class JunctionTests(unittest.TestCase):
    def test_all_local_probes_and_reserve_settings(self):
        for a, b, k, c, d in product(lab.SIGNS, lab.SIGNS, range(8), lab.SIGNS, lab.SIGNS):
            expected = []
            if a == b or not k & 1:
                expected.append((0, c))
                if b == c or not k & (2 if c < 0 else 4):
                    expected.append((2, d))
            self.assertEqual(lab.side_prefix(a, b, k, c, d), tuple(expected))

    def test_junction_census(self):
        out = lab.run()
        self.assertEqual(out["stock_census_raw_fixed_frequency"],
                         [(0, 0, 8), (1, 1, 4), (2, 0, 2), (2, 2, 2)])
        self.assertEqual(out["preparations"], 640)
        self.assertEqual(out["forecast_classes"], {
            "ordinary": 12, "parents": 247, "one_override": 376,
            "all_overrides": 376, "inherited": 520,
        })
        self.assertEqual(out["number_of_pairings"], {0: 624, 1: 8, 2: 8})
        self.assertEqual(out["unique_pairing_with_joint_dependency"], 8)
        self.assertEqual(out["both_initially_capable"], 112)
        self.assertEqual(out["both_protected_after_left_exchange"], {
            "movement": 88, "with_pairings": 92, "with_one_bit": 100, "full": 100,
        })

    def test_one_override_fails_on_expanded_support(self):
        # The first history violates the spatial ordering of the two parents.
        twins = [((-1, -1, 1, 1), (1, 1)), ((1, 1, -1, -1), (1, 1))]
        self.assertNotIn(twins[0], lab.CASES)
        self.assertIn(twins[1], lab.CASES)
        for edits, labels in [(1, (0, 0)), (2, (0, 1))]:
            self.assertEqual(
                response_partition(twins, lab.panel(lab.SWAPS, edits), lab.motion), labels
            )


if __name__ == "__main__":
    unittest.main()

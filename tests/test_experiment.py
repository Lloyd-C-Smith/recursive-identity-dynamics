"""Independent finite checks for the public RID interface."""
from fractions import Fraction
from itertools import permutations, product
from unittest import TestCase

from rid_identity import Experiment, response_partition
from rid_identity.experiment import Effects, Witness


class ComparisonTests(TestCase):
    def test_unsorted_depths_and_witness(self):
        table = Experiment.measure(
            iter("abc"), iter((5, 2, 1)), lambda h, t: h if t >= 2 else 0,
            depth=int, check=True,
        )
        self.assertEqual(table.curve, ((1, 1), (2, 3), (5, 3)))
        self.assertEqual(table.groups(0), (("a", "b", "c"),))
        self.assertEqual(table.groups(), (("a",), ("b",), ("c",)))
        self.assertEqual(table.witness("a", "b"), Witness(2, 2, "a", "b"))
        self.assertIsNone(table.witness("b", "b"))
        self.assertTrue(table.sufficient(lambda h: 0, 1))
        self.assertFalse(table.sufficient(lambda h: 0, 2))
        self.assertTrue(table.sufficient(lambda h: h))
        with self.assertRaises(ValueError):
            table.witness("a", "x")

    def test_every_binary_three_by_three_table(self):
        labels = (0, 1, 2)
        for bits in product((0, 1), repeat=9):
            def read(i, j):
                return bits[3*i + j]
            table = Experiment.measure(labels, labels, read, depth=int)
            for depth, count in table.curve:
                reference = response_partition(labels, range(depth + 1), read)
                self.assertEqual(count, len(set(reference)))
                self.assertEqual(count, len(table.groups(depth)))
                for i, j in product(labels, repeat=2):
                    w = table.witness(i, j)
                    self.assertEqual(reference[i] == reference[j], w is None or w.depth > depth)

    def test_fresh_state_and_intervention_order(self):
        starts = []
        def start():
            starts.append([])
            return starts[-1]

        def push(state, symbol):
            state.append(symbol)
            return state

        def edit(state):
            self.assertEqual(len(state), 1)
            return ["*"]

        table = Experiment.replay(("a", "b"), (0, 1), start=start, step=push,
                                  observe=tuple, intervene=edit, horizon=2, check=True)
        self.assertEqual(len(starts), 2 * 2 * 7)
        self.assertEqual(table.probes, ((), (0,), (1,), (0, 0), (0, 1), (1, 0), (1, 1)))
        self.assertEqual(table.rows[0][-1], ("*", 1, 1))
        self.assertEqual(table.curve, ((0, 1), (1, 1), (2, 1)))

    def test_invalid_or_unstable_tables(self):
        for h, p, r, d in [
            ((), (1,), (), (0,)),
            ((0,), (1, 1), ((1, 2),), (1, 2)),
            ((0, 0), (1,), ((1,), (1,)), (0,)),
            ((0,), (1,), ((),), (0,)),
            ((0,), (1,), (([],),), (0,)),
            ((0,), (1,), ((float("nan"),),), (0,)),
            ((0,), (1,), ((1,),), (-1,)),
            ((0,), (1,), ((1,),), ()),
        ]:
            with self.subTest(row=r), self.assertRaises(ValueError):
                Experiment(h, p, r, d)
        counter = iter(range(10))
        with self.assertRaisesRegex(ValueError, "inconsistent replay"):
            Experiment.measure((1, 2), (1,), lambda h, p: next(counter), check=True)

    def test_budgets_checked_before_first_trial(self):
        def forbidden(*args):
            self.fail("no partial experiment expected")

        with self.assertRaisesRegex(ValueError, "max_cells"):
            Experiment.measure((1, 2), (1, 2), forbidden, max_cells=3)
        for options in [dict(max_cells=29), dict(max_steps=97), dict(max_steps=195, check=True)]:
            # Two histories of length one, each with 15 probes. The suffixes
            # alone take 34 transitions per history.
            with self.assertRaises(ValueError):
                Experiment.replay(("a", "b"), (0, 1), start=forbidden, step=forbidden,
                                  observe=forbidden, horizon=3, **options)


class InterventionTests(TestCase):
    def test_align_by_labels_even_if_rows_and_columns_move(self):
        a = Experiment(("a", "b"), ("x", "y"), ((1, 0), (1, 0)), (1, 0))
        b = Experiment(("b", "a"), ("y", "x"), ((1, 0), (0, 1)), (0, 1))
        self.assertEqual(a.effects(b, success=bool), Effects(1, 1, 1, 1))
        self.assertEqual(a.continuity(b).candidates, {"a": ("a",), "b": ("a",)})
        self.assertEqual(a.continuity(b).bijections, 0)
        with self.assertRaises(ValueError):
            a.effects(b, success=int)

    def test_count_matches_brute_force_including_ties(self):
        for left, right in product(product((0, 1), repeat=3), repeat=2):
            a = Experiment.measure(range(3), (1,), lambda h, p: left[h])
            b = Experiment.measure(range(3, 6), (1,), lambda h, p: right[h - 3])
            truth = sum(all(left[i] == right[j] for i, j in enumerate(order))
                        for order in permutations(range(3)))
            self.assertEqual(a.continuity(b).bijections, truth)

    def test_missing_successors_and_incompatible_panels(self):
        a = Experiment.measure((1, 2), (1,), lambda h, p: h)
        b = Experiment.measure((3,), (1,), lambda h, p: 1)
        self.assertEqual(a.continuity(b).candidates, {1: (3,), 2: ()})
        self.assertEqual(a.continuity(b).bijections, 0)
        with self.assertRaises(ValueError):
            a.effects(b, success=bool)
        for c in [Experiment.measure((1, 2), (1,), lambda h, p: h, depth=int),
                  Experiment.measure((1, 2), (2,), lambda h, p: h)]:
            with self.assertRaises(ValueError):
                a.continuity(c)


class DecisionTests(TestCase):
    def test_group_before_optimising_and_keep_ties(self):
        table = Experiment((1, 2, 3), ("a", "b"), ((1, 0), (0, 1), (2, 1)), (0, 0))
        d = table.decide(lambda h: h == 3, score=int, policy=lambda view: "b")
        self.assertEqual(d.best_actions, {False: ("a", "b"), True: ("a",)})
        self.assertEqual((d.fixed, d.with_view, d.full, d.actual),
                         (1, 1, Fraction(4, 3), Fraction(2, 3)))
        value = table.value_of_information(lambda h: h == 3, lambda h: h, score=int)
        self.assertEqual(value.gain, Fraction(1, 3))
        self.assertEqual(value.conflicts, (False,))

    def test_shared_best_action_even_if_tie_breaks_differ(self):
        table = Experiment((0, 1), ("a", "b"), ((2, 2), (0, 5)), (0, 0))
        value = table.value_of_information(lambda h: 0, int, score=int)
        self.assertEqual(value.gain, 0)
        self.assertFalse(value.conflicts)

    def test_pairwise_overlap_can_hide_three_way_conflict(self):
        table = Experiment((0, 1, 2), (0, 1, 2), ((1, 1, 0), (1, 0, 1), (0, 1, 1)), (0, 0, 0))
        result = table.value_of_information(lambda h: "same", int, score=int)
        self.assertEqual(result.gain, Fraction(1, 3))
        self.assertEqual(result.conflicts, ("same",))

    def test_value_theorem_all_binary_tables_and_partitions(self):
        labels = (0, 1, 2)
        views = ((0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1), (0, 1, 2))
        for bits in product((0, 1), repeat=9):
            table = Experiment.measure(labels, labels, lambda i, j: bits[3*i + j])
            for view in views:
                value = table.value_of_information(view.__getitem__, int, score=int)
                # Enumerate all deterministic policies on the coarse information.
                optimum = max(sum(bits[3*i + policy[view[i]]] for i in labels)
                              for policy in product(labels, repeat=max(view)+1))
                self.assertEqual(value.before, Fraction(optimum, 3))
                self.assertEqual(value.after, Fraction(sum(max(r) for r in table.rows), 3))
                self.assertEqual(bool(value.conflicts), value.gain > 0)
                self.assertGreaterEqual(value.gain, 0)

    def test_weights_negative_scores_and_invalid_actions(self):
        table = Experiment((1, 2), ("a", "b"), ((-1, -3), (-3, -1)), (0, 0))
        value = table.value_of_information(lambda h: 0, int, score=int, weight=int)
        self.assertEqual((value.before, value.after), (Fraction(-5, 3), -1))
        self.assertIsNone(table.decide(int, score=int).actual)
        with self.assertRaises(ValueError):
            table.decide(int, score=int, weight=lambda h: 0)
        with self.assertRaises(ValueError):
            table.decide(int, score=int, policy=lambda h: "c")

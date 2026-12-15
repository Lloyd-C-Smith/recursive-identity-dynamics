import unittest
from itertools import product
from collections import Counter
from examples.agency_memory_lab import (TABLES, VALUES, encode_raw, effect,
    predict_factored, predict_raw, projection, subspaces, optimum_correct,
    control_score, invertible_encodings)


class AgencyMemoryTests(unittest.TestCase):
    def test_matched_memory_and_control(self):
        for table, new_zero in product(TABLES, VALUES):
            shift = table[0] ^ new_zero
            actual = (table[0] ^ shift, table[1] ^ shift)
            self.assertEqual(predict_raw(table,new_zero),actual[1])
            self.assertEqual(predict_factored(table,new_zero),actual[1])
            for target in VALUES:
                self.assertTrue(control_score((new_zero,actual[1]),actual,target))

    def test_matched_deletions(self):
        self.assertEqual(optimum_correct(effect),64)
        self.assertEqual(optimum_correct(lambda t:t[0]),16)
        self.assertEqual(optimum_correct(lambda t:t[1]),16)
        self.assertEqual(optimum_correct(lambda t:effect(t)!=0),32)

    def test_exhaustive_linear_summary_discovery(self):
        scores=Counter(optimum_correct(lambda t:projection(s[:2],encode_raw(t)))
                       for s in subspaces())
        self.assertEqual(scores,{16:16,32:18,64:1})
        self.assertEqual([s for s in subspaces() if optimum_correct(
            lambda t:projection(s[:2],encode_raw(t)))==64],[(5,10,15)])

    def test_all_full_rank_linear_encodings(self):
        scores=Counter()
        for rows in invertible_encodings():
            self.assertEqual(len({projection(rows,encode_raw(t)) for t in TABLES}),16)
            scores[tuple(sorted((rows[0],rows[1],rows[0]^rows[1])))]+=1
        self.assertEqual(len(scores),35)
        self.assertEqual(set(scores.values()),{576})

    def test_unidentifiable_action_effect_change(self):
        for table, new_zero, new_delta in product(TABLES,VALUES,VALUES):
            actual=new_zero^new_delta
            self.assertEqual(predict_factored(table,new_zero)==actual,new_delta==effect(table))

    def test_control_policy_requires_distinctions(self):
        def options(t,target):
            return {i for i,y in enumerate(t) if y==target} or {None}
        for i,t in enumerate(TABLES):
            for u in TABLES[i+1:]:
                self.assertTrue(any(not options(t,x)&options(u,x) for x in VALUES))


if __name__ == '__main__': unittest.main()

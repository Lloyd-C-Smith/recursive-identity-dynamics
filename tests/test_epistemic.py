import unittest
from itertools import combinations, permutations
from rid_identity.epistemic import AccessLimit, infer_access, _partitions, _know
from examples.epistemic_lab import W,P,EVENT,ACTUAL,A,B1,B2,receipts


class EpistemicTests(unittest.TestCase):
    def test_all_partitions_and_budget(self):
        self.assertEqual([len(tuple(_partitions(n))) for n in range(1,6)], [1,2,5,15,52])
        self.assertEqual(len(infer_access(W,P).models),225)
        with self.assertRaises(AccessLimit): infer_access(W,P,max_models=224)
        with self.assertRaises(AccessLimit): infer_access(W,P).assess(('A','B'),EVENT,ACTUAL,objective='optimal')

    def test_matched_first_order_different_nested(self):
        for b,truth in ((B1,True),(B2,False)):
            fit=infer_access(W,P,receipts('A',A)+receipts('B',b))
            for path in (('A',),('B',),('A','A'),('B','B')):
                self.assertEqual(fit.assess(path,EVENT,ACTUAL)['possible'],(True,))
            self.assertEqual(fit.assess(('A','B'),EVENT,ACTUAL)['possible'],(truth,))
        partial=receipts('A',A)+[x for x in receipts('B',B1) if '0' in x[1:3]]
        fit=infer_access(W,P,partial)
        self.assertEqual(len(fit.models),5)
        self.assertEqual(fit.assess(('A','B'),EVENT,ACTUAL)['possible'],(False,True))
        self.assertEqual(fit.assess(('A','B'),EVENT,ACTUAL)['true_models'],2)

    def test_optimal_cost_and_no_unresolved_terminal(self):
        total=0
        start=infer_access(W,P,receipts('A',A))
        self.assertEqual(start.assess(('A','B'),EVENT,ACTUAL,objective='optimal')['uniform_cost'],(37,15))
        for b in _partitions(4):
            data=receipts('A',A); used=set(); oracle={(p,x,y):d for p,x,y,d in receipts('B',b)}
            while True:
                fit=infer_access(W,P,data)
                r=fit.assess(('A','B'),EVENT,ACTUAL,objective='optimal')
                if r['query'] is None:
                    self.assertEqual(r['possible'],(0 in _know(A,_know(b,{0,1})),))
                    break
                self.assertNotIn(r['query'],used)
                used.add(r['query']); data.append((*r['query'],oracle[r['query']]))
            total+=len(used)
        self.assertEqual(total,37)

    def test_relabelling(self):
        evidence=receipts('A',A)+[x for x in receipts('B',B1) if '0' in x[1:3]]
        base=infer_access(W,P,evidence).assess(('A','B'),EVENT,ACTUAL,objective='optimal')
        for order in permutations('wxyz'):
            m=dict(zip(W,order))
            r=infer_access(order,P,[(p,m[x],m[y],d) for p,x,y,d in evidence]).assess(('A','B'),tuple(m[w] for w in EVENT),m[ACTUAL],objective='optimal')
            for k in ('possible','model_count','true_models','uniform_cost'):
                self.assertEqual(r[k],base[k])

    def test_invalid_and_transitively_inconsistent_evidence(self):
        with self.assertRaises(ValueError): infer_access(W,P,[('A','0','1',False),('A','1','2',False),('A','0','2',True)])
        with self.assertRaises(ValueError): infer_access(W,P,[('A','0','1',False),('A','1','0',True)])
        with self.assertRaises(ValueError): infer_access(W,P,[('A','0','0',True)])
        with self.assertRaises(ValueError): infer_access(W,P,[('A','0','1',1)])
        with self.assertRaises(ValueError): infer_access(W,P).assess(('A','Z'),EVENT,ACTUAL)
        with self.assertRaises(ValueError): infer_access(W,P).assess(('A',),EVENT,ACTUAL,objective='guess')

if __name__=='__main__': unittest.main()

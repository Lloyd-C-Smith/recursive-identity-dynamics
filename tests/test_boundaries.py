import unittest
from itertools import permutations, product
from rid_identity.boundaries import discover_boundaries, from_memory, BoundaryLimit
from rid_identity.memory import discover_memory
from examples.boundary_lab import translations, counts, words


class BoundaryTests(unittest.TestCase):
    def test_exact_factors_and_intervention_policy(self):
        for n, masks, expected in [(4,(1,2),(3,1,3)), (4,(1,2,3),(3,3,3)),
                                    (8,(1,2,4),(28,3,28)), (8,tuple(range(1,8)),(28,28,28))]:
            r = discover_boundaries(*translations(n,masks))
            self.assertEqual(counts(r), expected)
            self.assertEqual(r['identity'], 'not_determined')
            self.assertEqual(r['transformation_classes'], n)

    def test_coupling_and_no_cut_are_not_identity(self):
        s,t = translations(4,(1,2))
        t['couple'] = {str(i):str(i^(2 if i&1 else 0)) for i in range(4)}
        self.assertEqual(counts(discover_boundaries(s,t)), (0,0,0))
        r = discover_boundaries(*translations(2,(1,)))
        self.assertEqual(r['cuts'], ())
        self.assertEqual(r['identity'], 'not_determined')

    def test_all_relabellings_preserve_cuts(self):
        s,t = translations(4,(1,2))
        def key(report, relabel=lambda x:x):
            return {frozenset(frozenset(frozenset(relabel(x) for x in block) for block in p)
                              for p in c['factors']): (c['primitive_selective'],c['composed_selective'])
                    for c in report['cuts']}
        original = discover_boundaries(s,t)
        for labels in permutations('abcd'):
            p = dict(zip(s,labels))
            renamed = {a:{p[x]:p[y] for x,y in m.items()} for a,m in t.items()}
            self.assertEqual(key(discover_boundaries(labels,renamed)), key(original,p.__getitem__))

    def test_hidden_factor_vs_observational_alias(self):
        a=('a','b'); o=('0','1')
        for alias in (False,True):
            def observed(w):
                state=0
                for x in w:
                    state ^= 1 if x=='a' else 2
                return str(state.bit_count()%2 if alias else int(state==3))
            g=discover_memory(a,o,[(w,observed(w)) for w in words(a,4)])
            self.assertEqual(g.minimum_states, 2 if alias else 4)
            self.assertEqual(len(g.models),1)
            self.assertEqual(counts(from_memory(g)[0]), (0,0,0) if alias else (3,1,3))
            held=[(w,observed(w)) for w in words(a,8) if len(w)>=5]
            self.assertEqual(g.validate(held)['exact'], len(held))
            if alias:
                self.assertTrue(all(observed(w)==str(len(w)%2) for w in words(a,10)))

    def test_ambiguous_models_retained(self):
        g=discover_memory(('a','b'),('0','1'),[((), '0'), (('a',),'1')])
        self.assertGreater(len(g.models),1)
        reports=from_memory(g)
        self.assertEqual(len(reports),len(g.models))
        self.assertTrue(all(r['identity']=='not_determined' for r in reports))

    def test_limits_and_input_validation(self):
        with self.assertRaises(BoundaryLimit):
            discover_boundaries(*translations(4,(1,2)),max_classes=2)
        with self.assertRaises(BoundaryLimit):
            discover_boundaries(tuple(map(str,range(9))),{})
        with self.assertRaises(ValueError):
            discover_boundaries(('a','b'),{'p':{'a':'b'}})
        with self.assertRaises(ValueError):
            discover_boundaries(('a','a'),{'p':{'a':'a'}})
        with self.assertRaises(ValueError):
            discover_boundaries(('a','b'),{'p':{'a':'b','b':'c'}})

    def test_exhaustive_reversible_control(self):
        from collections import Counter
        labels=tuple('abcd'); dist=Counter()
        for p,q in product(permutations(labels),repeat=2):
            r=discover_boundaries(labels,{'p':dict(zip(labels,p)),'q':dict(zip(labels,q))})
            dist[counts(r)] += 1
        self.assertEqual(dict(dist),{(0,0,0):560,(3,0,0):10,(3,1,3):6})


if __name__=='__main__':
    unittest.main()

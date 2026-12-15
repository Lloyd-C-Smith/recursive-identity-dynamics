import unittest
from itertools import product, permutations
from rid_identity.publication import audit_publication, investigate_publication


class PublicationTests(unittest.TestCase):
    def test_all_partial_ternary_tables_against_completions(self):
        alphabet=('0','1','2')
        for partial in product((None,)+alphabet,repeat=3):
            evidence=[('c',q,y) for q,y in zip(alphabet,partial) if y is not None]
            row=audit_publication(('c',),alphabet,evidence).rows[0]
            completions=[x for x in product(alphabet,repeat=3)
                         if all(p is None or p==y for p,y in zip(partial,x))]
            fixed=[{q for q,y in zip(alphabet,m) if q==y} for m in completions]
            self.assertEqual(set(row.certified),set.intersection(*fixed))
            self.assertEqual(set(row.possible),set.union(*fixed))
            self.assertEqual(row.count_bounds,(min(map(len,fixed)),max(map(len,fixed))))
            expected={'impossible' if not f else 'unique' if len(f)==1 else 'multiple' for f in fixed}
            self.assertEqual(row.status,next(iter(expected)) if len(expected)==1 else 'undetermined')
            effects={len(set(m))>1 for m in completions}
            self.assertEqual(row.influence,'present' if effects=={True} else 'absent' if effects=={False} else 'unknown')

    def test_budget_and_decision(self):
        calls=[]
        def measure(c,q):
            calls.append((c,q))
            return '0'
        partial=investigate_publication(('a','b'),('0','1'),measure,budget=1)
        self.assertEqual(partial.spent,1)
        self.assertEqual(partial.rows[0].certified,('0',))
        self.assertEqual(partial.rows[0].status,'undetermined')
        self.assertEqual(partial.rows[1].certified,())
        run=investigate_publication(('a','b'),('0','1'),measure,budget=5,objective='publish')
        self.assertEqual(run.spent,2)
        self.assertTrue(all(r.certified==('0',) for r in run.rows))
        self.assertEqual(investigate_publication(('a',),('0','1'),measure,budget=0).spent,0)
        self.assertEqual(investigate_publication(('a',),('0','1'),measure,budget=3,seed=[('a','0','0')]).spent,1)

    def test_relabelling(self):
        symbols=('0','1','2'); data=[('c','0','1'),('c','1','1')]
        row=audit_publication(('c',),symbols,data).rows[0]
        for order in permutations(symbols):
            p=dict(zip(symbols,order))
            renamed=audit_publication(('c',),order,[(c,p[q],p[y]) for c,q,y in data]).rows[0]
            self.assertEqual({p[q] for q in row.certified},set(renamed.certified))
            self.assertEqual({p[q] for q in row.possible},set(renamed.possible))
            self.assertEqual((row.status,row.influence,row.count_bounds),(renamed.status,renamed.influence,renamed.count_bounds))

    def test_counterexample_and_validation(self):
        with self.assertRaises(ValueError): audit_publication(('c',),('0','1'),[('c','0','1'),('c','0','0')])
        with self.assertRaises(ValueError): audit_publication(('c',),('0','1'),[('c','0','?')])
        with self.assertRaises(ValueError): audit_publication(('c',),('0',),[])
        with self.assertRaises(ValueError): investigate_publication(('c',),('0','1'),lambda c,q:'0',budget=-1)
        with self.assertRaises(ValueError): investigate_publication(('c',),('0','1'),lambda c,q:'0',budget=1,objective='guess')
        with self.assertRaises(ValueError): investigate_publication(('c',),('0','1'),lambda c,q:'?',budget=1)

if __name__=='__main__': unittest.main()

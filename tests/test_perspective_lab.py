import unittest
from itertools import product

from examples.perspective_lab import A, PORTS, LOCAL, learn_world, representatives, perspective, measure, state
from rid_identity.boundaries import from_memory


class PerspectiveLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_result = learn_world()
        cls.paths = representatives(cls.run_result.model)

    def test_integrated_learning_and_grammar(self):
        r = self.run_result
        self.assertEqual((r.spent, r.model.minimum_states, len(r.model.models)), (20, 4, 1))
        self.assertEqual(len(r.model.grammar().words), 4)
        cuts = from_memory(r.model)[0]['cuts']
        self.assertEqual((len(cuts), sum(c['primitive_selective'] for c in cuts)), (3, 1))
        held = [(w,str(int(state(w)==3))) for n in range(6,10) for w in product(A,repeat=n)]
        self.assertEqual(r.model.validate(held), dict(exact=960,ambiguous=0,failures=()))

    def test_aligned_mirrored_crosswired_distributed_remapped(self):
        for masks, command, expected in [((1,2,1),('a',),('p',)), ((1,1,1),('a',),('p','q')),
                                         ((1,2,1),('b',),()), ((1,2,3),('a',),()),
                                         ((1,2,2),('b',),('q',))]:
            r=perspective(self.paths,PORTS,LOCAL,measure(self.paths,masks,command))
            self.assertEqual(r['candidates'],expected)
            self.assertEqual(r['identity'],'not_determined')
        r=perspective(self.paths,PORTS,LOCAL,measure(self.paths,(1,2,1),('a',)))
        self.assertEqual(sorted(s for _,s in r['local_forecasts']),['impossible','impossible','multiple','multiple'])

    def test_false_alignment_and_recoding(self):
        data=measure(self.paths,(1,2,1),('a',))
        altered=[(c,q,p,str(state(self.paths[c])&1) if p=='p' and q=='1' and state(self.paths[c])&1 else y)
                 for c,q,p,y in data]
        r=perspective(self.paths,PORTS,LOCAL,altered)
        self.assertEqual(r['read_matches'],('p',))
        self.assertIn('p',r['affected'])
        self.assertEqual(r['candidates'],())
        inverted=[(c,q,p,str(1-int(y)) if p=='p' else y) for c,q,p,y in data]
        self.assertEqual(perspective(self.paths,PORTS,LOCAL,inverted)['candidates'],('p',))

    def test_incomplete_and_conflicting_receipts(self):
        data=measure(self.paths,(1,2,1),('a',))
        with self.assertRaises(ValueError): perspective(self.paths,PORTS,LOCAL,data[:-1])
        c,q,p,y=data[0]
        with self.assertRaises(ValueError): perspective(self.paths,PORTS,LOCAL,data+[(c,q,p,str(1-int(y)))])
        with self.assertRaises(ValueError): perspective(self.paths,PORTS,'p',data)


if __name__=='__main__': unittest.main()

import unittest
from itertools import product
from rid_identity.constructive import ReversibleObservation, SynthesisLimit, space_from_words, parity_error, path_reliability
from rid_identity.prospective import prospective_profiles, preserves_equivalence, historical_conflicts, minimum_reference
from rid_identity.diagnostics import Diagnostic, support_components, build_diagnostic_tree, compile_diagnostic


class ConstructiveObservationTests(unittest.TestCase):
    def model(self):
        return ReversibleObservation((0,0,1,1),{'F':(1,2,3,0),'R':(3,0,1,2),'T':(0,2,1,3)},
                                     {'F':'R','R':'F','T':'T'},{'F':3,'R':3})

    def test_exact_span_against_orbit(self):
        m=self.model(); s=m.span(); seen={(0,0,1,1)}; queue=list(seen)
        for v in queue:
            for t in m.maps.values():
                z=tuple(v[i] for i in t)
                if z not in seen: seen.add(z); queue.append(z)
        closure={0}
        for v in seen:
            mask=sum(b<<i for i,b in enumerate(v));closure|={w^mask for w in closure}
        self.assertEqual(len(closure),1<<s.rank)
        for target in range(16):
            ws=s.synthesize(target)
            self.assertEqual(ws is not None,target in closure)
            if ws is not None:
                for shared in (True,False):
                    p=m.compile(ws,shared=shared)
                    for x,b in product(range(4),range(2)):
                        self.assertEqual(m.execute(p,x,b),(x,b^(target>>x&1)))
        with self.assertRaises(SynthesisLimit):m.span(max_rank=1)

    def test_projection_partial_and_quotient(self):
        m=self.model(); q,p=m.quotient();s=m.span((0,2,2));self.assertEqual(s.rank,2)
        self.assertIsNone(s.synthesize(2,known=6))
        self.assertIsNotNone(s.synthesize(2,known=2))
        for x,a in product(range(4),m.maps):self.assertEqual(p[m.maps[a][x]],q.maps[a][p[x]])
        b=space_from_words(m,(0,1,2,3),((),('T',)))
        self.assertIsNone(b.full_rank)
        with self.assertRaises(SynthesisLimit):space_from_words(m,(0,1,2,3),((),),stop_rank=4)

    def test_compiler_shares_prefixes_and_cancels(self):
        m=self.model(); words=(('F','F'),('F','T'),('R',),('R',),())
        a=m.compile(words,shared=False); b=m.compile(words)
        self.assertLess(m.cost(b),m.cost(a))
        self.assertEqual(b.count('C'),3)
        for x in range(4):self.assertEqual(m.execute(a,x),m.execute(b,x))
        self.assertEqual(m.compile((('F',),('F',))),())

    def test_reference_conflicts_and_colours(self):
        old=('A','A','B','C'); evidence=(0,0,1,1); move=(2,3,0,1)
        self.assertFalse(preserves_equivalence(old,move))
        self.assertEqual(len(set(prospective_profiles(old,(move,)))),4)
        e=historical_conflicts(old,evidence,(move,),retained=old)
        self.assertEqual(e,{(0,1)})
        self.assertEqual(minimum_reference(4,e)[0],2)
        k,c=minimum_reference(4,((0,1),(1,2),(0,2)))
        self.assertEqual(k,3);self.assertEqual(len(set(c[:3])),3)
        self.assertEqual(minimum_reference(3,())[0],1)
        self.assertEqual(minimum_reference(0,()),(0,()))

    def test_adaptive_recovery_and_saturation_guard(self):
        u=({0,1},{0,1},{2},{3}); reorders=((0,1,2,3),(0,2,1,3))
        self.assertEqual(support_components(range(4),u),((0,1),(2,),(3,)))
        t=build_diagnostic_tree(u,reorders)
        for i in range(4):self.assertEqual(t.identify(lambda d:int(i in d.one)),(i,))
        t=build_diagnostic_tree(u,reorders,targets=('a','a','b','b'))
        self.assertEqual(len(t.nodes),1)
        m=ReversibleObservation((0,0,1,1),{},{});s=m.span()
        self.assertIsNone(compile_diagnostic(s,Diagnostic(0,(0,),(1,)),({0},{1}),((0,1),)))
        with self.assertRaises(SynthesisLimit):build_diagnostic_tree(({0},{0}),((0,1),))

    def test_recorder_noise_and_input_validation(self):
        self.assertAlmostEqual(parity_error(.1,2),.18)
        self.assertAlmostEqual(path_reliability(.1,(('C','C'),('C',))),.82*.9)
        self.assertEqual(parity_error(.5,0),0)
        with self.assertRaises(ValueError):ReversibleObservation((0,1),{'F':(0,0)},{'F':'F'})
        with self.assertRaises(ValueError):self.model().span().synthesize(16)

"""Small reproducible witnesses and negative controls from Gates 1--12."""
import unittest
from fractions import Fraction
from itertools import product
from rid_identity.capacity import compare_channels, capacity_quotient
from rid_identity.interpretation import affine_candidates, bind_history, sensor_accuracy, diagnose_tests
from rid_identity.constitution import internally_repairable, repair_chain, survival_kernel
from rid_identity.inheritance import preserves_profile, recovery_supports, communication_bits, causal_dependencies
from rid_identity.perspective import sensorimotor_profile, shared_roles, temporal_access, historical_transport
from rid_identity.abstraction import causal_quotient, minimal_abstractions, world_abstraction
from rid_identity._binary import inverse, compose, identity


class ObserverResearch(unittest.TestCase):
    def test_latent_capacity(self):
        self.assertEqual(compare_channels((0,0,1,1),(0,1,0,1)), 'incomparable')
        states = list(product(range(2), repeat=3))
        u = tuple(states.index((b,b,k)) for b,i,k in states)
        v = tuple(states.index((b,i,i)) for b,i,k in states)
        channels = tuple(tuple(x[k] for x in product(range(2), repeat=2)) for b,i,k in states)
        self.assertEqual(capacity_quotient(channels, (u,v)).depth_classes, (2,4,8))

    def test_history_binding_and_generalisation(self):
        for f in range(16):
            action_log = []; outcomes = []
            for tag, (x,a) in enumerate(product((0,1,2,4), range(2))):
                action_log.append((tag,x,a)); outcomes.append((tag,int(a == ((f & (x|8)).bit_count()%2))))
            self.assertEqual(affine_candidates(3,bind_history(action_log, reversed(outcomes))), (f,))
            law = tuple((f & (x|8)).bit_count()%2 for x in range(8))
            self.assertEqual(sensor_accuracy((law,), law, preparations=(3,5,6,7)), 1)
        self.assertEqual(len(affine_candidates(3, ((0,0),(1,0),(2,0),(3,0)))), 2)
        with self.assertRaises(ValueError):
            bind_history(((0,0,0),), ((1,1),))

    def test_provenance_and_diagnosis(self):
        laws = ((0,1),(1,0))
        self.assertEqual(sensor_accuracy(laws, (0,1)), Fraction(1,2))
        tests = tuple(tuple((m & x).bit_count()%2 for x in range(8)) for m in (1,2,4))
        self.assertEqual(diagnose_tests(tests,2)['optimal_survival_correct_key'], Fraction(1,2))
        self.assertTrue(diagnose_tests(tests,2,recharge=True)['guaranteed_observable_resolution'])
        self.assertEqual(diagnose_tests(tests,2,recharge=True)['optimal_survival_correct_key'], 1)
        self.assertEqual(diagnose_tests(tests[:1],2,recharge=True)['optimal_survival_correct_key'], Fraction(1,4))

    def test_repair_ambiguity_and_harmful_path(self):
        a,b = frozenset((0,1,3)),frozenset((0,2,3))
        rules = [(lost,s-{lost}) for s in (a,b) for lost in s]
        self.assertTrue(all(internally_repairable(s,rules) for s in (a,b,a|b)))
        chain = repair_chain(4,3,rules)
        self.assertEqual(chain[a][b],Fraction(1,6))
        self.assertIn(a,survival_kernel(chain,(frozenset(),)))
        harm = repair_chain(4,3,rules+[(2,{0,1})])
        self.assertNotIn(a,survival_kernel(harm,(frozenset(),)))

    def test_historical_inheritance(self):
        self.assertTrue(preserves_profile((0,1,1,0),(0,1,1,0)))
        self.assertFalse(preserves_profile((0,1,1,0),(0,0,1,1)))
        self.assertEqual(recovery_supports((3,2,4),(1,)), (frozenset((0,1)),))
        self.assertEqual(communication_bits((3,), (2,), (1,)), 1)
        self.assertIsNone(communication_bits((3,), (4,), (1,)))
        self.assertEqual(causal_dependencies((1,1),1), (frozenset({0}),)*2)

    def test_perspective_and_unity(self):
        g = (3,2); ident = identity(2)
        self.assertEqual(compose(g,inverse(g)),ident)
        self.assertEqual(sensorimotor_profile(ident,ident),sensorimotor_profile(g,inverse(g)))
        self.assertNotEqual(sensorimotor_profile(ident,ident,((2,1),)),sensorimotor_profile(g,inverse(g),((2,1),)))
        edges = ((0,1,(0,1,2)),(1,2,(0,1,2)),(0,2,(0,2,1)))
        self.assertEqual(shared_roles(3,3,edges),((0,0,0),))
        self.assertEqual(shared_roles(3,3,edges[:-1]+((0,2,(1,2,0)),)),())
        self.assertEqual(max(map(len,temporal_access(4,((0,1),(0,2),(1,3))))),3)
        self.assertEqual(max(map(len,temporal_access(4,((0,2),(1,3),(0,1))))),4)

    def test_reciprocal_cancellation(self):
        self.assertEqual(historical_transport((2,5,2),(7,)*3),(3,2,1,0))
        self.assertTrue(any(historical_transport((2,5,2),(d,)*5)==(3,2,2,2,2,2) for d in range(7)))
        self.assertEqual(historical_transport((3,6,7),(7,)*5),(3,)*6)

    def test_abstraction_ambiguity_and_extension(self):
        maps = tuple(tuple(x^m for x in range(4)) for m in (1,2,3))
        self.assertEqual(len(minimal_abstractions(4,maps)),3)
        self.assertEqual(causal_quotient((0,0,1,1),maps).depth_classes,(2,))
        self.assertEqual(causal_quotient((0,0,1,1),maps+((0,2,0,2),)).depth_classes,(2,4))

    def test_world_adapter(self):
        from rid_identity.dynamics import LocalLaw, World
        law = LocalLaw.compile(states=2,messages=2,max_degree=1,emit=lambda s:s,offer=lambda s:1,update=lambda s,h:int(bool(s or h[1])))
        world = World(law,2,((0,1),))
        states,q = world_abstraction(world, lambda s:s[1], (world.step,))
        self.assertEqual(len(states),4)
        self.assertEqual(q.depth_classes,(2,3))
        with self.assertRaises(ValueError):
            world_abstraction(world,lambda s:s,(world.step,),max_states=3)

    def test_unlabelled_boundary_and_recurrence(self):
        from rid_identity.constitution import history_feedback_roles
        def transition(x):
            a,b,c,d = ((x>>i)&1 for i in range(4))
            return (1-d) | ((1-(a|c))<<1) | ((1-(a|d))<<2) | ((1-(b|c))<<3)
        table = tuple(transition(x) for x in range(16))
        roles = ((0,1,3,2),(0,2,3,1))
        self.assertEqual(history_feedback_roles(table),roles)
        self.assertEqual(history_feedback_roles(table,recurrent=True),roles)
        dormant = tuple(((x>>2)&1) | ((x&1)<<1) | ((((x>>1)&1)&((x>>3)&1))<<2) for x in range(16))
        self.assertEqual(history_feedback_roles(dormant),((0,1,2,3),))
        self.assertEqual(history_feedback_roles(dormant,recurrent=True),())

    def test_recursive_provenance_and_ownership(self):
        from rid_identity.interpretation import provenance_candidates, local_effect
        routes = ((0,0),(0,1),(1,0),(1,1))
        self.assertEqual(provenance_candidates(routes,((0,7,(7,2)),(1,3,(3,3)))),routes[:2])
        self.assertEqual(provenance_candidates(routes,((0,7,(2,7)),(1,3,(5,3)))),((1,1),))
        self.assertEqual(local_effect((0,1,0),(1,1,1)),(1,0,1))

    def test_independent_matrix_audit(self):
        from rid_identity._binary import apply,rank
        for m in product(range(8), repeat=3):
            self.assertEqual(1<<rank(m),len({apply(m,x) for x in range(8)}))
            states = set(range(8)); observed=[3]
            for _ in range(3):
                states = {apply(m,x) for x in states}; observed.append(len(states).bit_length()-1)
            self.assertEqual(historical_transport(m,(7,)*3),tuple(observed))

    def test_independent_quotient_audit(self):
        for a in product(range(3), repeat=3):
            for b in product(range(3), repeat=3):
                outputs=(0,0,1); q=causal_quotient(outputs,(a,b))
                for i,j in product(range(3),repeat=2):
                    todo=[(i,j)]; seen=set(); equivalent=True
                    while todo:
                        x,y=todo.pop()
                        if (x,y) in seen:
                            continue
                        seen.add((x,y))
                        if outputs[x] != outputs[y]:
                            equivalent=False; break
                        todo.extend((t[x],t[y]) for t in (a,b))
                    self.assertEqual(q.partition[i]==q.partition[j],equivalent)

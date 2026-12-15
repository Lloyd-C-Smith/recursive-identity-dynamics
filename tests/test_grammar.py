import itertools
import unittest
from rid_identity.grammar import discover_grammar, GrammarLimit


class GrammarTests(unittest.TestCase):
    def setUp(self):
        self.states = tuple('wxyz')
        self.actions = ('p', 'q')
        self.maps = {'p': (1,0,3,2), 'q': (2,3,0,1)}
        self.data = [(s,(a,),self.states[self.maps[a][i]])
                     for i,s in enumerate(self.states) for a in self.actions]

    def test_relations_and_unseen_compositions(self):
        g = discover_grammar(self.states,self.actions,self.data)
        self.assertEqual(len(g.words),4)
        self.assertEqual(g.normal_form(('p','p')),())
        self.assertEqual(g.normal_form(('p','q')),g.normal_form(('q','p')))
        for n in range(8):
            for word in itertools.product(self.actions,repeat=n):
                for i,s in enumerate(self.states):
                    j=i
                    for a in word: j=self.maps[a][j]
                    self.assertEqual(g.possible_outcomes(s,word),(self.states[j],))

    def test_unknowns_and_revision(self):
        g=discover_grammar(self.states,self.actions,self.data[:-1])
        self.assertEqual(g.model_count,4)
        self.assertEqual(set(g.possible_outcomes(self.data[-1][0],self.data[-1][1])),set(self.states))
        self.assertNotEqual(g.normal_form(('q','q')),())
        g=discover_grammar(self.states,self.actions,self.data)
        self.assertEqual(g.model_count,1)
        self.assertEqual(g.normal_form(('q','q')),())

    def test_multistep_evidence_can_resolve_missing_primitive(self):
        data = self.data[:-1]+[('z',('q','p'),'w')]
        g=discover_grammar(self.states,self.actions,data)
        self.assertEqual(g.model_count,1)
        self.assertEqual(g.possible_outcomes('z',('q',)),('x',))

    def test_misleading_history_and_inconsistent_evidence(self):
        g=discover_grammar(self.states,self.actions,self.data)
        bad=('w',('p','q','p'),'w')
        self.assertEqual(len(g.validate([bad])['failures']),1)
        with self.assertRaises(ValueError):
            discover_grammar(self.states,self.actions,self.data+[bad])

    def test_limits_and_input_validation(self):
        with self.assertRaises(GrammarLimit):
            discover_grammar(self.states,self.actions,[],max_models=8)
        with self.assertRaises(GrammarLimit):
            discover_grammar(self.states,self.actions,self.data,max_classes=2)
        with self.assertRaises(ValueError):
            discover_grammar(self.states,self.actions,[('w','p','x')])
        with self.assertRaises(ValueError):
            discover_grammar(self.states,self.actions,[('w',(),'x')])

    def test_all_relabellings(self):
        for perm in itertools.permutations(self.states):
            p=dict(zip(self.states,perm))
            g=discover_grammar(perm,self.actions,[(p[s],w,p[t]) for s,w,t in self.data])
            self.assertEqual(len(g.words),4)
            self.assertEqual(g.normal_form(('q','q')),())
            self.assertEqual(g.possible_outcomes(p['w'],('p','q')),(p['z'],))

import itertools
import unittest

from rid_identity.memory import MemoryLimit, discover_memory
from examples.memory_lab import A, O, hidden, words


class MemoryTests(unittest.TestCase):
    def test_witness_disproves_observation_only_state(self):
        train = [(w, hidden(w)) for w in words(0, 3)]
        model = discover_memory(A, O, train)
        x, y, suffix = model.witness
        self.assertEqual(hidden(x), hidden(y))
        self.assertNotEqual(hidden(x+suffix), hidden(y+suffix))
        self.assertEqual(model.minimum_states, 3)
        self.assertEqual(len(model.models), 1)
        self.assertIsNone(model.diagnostic(max_depth=5))
        self.assertTrue(model.validate([(w, hidden(w)) for w in words(4,4)])['failures'])

    def test_model_expansion_and_discrimination(self):
        train = [(w, hidden(w)) for w in words(0, 3)]
        g = discover_memory(A, O, train)
        w, o, _ = g.validate([(w, hidden(w)) for w in words(4,4)])['failures'][0]
        train.append((w,o))
        g = discover_memory(A, O, train)
        self.assertEqual(g.minimum_states, 4)
        self.assertEqual(len(g.models), 16)
        with self.assertRaises(ValueError):
            g.grammar()
        for count in (8,4,2,1):
            q = g.diagnostic(max_depth=5)
            self.assertEqual(q['outcomes'], O)
            self.assertEqual(g.possible_outputs(q['word']), O)
            self.assertEqual(g.validate([(q['word'],hidden(q['word']))])['ambiguous'],1)
            train.append((q['word'], hidden(q['word'])))
            g = discover_memory(A,O,train)
            self.assertEqual(len(g.models),count)
        self.assertIsNone(g.diagnostic(max_depth=5))
        self.assertEqual(len(train),20)
        self.assertEqual(g.validate([(w,hidden(w)) for w in words(6,10)]),
                         dict(exact=1984,ambiguous=0,failures=()))
        grammar = g.grammar()
        self.assertEqual(grammar.normal_form(('flip','flip')),())
        self.assertEqual(grammar.normal_form(('read','read')),('read',))
        self.assertEqual(len(grammar.words),6)

    def test_all_two_state_transitions(self):
        # With unique outputs, every reachable two-state machine can be observed.
        for table in itertools.product(range(2),repeat=4):
            if table[:2] == (0,0):
                continue
            def observe(w):
                s = 0
                for a in w:
                    s = table[2*s+A.index(a)]
                return str(s)
            g = discover_memory(A,O,[(w,observe(w)) for w in words(0,2)])
            self.assertEqual(g.minimum_states,2)
            self.assertEqual(len(g.models),1)
            self.assertEqual(g.models[0].transitions,table)
            self.assertIsNone(g.witness)
            self.assertEqual(g.validate([(w,observe(w)) for w in words(3,6)])['exact'],120)

    def test_relabelling_and_input_order(self):
        train = [(w,hidden(w)) for w in words(0,4)]
        g = discover_memory(A,O,train)
        a = {'flip':'z','read':'a'}
        o = {'0':'on','1':'off'}
        def relabel(w): return tuple(a[x] for x in w)
        h = discover_memory(a.values(),o.values(),[(relabel(w),o[v]) for w,v in reversed(train)])
        self.assertEqual((g.minimum_states,len(g.models)),(h.minimum_states,len(h.models)))
        for w in words(0,6):
            self.assertEqual({o[v] for v in g.possible_outputs(w)},set(h.possible_outputs(relabel(w))))

    def test_budget_and_invalid_evidence(self):
        train = [(w,hidden(w)) for w in words(0,3)]
        with self.assertRaises(MemoryLimit): discover_memory(A,O,train,max_tables=10)
        with self.assertRaises(MemoryLimit): discover_memory(A,O,[((), '0'),(('flip',),'1')],max_models=1)
        with self.assertRaises(ValueError): discover_memory(A,O,train,max_states=2)
        with self.assertRaises(ValueError): discover_memory(A,O,[((), '0'),((), '1')])
        with self.assertRaises(ValueError): discover_memory(A,O,[(('bad',),'0')])
        with self.assertRaises(ValueError): discover_memory(A,O,[((), 'bad')])
        g = discover_memory(A,O,train)
        with self.assertRaises(MemoryLimit): g.diagnostic(max_depth=20)


if __name__ == '__main__':
    unittest.main()

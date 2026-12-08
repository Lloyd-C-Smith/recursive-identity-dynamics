import itertools
import unittest
from examples.memory_lab import A,O,hidden,words
from examples.revision_lab import family
from rid_identity.revision import learn_reset, diagnose
from rid_identity.memory import MemoryLimit


class RevisionTests(unittest.TestCase):
    def test_autonomous_revision_equal_budget(self):
        calls=[]
        def observe(word):
            calls.append(word)
            return hidden(word)
        active=learn_reset(A,O,observe,budget=20,max_depth=5)
        self.assertEqual(len(calls),len(set(calls)))
        self.assertEqual(len(calls),active.spent)
        self.assertEqual(active.spent,20)
        self.assertEqual(active.model.minimum_states,4)
        self.assertEqual(active.status,'budget_exhausted')
        self.assertEqual(sum(s.contradicted for s in active.steps),2)
        self.assertEqual(active.model.validate([(w,hidden(w)) for w in words(6,10)])['exact'],1984)
        passive=learn_reset(A,O,hidden,budget=20,max_depth=5,policy='coverage')
        self.assertEqual(passive.model.minimum_states,3)
        self.assertEqual(passive.model.validate([(w,hidden(w)) for w in words(6,10)])['exact'],1330)

    def test_unanimity_is_not_a_stop_rule(self):
        r=learn_reset(A,O,hidden,budget=20,max_depth=5)
        self.assertTrue(any(s.reason=='coverage' and s.contradicted for s in r.steps))
        self.assertTrue(any(s.states_after is not None and s.states_after>s.states_before>0 for s in r.steps))
        evil=lambda w: str(int(hidden(w)) ^ int(len(w)>5))
        self.assertEqual(r,learn_reset(A,O,evil,budget=20,max_depth=5))
        self.assertEqual(len(r.model.validate([(w,evil(w)) for w in words(6,10)])['failures']),1984)

    def test_bounds_and_rejected_models(self):
        r=learn_reset(A,O,hidden,budget=20,max_depth=5,max_states=2)
        self.assertEqual(r.status,'model_rejected')
        self.assertIsNone(r.model)
        self.assertTrue(r.steps[-1].contradicted)
        r=learn_reset(A,O,hidden,budget=20,max_depth=5,max_tables=1)
        self.assertEqual(r.status,'search_limit')
        self.assertIsNone(r.model)
        r=learn_reset(A,O,hidden,budget=0)
        self.assertEqual(r.spent,0)
        self.assertIsNone(r.model)
        r=learn_reset(A,O,hidden,budget=20,max_depth=1)
        self.assertEqual((r.status,r.spent),('menu_exhausted',3))
        with self.assertRaises(MemoryLimit): learn_reset(A,O,hidden,budget=2,max_depth=20)
        with self.assertRaises(ValueError): learn_reset(A,O,hidden,budget=-1)
        with self.assertRaises(ValueError): learn_reset(A,O,lambda w:'?',budget=1)
        with self.assertRaises(ValueError): learn_reset(A,O,hidden,budget=1,max_states=0)

    def test_fault_attribution_and_channel_ablation(self):
        models=family()
        for target,table in models.items():
            for queries,count in [(('ordinary',),4),(('ordinary','calibrate'),2),
                                  (('ordinary','calibrate','anchor'),1)]:
                r=diagnose(models,queries,table.__getitem__,budget=3)
                self.assertEqual(len(r.compatible),count)
                self.assertIn(target,r.compatible)
                self.assertEqual(r.status,'unique_in_family' if count==1 else 'indistinguishable_in_menu')
                self.assertEqual(len(r.observations),len(queries))
            r=diagnose(models,tuple(table),table.__getitem__,budget=1)
            self.assertEqual(r.status,'budget_exhausted')
        r=diagnose(models,('ordinary',),lambda q:'?',budget=1)
        self.assertEqual(r.status,'rejected')
        self.assertEqual(r.compatible,())

    def test_diagnosis_does_not_privilege_labels(self):
        models=family()
        renamed={str(i):m for i,m in enumerate(reversed(list(models.values())))}
        for table in models.values():
            q=tuple(table)
            self.assertEqual(diagnose(models,q,table.__getitem__,budget=3).observations,
                             diagnose(renamed,q,table.__getitem__,budget=3).observations)
        with self.assertRaises(ValueError): diagnose({'x':{}},('q',),lambda q:'a',budget=1)


if __name__=='__main__':
    unittest.main()

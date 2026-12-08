import itertools
import tempfile
import unittest
from pathlib import Path

from rid_identity.relational import Engine, operation_roles, reflexive_predictions


class RelationalTests(unittest.TestCase):
    def test_persistence_isolation_and_conflicting_retries(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'evidence.db'
            with Engine(p, 'a') as e, Engine(p, 'b') as b:
                self.assertEqual(e.history(), [])
                original = e.observe('q', 'yes', event_id='x')
                self.assertEqual(e.observe('q', 'yes', event_id='x'), original)
                with self.assertRaises(ValueError):
                    e.observe('q', 'no', event_id='x')
                self.assertEqual(b.history(), [])
            with Engine(p, 'a') as e:
                self.assertEqual(e.history(), [original])
                changed = e.history()
                changed[0]['outcome'] = 'no'
                self.assertEqual(e.history(), [original])

    def test_audit_preserves_ambiguity_and_uses_new_evidence(self):
        models = {'a': {'seen':'0','probe':'0'}, 'b': {'seen':'0','probe':'1'}}
        with Engine() as e:
            e.observe('seen','0')
            r = e.audit(models)
            self.assertEqual(r['compatible'], ['a','b'])
            self.assertIsNone(r['predictions']['probe']['agreed'])
            self.assertEqual(r['diagnostics'], ['probe'])
            e.observe('probe','1',event_id='e')
            r = e.audit(models)
            self.assertEqual(r['compatible'], ['b'])
            self.assertEqual(r['rejected'], {'a':['e']})
            self.assertEqual(r['predictions']['probe']['agreed'],'1')
            e.observe('probe','0')
            r = e.audit(models)
            self.assertEqual(r['compatible'], [])
            self.assertEqual(r['inconsistent_queries'], ['probe'])

    def test_missing_predictions_do_not_create_certainty(self):
        with Engine() as e:
            e.observe('q','0')
            r = e.audit({'a':{'q':'0','probe':'1'}, 'b':{'other':'1'}})
            self.assertEqual(r['compatible'], ['a','b'])
            self.assertEqual(r['uncovered_evidence']['b'], ['q'])
            self.assertEqual(r['predictions']['probe']['unknown'], ['b'])
            self.assertIsNone(r['predictions']['probe']['agreed'])
            self.assertEqual(r['diagnostics'], [])

    def test_reciprocity_is_candidate_only_and_missing_is_unknown(self):
        with Engine() as e:
            zero = dict(a='0',b='0',c='0')
            for _ in range(2):
                e.probe('world','a',zero,dict(zero,a='1'),zero,dict(zero,b='1'))
                e.probe('world','b',zero,dict(zero,b='1'),zero,dict(zero,a='1'))
            r = e.causal_report('world')
            self.assertEqual(r['identity'],'not_determined')
            self.assertEqual([g['members'] for g in r['reciprocal_candidates']], [['a','b']])
            statuses = {(x['source'],x['destination']):x['status'] for x in r['coverage']}
            self.assertEqual(statuses['c','a'],'untested')
            self.assertEqual(statuses['a','c'],'below_threshold')
            self.assertEqual(e.causal_report('world',min_trials=3)['reciprocal_candidates'],[])
            self.assertEqual(e.causal_report('different')['variables'],[])
            with self.assertRaises(ValueError):
                e.probe('world','a',zero,dict(zero,b='1'),zero,zero)
            with self.assertRaises(ValueError):
                e.probe('world','a',zero,dict(zero,a='1'),zero,{'a':'0'})

    def test_operation_roles_relabel_equivariantly(self):
        labels = 'abcd'
        for perm in itertools.permutations(labels):
            p = dict(enumerate(perm))
            op = {p[i]:{p[j]:p[i^j] for j in range(4)} for i in range(4)}
            r = operation_roles(op)
            self.assertTrue(r['associative'])
            self.assertEqual(r['identity_elements'],[p[0]])
            self.assertEqual(r['unique_roles'],[p[0]])
            self.assertEqual(r['automorphism_count'],6)
            self.assertEqual({frozenset(c) for c in r['orbits']},
                             {frozenset([p[0]]),frozenset(perm[1:])})
        with self.assertRaises(ValueError):
            operation_roles({'a':{'a':'b'}})

    def test_all_small_reflexive_maps(self):
        for n in range(1,5):
            symbols = tuple(map(str,range(n)))
            for values in itertools.product(symbols, repeat=n):
                table = dict(zip(symbols,values))
                fixed = sorted(q for q in table if table[q]==q)
                r = reflexive_predictions(table)
                self.assertEqual(r['fixed_points'],fixed)
                self.assertEqual(r['status'], ['impossible','unique'][len(fixed)] if len(fixed)<2 else 'ambiguous')
        with self.assertRaises(ValueError):
            reflexive_predictions({'a':'b'})


if __name__ == '__main__':
    unittest.main()

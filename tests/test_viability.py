import unittest
from fractions import Fraction
from rid_identity.viability import fit_self_model, survival_plan, audit_self_model


def fixture():
    rows = {}
    for tag in ('a', 'b', 'c', 'd'):
        for kind in ('stable', 'fragile', 'pre_left', 'pre_right'):
            rows[kind+'_'+tag] = {}
            for a in ('left', 'right', 'wait'):
                if kind == 'stable':
                    dest, p = 'stable', 98
                elif kind == 'fragile':
                    dest, p = 'fragile', 55
                else:
                    dest, p = ('stable' if a == kind[4:] else 'fragile'), 98
                rows[kind+'_'+tag][a] = {dest+'_'+tag: p*1000, 'failed': (100-p)*1000}
    return rows


class ViabilityTests(unittest.TestCase):
    def test_discovery_and_delayed_risk(self):
        model = fit_self_model(fixture())
        self.assertEqual(len(model.blocks), 5)
        self.assertEqual(model.empirical_defect, 0)
        self.assertEqual(model.block_of('pre_left_a'), model.block_of('pre_left_b'))
        self.assertNotEqual(model.block_of('pre_left_a'), model.block_of('pre_right_a'))
        costs = {'left': 1, 'right': 1, 'wait': 0}
        plan = survival_plan(model, horizon=6, budget=1, costs=costs)
        self.assertAlmostEqual(plan['survival']['pre_left_a'], .98**6)
        self.assertEqual(plan['policy'][6, 1, model.block_of('pre_left_a')], 'left')
        self.assertEqual(plan['policy'][6, 1, model.block_of('pre_right_a')], 'right')
        self.assertEqual(plan['survival']['failed'], 0)
        self.assertEqual(survival_plan(model, horizon=0, budget=0, costs=costs)['survival']['failed'], 0)

    def test_approximate_and_audit(self):
        rows = {'a': {'wait': {'a': 990, 'failed': 10}}, 'b': {'wait': {'b': 980, 'failed': 20}}}
        model = fit_self_model(rows, tolerance=.02)
        self.assertEqual(len(model.blocks), 2)
        self.assertEqual(model.empirical_defect, Fraction(1, 100))
        audit = audit_self_model(model, rows, horizon=5)
        self.assertGreaterEqual(audit['row_tv_bound'], .01)
        self.assertAlmostEqual(audit['survival_error_bound'], 1-(1-audit['row_tv_bound'])**5)
        self.assertEqual(audit_self_model(model, rows, horizon=0)['survival_error_bound'], 0)
        self.assertLessEqual(abs(.99**5-.98**5), audit['survival_error_bound'])

    def test_validation(self):
        model = fit_self_model(fixture())
        with self.assertRaises(ValueError):
            model.block_of('unknown')
        with self.assertRaises(ValueError):
            fit_self_model({'a': {'wait': {'a': 0}}})
        with self.assertRaises(ValueError):
            fit_self_model({'a': {'wait': {'unknown': 1}}})
        with self.assertRaises(ValueError):
            fit_self_model({'a': {'wait': {'a': True}}})
        with self.assertRaises(ValueError):
            audit_self_model(model, {'a': {'wait': {'a': 1}}}, horizon=1)
        with self.assertRaises(ValueError):
            survival_plan(model, horizon=1, budget=0, costs={'left': 0})


if __name__ == '__main__':
    unittest.main()

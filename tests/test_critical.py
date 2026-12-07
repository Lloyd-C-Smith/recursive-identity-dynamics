"""RID 4.1 acceptance tests based on the physical-observer gates."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from rid_identity import Identity, EventConflictError, VersionConflictError, InvalidTransitionError
from rid_identity.calibration import normalized, change_bounds
from rid_identity import _predictive as predictive

FIXTURES = Path(__file__).parent / 'fixtures'


def binary(rows, cost=1):
    return {'cost': {'shots': cost}, 'likelihoods': {
        k: {'yes': p, 'no': 1-p} for k,p in rows.items()}}


class CriticalTests(unittest.TestCase):
    def setUp(self):
        self.agent = Identity(':memory:')
        self.addCleanup(self.agent.close)
        self.me = self.agent.science
        self.me.configure({'health': .8})

    def test_bistable_physics_replay_all_orders(self):
        data = json.loads((FIXTURES/'bistable_boundary.json').read_text())
        names = data['signals']
        for order in data['orders']:
            with Identity(':memory:') as a:
                me=a.science; me.configure({'catalyst':.5,'boundary':.7})
                for i in order:
                    b,v=data['training'][i]
                    r=me.learn('reactor','relax',dict(zip(names,b)),dict(zip(names,v)))
                    self.assertFalse(r['changed'])
                ctx=me.snapshot()['contexts']['reactor']
                self.assertEqual(len(ctx['actions']['relax']['samples']),49)
                f=predictive.fit(ctx['actions']['relax']['samples'],ctx['signals'])
                self.assertEqual(f['selected']['family'],'local')
                labels=[]
                for i in range(24):
                    for j in range(24):
                        state=dict(zip(names,((i+.5)/24,(j+.5)/24)))
                        p=predictive.prediction(f,state,ctx['signals'])['prediction']
                        labels.append('1' if p['catalyst']>.5 and p['boundary']>.7 else '0')
                self.assertEqual(sum(x==y for x,y in zip(labels,data['test_labels'])),553)
                self.assertEqual(me.predict('reactor','relax',dict(zip(names,[.5,.5])))['family'],'local')

    def test_matched_revision_preserves_retired_models(self):
        for _ in range(5):
            self.me.learn('A','fix',{'health':.1},{'health':.9})
        first=self.me.learn('A','fix',{'health':.1},{'health':.1})
        self.assertTrue(first['suspect']);self.assertFalse(first['changed'])
        second=self.me.learn('A','fix',{'health':.1},{'health':.1})
        self.assertTrue(second['changed'])
        ctx=self.me.snapshot()['contexts']['A']
        self.assertEqual(ctx['revision'],1)
        self.assertEqual(ctx['retired'][0]['revision'],0)
        self.assertEqual(len(ctx['retired'][0]['actions']['fix']['samples']),6)
        self.assertEqual(len(self.me.history()),8)

    def test_nonrepeat_and_inconsistent_surprises_do_not_confirm_change(self):
        for _ in range(5):self.me.learn('A','fix',{'health':.1},{'health':.9})
        self.assertTrue(self.me.learn('A','fix',{'health':.1},{'health':.1})['suspect'])
        self.assertFalse(self.me.learn('A','fix',{'health':.1},{'health':.4})['changed'])
        self.assertFalse(self.me.learn('A','fix',{'health':.2},{'health':.0})['changed'])
        self.assertEqual(self.me.assess('A',{'health':.1})['revision'],0)

    def test_task_relevance_original_observer_benchmark(self):
        pairs=[(t,c) for t in (0,1) for c in (0,1)]
        p={f'{t}{c}':(.8 if c else .2)/2 for t,c in pairs}
        ex={'read_history':binary({f'{t}{c}':float(t) for t,c in pairs}),
            'check_calibration':binary({f'{t}{c}':.9 if c else .1 for t,c in pairs})}
        util={f'respond{r}':{f'{t}{c}':.98 if r==c else .65 for t,c in pairs} for r in (0,1)}
        self.me.define_study('obs',p,ex,{'shots':1})
        self.assertEqual(self.me.recommend_experiment('obs',list(ex))['experiment'],'read_history')
        d=self.me.recommend_experiment('obs',list(ex),objective='utility',utilities=util)
        self.assertEqual(d['experiment'],'check_calibration')
        self.assertAlmostEqual(d['stop_value'],.914)
        self.assertAlmostEqual(d['value'],.947)
        r=self.me.record_experiment(d['event_id'],'yes')
        self.assertEqual(r['remaining'],{'shots':0})

    def test_nested_observer_exact_lookahead(self):
        data=json.loads((FIXTURES/'nested_observer.json').read_text())
        ex=data['likelihoods'];p={k:.25 for k in next(iter(ex.values()))['likelihoods']}
        for b in (2,4,6):
            self.me.define_study(str(b),p,ex,{'units':b})
            d=self.me.design_experiment(str(b),list(ex),horizon=b,objective='identify')
            self.assertAlmostEqual(d['value'],data['budgets'][str(b)]['optimal'],places=10)
            self.assertGreater(d['value'],data['budgets'][str(b)]['rid'])
        self.assertIsNone(self.me.design_experiment('2',[])['experiment'])

    def test_lookahead_permits_no_immediate_utility_gain(self):
        # XOR target: neither bit alone helps, two distinct checks identify it.
        p={k:.25 for k in ['00','01','10','11']}
        ex={'first':binary({k:float(k[0]) for k in p}),'second':binary({k:float(k[1]) for k in p})}
        u={str(d):{k:float((int(k[0])^int(k[1]))==d) for k in p} for d in (0,1)}
        self.me.define_study('xor',p,ex,{'shots':2})
        self.assertIsNone(self.me.design_experiment('xor',list(ex),objective='utility',utilities=u)['experiment'])
        d=self.me.recommend_experiment('xor',list(ex),objective='utility',horizon=2,utilities=u)
        self.assertAlmostEqual(d['value'],1)
        self.me.record_experiment(d['event_id'],'yes')
        r=self.me.recommend_experiment('xor',list(ex),objective='utility',horizon=2,utilities=u)
        self.assertNotEqual(r['experiment'],d['experiment']);self.assertAlmostEqual(r['value'],1)
        self.me.record_experiment(r['event_id'],'no')
        self.assertIsNone(self.me.design_experiment('xor',list(ex),objective='utility',horizon=2,utilities=u)['experiment'])

    def test_robust_oscillation_design_original_frequency_family(self):
        p={'conserved':.5,**{f'm{i}':.5/8 for i in range(1,9)}}
        ex={f't{j}':binary({'conserved':0,**{f'm{i}':math.sin(math.pi*i*j/9)**2 for i in range(1,9)}}) for j in range(1,9)}
        self.me.define_study('freq',p,ex,{'shots':1})
        r=self.me.robust_design('freq',list(ex),['conserved'])
        self.assertAlmostEqual(r['lower_bound'],.5625,places=10)
        self.assertAlmostEqual(r['upper_bound'],.5625,places=10)
        self.assertAlmostEqual(sum(r['mixture'].values()),1)
        v=self.me.snapshot()['version']
        d=self.me.recommend_experiment('freq',list(ex),objective='detect',nulls=['conserved'],draw=.3,event_id='robust')
        self.assertIn(d['experiment'],r['mixture']);self.assertEqual(d['version'],v+1)
        self.assertEqual(self.me.recommend_experiment('freq',list(ex),objective='detect',nulls=['conserved'],draw=.3,event_id='robust'),d)
        self.me.record_experiment(d['event_id'],'yes')
        self.assertEqual(self.me.study('freq')['remaining'],{'shots':0})
        self.assertIsNone(self.me.recommend_experiment('freq',list(ex),objective='detect',nulls=['conserved'],draw=.3)['experiment'])

    def test_robust_composite_null_and_budget(self):
        p={k:.25 for k in ['n1','n2','a','b']}
        ex={'x':binary({'n1':0,'n2':0,'a':1,'b':0}),'y':binary({'n1':0,'n2':0,'a':0,'b':1}),
            'unsafe':binary({'n1':0,'n2':.1,'a':1,'b':1}),
            'expensive':binary({'n1':0,'n2':0,'a':1,'b':1},2)}
        self.me.define_study('mix',p,ex,{'shots':1})
        r=self.me.robust_design('mix',list(ex),['n1','n2'])
        self.assertAlmostEqual(r['lower_bound'],.5,places=3);self.assertAlmostEqual(r['upper_bound'],.5,places=3)
        self.assertNotIn('unsafe',r['mixture']);self.assertNotIn('expensive',r['mixture'])
        self.assertIsNone(self.me.recommend_experiment('mix',['unsafe'],objective='detect',nulls=['n1','n2'],draw=.1)['experiment'])

    def test_model_equivalence_and_claims(self):
        p={'decline':.25,'same':.25,'rise':.5}
        ex={'routine':binary({k:.566 for k in p}),'trusted':binary({'decline':1,'same':0,'rise':0})}
        self.me.define_study('gauge',p,ex,{'shots':1})
        self.assertEqual(self.me.equivalent_models('gauge',['routine'])['classes'],[['decline','rise','same']])
        self.assertFalse(self.me.equivalent_models('gauge',list(ex))['identifiable'])
        self.assertFalse(self.me.claim_bounds('gauge',{'decline':0,'same':.5,'rise':1})['invariant'])
        self.assertTrue(self.me.claim_bounds('gauge',{k:1 for k in p})['invariant'])
        d=self.me.recommend_experiment('gauge',list(ex),objective='identify',horizon=1)
        self.me.record_experiment(d['event_id'],'yes')
        self.assertTrue(self.me.claim_bounds('gauge',{'decline':0,'same':.5,'rise':1})['invariant'])
        self.assertEqual(self.me.equivalent_models('gauge',[])['classes'],[['decline']])

    def test_logically_possible_hypothesis_not_erased_by_underflow(self):
        p={'rare':.5,'likely':.5};ex={'probe':binary({'rare':1e-250,'likely':1.})}
        self.me.define_study('underflow',p,ex,{'shots':3})
        for _ in range(3):
            # Use information selection when possible, then directly set up a
            # pure helper check for underflow (a rational policy may abstain).
            d=self.me.recommend_experiment('underflow',['probe'])
            if d['experiment'] is None:break
            self.me.record_experiment(d['event_id'],'yes')
        from rid_identity._design import claims
        s=self.me.study('underflow');s['log_weights']={'rare':-1000.,'likely':0.}
        self.assertEqual(claims(s,{'rare':0.,'likely':1.})['minimum'],0.)

    def test_contradicted_family_cannot_certify_claim(self):
        ex={'test':{'cost':{'shots':1},'likelihoods':{'a':{'a':1.,'b':0.,'other':0.},'b':{'a':0.,'b':1.,'other':0.}}}}
        self.me.define_study('fail',{'a':.5,'b':.5},ex,{'shots':1})
        d=self.me.recommend_experiment('fail',['test'],objective='identify')
        self.me.record_experiment(d['event_id'],'other')
        self.assertTrue(self.me.claim_bounds('fail',{'a':1,'b':1})['contradicted'])
        self.assertFalse(self.me.claim_bounds('fail',{'a':1,'b':1})['invariant'])
        self.assertIsNone(self.me.design_experiment('fail',['test'])['experiment'])

    def test_validation_and_atomic_retry(self):
        p={'a':.5,'b':.5};ex={'t':binary({'a':1,'b':0})}
        self.me.define_study('valid',p,ex,{'shots':1})
        v=self.me.snapshot()['version']
        for kw in [{'objective':'utility','utilities':{'do':{'a':1}}},{'objective':'detect','nulls':['a'],'draw':1},
                   {'objective':'detect','nulls':['a'],'draw':.1,'horizon':2},{'objective':'identify','horizon':9}]:
            with self.assertRaises(ValueError):self.me.recommend_experiment('valid',['t'],**kw)
        self.assertEqual(self.me.snapshot()['version'],v)
        d=self.me.recommend_experiment('valid',['t'],objective='identify',event_id='choose')
        self.assertEqual(self.me.recommend_experiment('valid',['t'],objective='identify',event_id='choose'),d)
        with self.assertRaises(EventConflictError):self.me.recommend_experiment('valid',['t'],objective='information',event_id='choose')

    def test_reopen_and_stale_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'rid.sqlite3';p={'a':.5,'b':.5};ex={'t':binary({'a':.9,'b':.1})}
            with Identity(path) as a:
                m=a.science;sid=m.configure({'health':.8})['self_id'];m.define_study('s',p,ex,{'shots':2})
                d=m.recommend_experiment('s',['t'],objective='identify',horizon=2)
                other=m.recommend_experiment('s',['t'],objective='identify')
            with Identity(path) as a:
                m=a.science;self.assertEqual(m.snapshot()['self_id'],sid)
                m.record_experiment(d['event_id'],'yes')
                with self.assertRaises(VersionConflictError):m.record_experiment(other['event_id'],'yes')
                self.assertEqual(m.study('s')['remaining'],{'shots':1})


class CalibrationTests(unittest.TestCase):
    def test_original_ambiguity_and_stability(self):
        b=normalized(.59,.2,.8);a=normalized(.566,.2,.8)
        r=change_bounds(b,a,reference_error=.05,reference_drift=.05)
        self.assertAlmostEqual(r['minimum_decline'],-.012)
        self.assertAlmostEqual(r['maximum_decline'],.088)
        self.assertEqual(r['direction'],'undetermined')
        r=change_bounds(b,a,reference_error=.05,reference_drift=0)
        self.assertAlmostEqual(r['minimum_decline'],.036);self.assertEqual(r['direction'],'decrease')

    def test_interval_uncertainty_and_reverse(self):
        r=change_bounds((.64,.66),(.60,.62),reference_error=.05,reference_drift=.03)
        self.assertAlmostEqual(r['minimum_decline'],.93*.02-.03)
        self.assertAlmostEqual(r['maximum_decline'],.97*.06+.03)
        a=change_bounds(.4,.7,reference_error=.05,reference_drift=.03)
        b=change_bounds(.7,.4,reference_error=.05,reference_drift=.03)
        self.assertAlmostEqual(a['minimum_decline'],-b['maximum_decline']);self.assertEqual(a['direction'],'increase')

    def test_reference_extrema_by_corner_enumeration(self):
        import random
        rng=random.Random(2026)
        for _ in range(128):
            e=rng.uniform(0,.49);d=rng.uniform(0,e);b,a=rng.random(),rng.random()
            # Vertices of the paired-anchor polygon in [0,e]^2 with drift <=d.
            vertices=[(0,0),(0,d),(d,0),(e,e),(e,e-d),(e-d,e)]
            vals=[(1-b)*l0+b*(1-e+h0)-(1-a)*l1-a*(1-e+h1)
                  for l0,l1 in vertices for h0,h1 in vertices]
            r=change_bounds(b,a,reference_error=e,reference_drift=d)
            self.assertAlmostEqual(r['minimum_decline'],min(vals),places=12)
            self.assertAlmostEqual(r['maximum_decline'],max(vals),places=12)

    def test_invalid_inputs(self):
        for args in [(.5,.5,.1,.2),(.5,.5,.5,0),((.8,.2),.5,.1,0)]:
            with self.assertRaises(ValueError):change_bounds(args[0],args[1],reference_error=args[2],reference_drift=args[3])
        with self.assertRaises(ValueError):normalized(.8,.1,.7)


if __name__=='__main__':unittest.main()

"""Reproduce the conservative ring experiments using the reversible observation engine.

Run with --full-audit to execute every diagnostic on all 35 configurations of
its candidate schedules. Default uses the exact span certificate, plus direct
physical executions on selected nodes; no archived decision tree is required.
"""
from collections import Counter, defaultdict
from itertools import combinations, permutations
from statistics import mean, median
import json
import sys
from rid_identity.constructive import ReversibleObservation, space_from_words, path_reliability
from rid_identity.prospective import prospective_profiles, preserves_equivalence, historical_conflicts, minimum_reference
from rid_identity.diagnostics import Diagnostic, build_diagnostic_tree, compile_diagnostic


def ring():
    orders = tuple(permutations(range(1, 7)))
    states = tuple(x for x in range(128) if x.bit_count() == 4)
    idx = {x:i for i,x in enumerate(states)}; n = len(states)
    starts = tuple(idx[65 | sum(1<<i for i in p)] for p in combinations(range(2,6),2))
    def swap(x,i,j):
        return x ^ ((((x>>i)^(x>>j))&1)*((1<<i)|(1<<j)))
    def sweep(x,o):
        for i in o:
            if x>>i&1:
                x = swap(x,(i-1)%7,(i+1)%7)
        return x
    maps = {a:[] for a in 'FRT'}
    forward = []
    for k,o in enumerate(orders):
        f = tuple(idx[sweep(x,o)] for x in states); forward.append(f)
        maps['F'].extend(k*n+i for i in f)
        maps['R'].extend(k*n+idx[sweep(x,o[::-1])] for x in states)
        maps['T'].extend(k*n+idx[swap(x,1,6)] for x in states)
    model = ReversibleObservation(tuple(x&1 for _ in orders for x in states),maps,
        {'F':'R','R':'F','T':'T'},{'F':6,'R':6,'T':1,'C':1})
    order_index = {o:i for i,o in enumerate(orders)}
    reorderings = tuple(tuple(order_index[tuple(o[i-1] for i in j)] for o in orders) for j in orders)
    menu = (reorderings[0], *(t for j,t in zip(orders,reorderings)
            if sum(j[i]>j[k] for i in range(6) for k in range(i+1,6)) == 1))
    return model,tuple(forward),reorderings,menu,starts,n


def run(full_audit=False):
    model, forward, reorderings, menu, starts, n = ring()
    quotient, partition = model.quotient()
    assert len(quotient.readout) == 3036
    profiles = tuple(tuple(partition[s*n+i] for i in starts) for s in range(720))
    points = tuple(sorted({i for p in profiles for i in p})); ix={c:i for i,c in enumerate(points)}
    supports = tuple(frozenset(ix[i] for i in p) for p in profiles)
    assert len(set(profiles)) == 258 and len(set(supports)) == 174 and len(points) == 1041
    assert len(set(forward)) == 258
    assert len(set(prospective_profiles(forward,reorderings))) == 720
    assert sum(preserves_equivalence(forward,t) for t in reorderings) == 2
    edges = historical_conflicts(profiles,supports,reorderings,retained=profiles)
    assert len(edges) == 26 and minimum_reference(720,edges)[0] == 2
    def words(w=(), depth=11):
        yield w
        if depth:
            for a in 'FRT':
                if not w or a != model.inverses[w[-1]]:
                    yield from words(w+(a,),depth-1)
    library = sorted(words(),key=lambda w:(1+2*model.cost(w),len(w),w))
    space = space_from_words(quotient,points,library,stop_rank=len(points))
    # Full projected rank proves every function on these classes is reachable.
    uniform = []
    for f in range(64):
        assignments = {}; ok = True
        for p in profiles:
            for j,c in enumerate(p):
                b = f>>j&1
                if assignments.setdefault(c,b) != b:
                    ok = False; break
            if not ok: break
        if ok: uniform.append(f)
    assert len(uniform) == 16
    # Each implementation independently supports all functions of its six
    # preparations, but one uniform protocol can realize only sixteen.
    assert all(len(set(p)) == 6 for p in profiles)
    # In each ambiguous context the old labelled profile, known reordering
    # and fresh unlabelled profile are available. Resolve the remaining two
    # possible target profiles with one compiled, preparation-independent bit.
    cells = pair_events = conditional_checks = 0
    selected_costs = []
    for t in reorderings:
        groups = defaultdict(list)
        for s in range(720):
            groups[profiles[s],supports[t[s]]].append(t[s])
        for g in groups.values():
            possible = sorted({profiles[s] for s in g})
            if len(possible) == 1:
                continue
            assert len(possible) == 2
            left = tuple(s for s in g if profiles[s] == possible[0])
            right = tuple(s for s in g if profiles[s] != possible[0])
            cells += 1; pair_events += len(left)*len(right)
            costs=[]
            for j in range(1,len(menu)):
                d=Diagnostic(j,left,right)
                ws=compile_diagnostic(space,d,supports,menu)
                assert ws is not None
                p=model.compile(ws)
                costs.append(model.cost(p))
                for b,candidates in enumerate((left,right)):
                    for s in candidates:
                        for i in starts:
                            start=menu[j][s]*n+i
                            assert model.execute(p,start) == (start,b)
                            conditional_checks+=1
            selected_costs.append(min(costs))
    assert (cells,pair_events,conditional_checks) == (80,96,5280)
    results = {'macro_maps':len(set(forward)),'prospective_profiles':720,
        'projected_rank':space.rank,'uniform_functions':len(uniform),'reference_edges':len(edges),
        'conditional_cells':cells,'conditional_bits':1,'conditional_checks':conditional_checks,
        'conditional_median_shared_cost':median(selected_costs)}
    for name,targets in [('physical',None),('functional',profiles)]:
        tree = build_diagnostic_tree(supports,menu,targets=targets)
        programs = []; original_costs=[]; checks=0
        for j,d in enumerate(tree.nodes):
            ws=compile_diagnostic(space,d,supports,menu)
            assert ws is not None
            p=model.compile(ws); original=model.compile(ws,shared=False)
            programs.append(p);original_costs.append(model.cost(original))
            # Exact partial specification check independent of tree construction.
            mask=0; vectors=dict(zip(space.words,space.vectors))
            for w in ws: mask ^= vectors[w]
            for b,g in enumerate((d.zero,d.one)):
                for s in g:
                    t=menu[d.reordering][s]
                    assert all(mask>>i&1 == b for i in supports[t])
                    if full_audit or j in (0,len(tree.nodes)-1):
                        for i in range(n):
                            start=t*n+i; end,bit=model.execute(p,start)
                            assert end == start
                            if i in starts: assert bit == b
                            checks+=1
        paths=[];old_paths=[];prob=[]
        for s in range(720):
            ref=tree.root; ps=[]; old=0
            while isinstance(ref,int):
                d=tree.nodes[ref];ps.append(programs[ref]);old+=original_costs[ref]
                ref=tree.branches[ref][int(s in d.one)]
            assert s in ref
            if targets is not None: assert all(targets[t]==targets[s] for t in ref)
            else: assert ref == (s,)
            paths.append(sum(model.cost(p) for p in ps));old_paths.append(old)
            prob.append(path_reliability(.001,ps))
        hist=dict(Counter(tree.depths))
        assert max(hist)==(10 if name=='physical' else 9)
        assert len(tree.nodes)==(719 if name=='physical' else 257)
        results[name]={'nodes':len(tree.nodes),'depths':hist,'mean_shared_cost':mean(paths),
            'mean_separate_cost':mean(old_paths),'recorder_noise_success_at_0.001':mean(prob),
            'direct_restoration_checks':checks}
    # Restore the original clock order as a positional permutation; its physical
    # implementation and cost are outside the model.
    for t in menu:
        assert all(t[t[s]] == s for s in range(720))
    return results


if __name__ == '__main__':
    print(json.dumps(run('--full-audit' in sys.argv),indent=2))

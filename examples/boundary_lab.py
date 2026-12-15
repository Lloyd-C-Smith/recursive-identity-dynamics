"""Exact product decomposition, access-policy controls and observational aliasing."""
from itertools import permutations, product
from collections import Counter
from rid_identity.boundaries import discover_boundaries, from_memory
from rid_identity.memory import discover_memory


def translations(n, masks):
    labels = tuple(map(str, range(n)))
    return labels, {str(mask): {str(s):str(s^mask) for s in range(n)} for mask in masks}


def counts(r):
    c = r['cuts']
    return len(c), sum(x['primitive_selective'] for x in c), sum(x['composed_selective'] for x in c)


def words(actions, depth):
    return [w for k in range(depth+1) for w in product(actions, repeat=k)]


def run():
    for n,masks in [(4,(1,2)),(4,(1,2,3)),(8,(1,2,4)),(8,tuple(range(1,8)))]:
        s,t=translations(n,masks)
        r=discover_boundaries(s,t)
        print(f'{n} states, {len(masks)} translation primitives:',counts(r), 'classes',r['transformation_classes'])
    s,t=translations(4,(1,2))
    t['couple']={str(i):str(i ^ (2 if i&1 else 0)) for i in range(4)}
    print('Coupled control:', counts(discover_boundaries(s,t)))
    # A two-state irreducible single toggle is not assigned an individual.
    print('Two-state toggle:', counts(discover_boundaries(*translations(2,(1,)))))
    # Recover the entire 4-state transition model using only a binary observable.
    A=('a','b'); O=('0','1')
    def observe(w, alias=False):
        state=0
        for a in w:
            state ^= 1 if a=='a' else 2
        return str(state.bit_count()%2 if alias else int(state==3))
    for alias in (False,True):
        train=[(w,observe(w,alias)) for w in words(A,4)]
        g=discover_memory(A,O,train)
        held=[(w,observe(w,alias)) for w in words(A,9) if len(w)>=5]
        print('Parity-only' if alias else 'Both-on output',':',g.minimum_states,'minimum states;',len(g.models),'models;',g.validate(held)['exact'],'held-out exact;', [counts(r) for r in from_memory(g)])
        if alias:
            assert all(observe(w,True)==str(len(w)%2) for w in words(A,10))
    # Earlier flip/read world: learn its hidden predictive states without supplying bit labels.
    from examples.memory_lab import A as actions, O as outputs, hidden
    g=discover_memory(actions,outputs,[(w,hidden(w)) for w in words(actions,5)])
    print('Previous flip/read model:',g.minimum_states,'states;',len(g.models),'models;', [counts(r) for r in from_memory(g)])
    # Exhaustive four-state reversible controls.
    labels=tuple('abcd'); dist=Counter()
    for p,q in product(permutations(labels),repeat=2):
        r=discover_boundaries(labels, {'p':dict(zip(labels,p)), 'q':dict(zip(labels,q))})
        dist[counts(r)] += 1
    print('576 reversible worlds (exact cuts, primitive selective, composed selective):',sorted(dist.items()))
    print('No identity or spatial dimension inferred.')


if __name__=='__main__':
    run()

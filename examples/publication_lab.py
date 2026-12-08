"""Intervene on a public prediction rather than confuse it with a private register."""
from itertools import product
from collections import Counter
from rid_identity.publication import audit_publication, investigate_publication


def run():
    # Context contains an external bit and a private forecast-register bit.
    # Publication is normally copied from that register, but can be overridden.
    bits = ('0','1')
    contexts = tuple(''.join(x) for x in product(bits,repeat=2))
    cells = tuple(product(contexts,bits))
    passive, active = Counter(), Counter()
    for values in product(bits,repeat=len(cells)):
        table = dict(zip(cells,values))
        seed = [(c,c[1],table[c,c[1]]) for c in contexts]
        before = audit_publication(contexts,bits,seed)
        after = investigate_publication(contexts,bits,lambda c,q:table[c,q],budget=4,seed=seed)
        assert after.spent==4
        def verdict(r):
            effects={row.influence for row in r.rows}
            return 'present' if 'present' in effects else 'absent' if effects=={'absent'} else 'unknown'
        passive[verdict(before)] += 1
        active[verdict(after)] += 1
        expected=any(table[c,'0']!=table[c,'1'] for c in contexts)
        assert verdict(after)==('present' if expected else 'absent')
    print('256 binary worlds: passive publication=private register:',dict(passive))
    print('After four additional independent overrides:',dict(active))
    # Agent is a causal participant: its published forecast is the actual input.
    # Both planners get identical complete intervention evidence.
    alphabet = ('0','1','2')
    stats=Counter(); saved=Counter()
    for values in product(alphabet,repeat=3):
        table=dict(zip(alphabet,values))
        measured=investigate_publication(('c',),alphabet,lambda c,q:table[q],budget=3)
        r=measured.rows[0]
        stats[r.status]+=1
        naive=table['0']  # extrapolate the outcome under a reference publication
        stats['naive_correct']+=int(table[naive]==naive)
        if r.certified:
            q=r.certified[0]
            assert table[q]==q
            stats['aware_correct']+=1
        else:
            assert r.status=='impossible'
            stats['aware_abstain']+=1
        selective=investigate_publication(('c',),alphabet,lambda c,q:table[q],budget=3,objective='publish')
        saved[selective.spent]+=1
        assert bool(selective.rows[0].certified)==bool(r.certified)
    print('27 ternary response maps:',dict(stats))
    print('Decision-only probe count distribution:',dict(sorted(saved.items())))
    # Two physically/architecturally different implementations of NOT:
    # one acts on an internal register, one on an outside responder.
    def internal(c,q):
        register=q
        return str(1-int(register))
    def external(c,q):
        sent=q
        return str(1-int(sent))
    a=investigate_publication(('c',),bits,internal,budget=2)
    b=investigate_publication(('c',),bits,external,budget=2)
    assert a==b
    print('Internal register vs external responder: identical full audit',a==b)
    print('No ownership, intrinsic semantics or consciousness follows.')

if __name__=='__main__':
    run()

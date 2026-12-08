"""Exact higher-order knowledge experiment and diagnostic comparison."""
from itertools import combinations, product
from collections import Counter
from rid_identity.epistemic import infer_access, _partitions, _know

W=tuple('0123'); P=('A','B'); EVENT=('0','1'); ACTUAL='0'
A=(0,0,1,1)
B1=(0,1,2,2); B2=(0,1,1,2)


def receipts(p,partition):
    return [(p,W[i],W[j],partition[i]!=partition[j]) for i,j in combinations(range(len(W)),2)]


def run():
    # Same actual information sets and first-order knowledge, different higher-order truth.
    for b in (B1,B2):
        g=infer_access(W,P,receipts('A',A)+receipts('B',b))
        values=[g.assess(path,EVENT,ACTUAL)['possible'] for path in [('A',),('B',),('A','B')]]
        print('matched world',b,values)
    partial=receipts('A',A)+[x for x in receipts('B',B1) if '0' in x[1:3]]
    g=infer_access(W,P,partial)
    print('partial',len(g.models),'models;',g.assess(('A','B'),EVENT,ACTUAL))
    assert g.assess(('A','B'),EVENT,ACTUAL)['possible']==(False,True)
    # Exhaustive actual B partitions, same target, same query menu, two policies.
    costs={p:[] for p in ('claim','identify','optimal')}
    for b in _partitions(4):
        oracle={(p,x,y):d for p,x,y,d in receipts('B',b)}
        for policy in costs:
            data=receipts('A',A); count=0
            while True:
                fit=infer_access(W,P,data)
                result=fit.assess(('A','B'),EVENT,ACTUAL,objective=policy)
                if len(result['possible'])==1:
                    assert result['possible']==(0 in _know(A,_know(b,{0,1})),)
                    break
                q=result['query']; data.append((*q,oracle[q])); count+=1
            costs[policy].append(count)
    print('15 actual B partitions; query cost distributions',
          {k:dict(sorted(Counter(v).items())) for k,v in costs.items()})
    print('Mean queries', {k:sum(v)/len(v) for k,v in costs.items()})
    # All 14,400 pointed models/valuations of 4 worlds and two equivalence relations.
    checks=0; ambiguous_summaries=0; groups={}
    for a,b in product(_partitions(4),repeat=2):
        for event in product((False,True),repeat=4):
            s={i for i,v in enumerate(event) if v}
            ka,kb=_know(a,s),_know(b,s)
            assert _know(a,ka)==ka and _know(b,kb)==kb
            nested=_know(a,kb)
            # Direct nonrecursive two-hop calculation.
            for i in range(4):
                direct=all(k in s for j in range(4) if a[i]==a[j]
                           for k in range(4) if b[j]==b[k])
                assert direct==(i in nested)
                signature=(tuple(event),i,tuple(j for j in range(4) if a[j]==a[i]),
                           tuple(j for j in range(4) if b[j]==b[i]))
                groups.setdefault(signature,set()).add(direct)
                checks+=1
    ambiguous_summaries=sum(len(v)>1 for v in groups.values())
    print('pointed cases',checks,'distinct first-order signatures',len(groups),
          'signatures ambiguous about higher-order claim',ambiguous_summaries)
    # Arbitrarily long alternating chains. The first failing depth equals distance
    # to the only false world. Repeated same-process knowledge is idempotent.
    for d in range(1,65):
        a=tuple(i//2 for i in range(d+1))
        b=tuple((i+1)//2 for i in range(d+1))
        event=set(range(d))
        # Compose the alternating path in reverse when evaluating K_path.
        for depth in range(d+1):
            value=frozenset(event)
            for k in reversed(range(depth)):
                value=_know(a if k%2==0 else b,value)
            assert (0 in value)==(depth<d)
    print('Alternating epistemic depth: verified exact thresholds 1..64')

if __name__=='__main__': run()

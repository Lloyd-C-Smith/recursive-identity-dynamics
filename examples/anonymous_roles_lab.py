"""Anonymous broadcast: local structural roles versus global symmetries.
Node indices belong only to the simulator, not to the local update rule.
"""
from collections import Counter
from itertools import combinations
from math import prod
import random

FRUCHT=((0,1),(0,6),(0,7),(1,2),(1,7),(2,3),(2,8),(3,4),(3,9),
        (4,5),(4,9),(5,6),(5,10),(6,10),(7,11),(8,11),(8,9),(10,11))


def adjacency(n, edges):
    adj=[set() for _ in range(n)]
    for a,b in edges:
        if not (0<=a<n and 0<=b<n) or a==b:
            raise ValueError('expected a simple graph')
        adj[a].add(b); adj[b].add(a)
    return tuple(tuple(sorted(row)) for row in adj)


def local_update(previous,incoming):
    return previous,tuple(sorted(incoming))


def classes(terms):
    # Interning compresses exact term equality in the simulator only.
    codes={term:i for i,term in enumerate(sorted(set(terms)))}
    return tuple(codes[t] for t in terms)


def refinement(adj,rounds=None):
    n=len(adj); states=(0,)*n; hist=[states]
    for _ in range(n if rounds is None else rounds):
        updated=classes([local_update(states[i],(states[j] for j in row))
                         for i,row in enumerate(adj)])
        hist.append(updated)
        if rounds is None and len(set(updated))==len(set(states)):
            break
        states=updated
    return tuple(hist)


def raw_terms(adj,rounds):
    """Literal local protocol, no shared interning table."""
    terms=('x',)*len(adj)
    for _ in range(rounds):
        terms=tuple(local_update(terms[i],(terms[j] for j in row))
                    for i,row in enumerate(adj))
    return terms


def flat_terms(adj,rounds):
    """Flat serialization of exactly the same local information."""
    terms=('x',)*len(adj)
    for _ in range(rounds):
        terms=tuple('('+terms[i]+'['+''.join(sorted(terms[j] for j in row))+'])'
                    for i,row in enumerate(adj))
    return terms


def equality_signature(seq):
    return tuple(seq[i]==seq[j] for i,j in combinations(range(len(seq)),2))


def connected(adj):
    if not adj: return False
    seen,todo={0},[0]
    while todo:
        for v in adj[todo.pop()]:
            if v not in seen:
                seen.add(v); todo.append(v)
    return len(seen)==len(adj)


def automorphism_orbits(adj):
    """Exact global comparator, pruning by invariant role classes."""
    n=len(adj); colour=refinement(adj)[-1]; rows=[set(row) for row in adj]
    candidates=[tuple(j for j in range(n) if colour[j]==colour[i]) for i in range(n)]
    order=sorted(range(n),key=lambda i:(len(candidates[i]),-len(adj[i]),i))
    image,used={},set(); orbits=[{i} for i in range(n)]; count=0
    def visit():
        nonlocal count
        if len(image)==n:
            count+=1
            for i,j in image.items(): orbits[i].add(j)
            return
        i=order[len(image)]
        for j in candidates[i]:
            if j in used: continue
            if any((k in rows[i])!=(v in rows[j]) for k,v in image.items()): continue
            image[i]=j; used.add(j); visit(); used.remove(j); del image[i]
    visit()
    return tuple(tuple(sorted(o)) for o in orbits),count


def scan(n):
    pairs=tuple(combinations(range(n),2)); totals=Counter()
    for mask in range(1<<len(pairs)):
        adj=adjacency(n,(e for i,e in enumerate(pairs) if mask>>i&1))
        if not connected(adj): continue
        hist=refinement(adj); degree=hist[1]; role=hist[-1]
        orbits,auts=automorphism_orbits(adj)
        assert all(role[i]==role[j] for i,o in enumerate(orbits) for j in o)
        d=sum(degree[i]!=degree[j] for i,j in pairs)
        r=sum(role[i]!=role[j] for i,j in pairs)
        g=sum(j not in orbits[i] for i,j in pairs)
        assert d<=r<=g
        totals.update(dict(graphs=1,pairs=len(pairs),degree_pairs=d,refined_pairs=r,
                           global_pairs=g,improved=int(r>d),incomplete=int(r<g),
                           asymmetric=int(auts==1),all_local_unique=int(len(set(role))==n),
                           degree_unique_nodes=sum(c==1 for c in Counter(degree).values()),
                           role_unique_nodes=sum(c==1 for c in Counter(role).values()),
                           global_unique_nodes=sum(len(o)==1 for o in orbits)))
        if n<=5:
            depth=len(hist)-1
            assert equality_signature(raw_terms(adj,depth))==equality_signature(flat_terms(adj,depth))==equality_signature(role)
            totals['encoding_controls']+=1
    return dict(totals)


def rewiring_control():
    n=6
    for edges in combinations(tuple(combinations(range(n),2)),6):
        adj=adjacency(n,edges)
        if connected(adj) and len(set(refinement(adj)[-1]))==n: break
    else: raise AssertionError('no example')
    before=raw_terms(adj,n)
    # Physical slots stay fixed; rewire to exchange two structural roles.
    swap=(1,0,2,3,4,5)
    changed=adjacency(n,((swap[a],swap[b]) for a,b in edges))
    after=raw_terms(changed,n)
    assert all(after[swap[i]]==before[i] for i in range(n))
    assert before[0]!=after[0] and before[1]!=after[1]
    by_role=tuple(after.index(x) for x in before)
    # Local memory carried by each slot: persistence is supplied, not inferred.
    carried=tuple(before)
    by_memory=tuple(carried.index(x) for x in before)
    return edges,by_role,by_memory


def tag_exchange(adj, tags):
    """Anonymous local exchange and flooding of temporary adjacency records.

    The simulator knows the number of nodes. Each process is supplied that
    count as a validation bound, not a unique name. A collision is rejected.
    The local tag is a temporary access marker, not a persistent self-token.
    """
    n=len(adj)
    if len(tags)!=n: raise ValueError('wrong number of tags')
    # First round: neighbours broadcast their locally generated tags.
    records=[frozenset({(tags[i],tuple(sorted(tags[j] for j in row)))})
             for i,row in enumerate(adj)]
    # Each round broadcasts all previously learned records to neighbours.
    for _ in range(n-1):
        records=[frozenset().union(records[i],*(records[j] for j in row))
                 for i,row in enumerate(adj)]
    reports=[]
    for i,local in enumerate(records):
        labels=sorted({tag for tag,_ in local})
        if len(labels)!=n or len(local)!=n:
            reports.append(None); continue
        edges={tag:neighbours for tag,neighbours in local}
        index={tag:j for j,tag in enumerate(labels)}
        recovered=tuple(tuple(sorted(index[t] for t in edges[tag])) for tag in labels)
        orbits,_=automorphism_orbits(recovered)
        reports.append((recovered,index[tags[i]],orbits[index[tags[i]]]))
    return tuple(reports)


def tagged_frucht_trials(trials=200):
    adj=adjacency(12,FRUCHT); rng=random.Random(5812)
    stats={}
    for bits in (0,4,8,16):
        accepted=0
        for _ in range(trials):
            tags=tuple(rng.randrange(2**bits) for _ in adj)
            reports=tag_exchange(adj,tags)
            if len(set(tags))!=len(adj):
                assert all(r is None for r in reports)
                continue
            accepted+=1
            labels=sorted(tags); index={tag:j for j,tag in enumerate(labels)}
            expected=tuple(tuple(sorted(index[tags[j]] for j in adj[tags.index(tag)])) for tag in labels)
            for i,report in enumerate(reports):
                assert report==(expected,index[tags[i]],(index[tags[i]],))
        stats[bits]=accepted
    return stats


def run():
    for n in (5,6):
        print(n,'vertices:',scan(n),flush=True)
    adj=adjacency(12,FRUCHT); orbits,auts=automorphism_orbits(adj)
    hist=refinement(adj,64)
    assert auts==1 and all(len(set(c))==1 for c in hist)
    print('Frucht graph: automorphisms',auts,'global singleton roles',sum(len(o)==1 for o in orbits),
          'local classes after 64 rounds',len(set(hist[-1])),flush=True)
    print('Rewiring:',rewiring_control(),flush=True)
    print('Frucht independent temporary tags: 200 trials per width:',tagged_frucht_trials(),flush=True)
    for b in (2,4,8,16):
        m=2**b
        probability=prod((m-i)/m for i in range(6)) if m>=6 else 0
        print('6 independent',b,'bit tags, probability all distinct:',probability,flush=True)

if __name__=='__main__': run()

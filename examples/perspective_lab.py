"""Integrated RID benchmark: operational perspective matching, not selfhood."""
from collections import Counter, deque
from itertools import combinations, product, permutations

from rid_identity.revision import learn_reset
from rid_identity.boundaries import from_memory
from rid_identity.epistemic import infer_access
from rid_identity.publication import audit_publication

A = ('a', 'b')
O = ('0', '1')
PORTS = ('p', 'q')
LOCAL = 'local'


def state(word):
    s = 0
    for a in word:
        s ^= 1 << A.index(a)
    return s


def learn_world():
    # The training callback exposes only whether both hidden bits are on.
    run = learn_reset(A, O, lambda w: str(int(state(w) == 3)),
                      budget=20, max_depth=5)
    if run.model is None or len(run.model.models) != 1:
        raise ValueError('no unique bounded predictive model')
    return run


def representatives(discovery):
    if len(discovery.models) != 1:
        raise ValueError('cannot select states from ambiguous models')
    m = discovery.models[0]
    k = len(discovery.actions)
    paths = {0: ()}
    queue = deque([0])
    while queue:
        i = queue.popleft()
        for j, a in enumerate(discovery.actions):
            t = m.transitions[i*k+j]
            if t not in paths:
                paths[t] = paths[i]+(a,)
                queue.append(t)
    return {str(i): paths[i] for i in sorted(paths)}


def perspective(contexts, ports, local, receipts):
    """Compare channel partitions and measured publication effects.

    Receipts supply (context, issued bit, port, outcome) for every cell.
    The local channel is the access anchor, not a declared self or owner.
    Equality of partitions means equal distinguishability, not equal semantics.
    """
    contexts, ports = tuple(contexts), tuple(ports)
    channels = ports+(local,)
    if not ports or len(set(channels)) != len(channels):
        raise ValueError('distinct channels required')
    table = {}
    for c, q, p, y in receipts:
        key = (c,q,p)
        if c not in contexts or q not in O or p not in channels or y not in O:
            raise ValueError('invalid receipt')
        if key in table and table[key] != y:
            raise ValueError('contradictory receipt')
        table[key] = y
    if set(table) != set(product(contexts,O,channels)):
        raise ValueError('complete matched intervention receipts required')
    access = infer_access(contexts, channels, [(p,c,d,table[c,'0',p]!=table[d,'0',p])
        for p in channels for c,d in combinations(contexts,2)])
    assert len(access.models) == 1
    partitions = dict(zip(access.processes,access.models[0]))
    publication = {p:audit_publication(contexts,O,[(c,q,table[c,q,p])
        for c,q in product(contexts,O)]) for p in channels}
    read_matches = tuple(sorted(p for p in ports if partitions[p]==partitions[local]))
    affected = tuple(sorted(p for p in channels if any(r.influence=='present' for r in publication[p].rows)))
    # Require one fixed binary recoding to work over the entire intervention table.
    # A baseline partition and causal influence alone do not imply alignment.
    aligned = tuple(p for p in read_matches if len({int(table[c,q,p]) ^ int(table[c,q,local])
                     for c,q in product(contexts,O)}) == 1)
    candidates = tuple(p for p in aligned if p in affected)
    return dict(read_matches=read_matches, affected=affected, aligned=aligned, candidates=candidates,
                status='unique' if len(candidates)==1 else 'ambiguous' if candidates else 'unmatched',
                local_forecasts=tuple((r.context,r.status) for r in publication[local].rows),
                identity='not_determined')


def measure(paths, masks, command):
    # The simulated wiring is hidden from the perspective audit.
    # q=0 leaves state unchanged; q=1 applies a permitted command.
    channels = PORTS+(LOCAL,)
    return [(c,q,p,str((state(w+(command if q=='1' else ())) & mask).bit_count()%2))
            for c,w in paths.items() for q in O for p,mask in zip(channels,masks)]


def run():
    r = learn_world()
    model = r.model
    paths = representatives(model)
    held = [(w,str(int(state(w)==3))) for n in range(6,10) for w in product(A,repeat=n)]
    check = model.validate(held)
    assert check == dict(exact=960,ambiguous=0,failures=())
    cuts = from_memory(model)[0]['cuts']
    print('World:',r.spent,'queries;',model.minimum_states,'states;',len(model.models),'minimum model;',len(model.grammar().words),'grammar classes;',len(cuts),'cuts;',sum(c['primitive_selective'] for c in cuts),'primitive-selective;',sum(c['composed_selective'] for c in cuts),'composed-selective;',check['exact'],'held-out predictions')
    for name,masks,command in [('aligned',(1,2,1),('a',)),('mirrored',(1,1,1),('a',)),
                              ('crosswired',(1,2,1),('b',)),('distributed',(1,2,3),('a',)),
                              ('remapped',(1,2,2),('b',))]:
        result=perspective(paths,PORTS,LOCAL,measure(paths,masks,command))
        print(name,result)
    # Same baseline information and nonzero causal influence, different response.
    data=measure(paths,(1,2,1),('a',))
    altered=[(c,q,p, str(state(paths[c])&1) if p=='p' and q=='1' and state(paths[c])&1 else y)
             for c,q,p,y in data]
    mismatch=perspective(paths,PORTS,LOCAL,altered)
    assert mismatch['read_matches']==('p',) and 'p' in mismatch['affected']
    assert mismatch['candidates']==()
    print('intervention mismatch',mismatch)
    inverted=[(c,q,p,str(1-int(y)) if p=='p' else y) for c,q,p,y in data]
    assert perspective(paths,PORTS,LOCAL,inverted)['candidates']==('p',)
    print('Inverted code: matched after fixed symbol recoding')
    counts=Counter()
    checked=0
    for masks in product((1,2,3),repeat=3):
        for command in (('a',),('b',),('a','b')):
            data=measure(paths,masks,command)
            result=perspective(paths,PORTS,LOCAL,data)
            expected=tuple(p for p,m in zip(PORTS,masks) if m==masks[2] and (m&state(command)).bit_count()%2)
            assert result['candidates']==expected
            counts[result['status']]+=1
            # Renaming state and anonymous report labels must preserve the result.
            for order in permutations(paths):
                for swap in (False,True):
                    ren=dict(zip(paths,order)); names={'p':'q','q':'p',LOCAL:LOCAL} if swap else {p:p for p in PORTS+(LOCAL,)}
                    renamed=perspective(order,PORTS,LOCAL,[(ren[c],q,names[p],y) for c,q,p,y in data])
                    assert renamed['candidates']==tuple(sorted(names[p] for p in expected))
                    assert renamed['status']==result['status']
                    checked+=1
    print('81 wiring/command cases:',dict(sorted(counts.items())))
    print('Relabelling checks:',checked)
    print('Removing the local anchor makes self-location unspecified; identity always not_determined.')


if __name__=='__main__':
    run()

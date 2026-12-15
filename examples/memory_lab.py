"""Latent-state discovery with partial evidence and adversarial controls."""
from itertools import product
from rid_identity.memory import discover_memory

A = ('flip', 'read')
O = ('0', '1')


def hidden(word):
    bit = visible = 0
    for a in word:
        if a == 'flip':
            bit ^= 1
        else:
            visible = bit
    return str(visible)


def words(lo, hi):
    return [w for n in range(lo,hi+1) for w in product(A,repeat=n)]


def run():
    train = [(w,hidden(w)) for w in words(0,3)]
    test = [(w,hidden(w)) for w in words(6,10)]
    g = discover_memory(A,O,train)
    print('Depth 3:',len(train),'observations;',g.minimum_states,'states;',len(g.models),'models;',g.tables_examined,'tables')
    print('Witness:',g.witness)
    print('Initial held-out: ',{k:len(v) if k=='failures' else v for k,v in g.validate(test).items()})
    # A separate length-four validation round reveals underfitting even when
    # the minimum-size family is unanimous.
    bad = g.validate([(w,hidden(w)) for w in words(4,4)])['failures']
    assert bad
    w,o,_ = bad[0]
    train.append((w,o))
    g = discover_memory(A,O,train)
    print('Counterexample',w,'->',o,';',g.minimum_states,'states;',len(g.models),'models')
    while (query := g.diagnostic(max_depth=5)) is not None:
        w = query['word']
        train.append((w,hidden(w)))
        g = discover_memory(A,O,train)
        print('Diagnostic',w,'->',hidden(w),';',len(g.models),'models')
    print('Resolved:',len(train),'observations;',g.minimum_states,'states;',len(g.models),'models')
    held = [(w,o) for w,o in test if w not in dict(train)]
    result = g.validate(held)
    print('Independent held-out:',{k:len(v) if k=='failures' else v for k,v in result.items()})
    assert not result['failures'] and result['ambiguous']==0 and g.minimum_states==4
    grammar = g.grammar()
    assert grammar.normal_form(('flip','flip')) == ()
    assert grammar.normal_form(('read','read')) == ('read',)
    print('Inferred latent grammar:',len(grammar.words),'transformation classes')
    # A process with no extra predictive state beyond its visible output.
    simple=lambda w: str(w.count('flip')%2)
    c=discover_memory(A,O,[(w,simple(w)) for w in words(0,3)])
    print('Observable-state control:',c.minimum_states,'states;',len(c.models),'models; witness',c.witness)
    assert c.minimum_states==2 and c.witness is None
    # Exact prefix agreement is not proof of future stationarity/model size.
    evil=lambda w: str(int(hidden(w)) ^ int(len(w)>=7))
    assert all(evil(w)==o for w,o in train)
    adversarial=g.validate([(w,evil(w)) for w,_ in held])
    print('Delayed-change control:',adversarial['exact'],'exact;',len(adversarial['failures']),'failures')
    assert adversarial['failures']
    w,o,_=adversarial['failures'][0]
    try:
        discover_memory(A,O,train+[(w,o)])
    except ValueError as exc:
        print('Counterexample rejects <=4 states:',exc)
    else:
        print('Counterexample selects another bounded explanation')


if __name__=='__main__':
    run()

"""Exact grammar discovery study, including a nonstationary hidden-history control."""
from collections import Counter
from itertools import permutations, product
from rid_identity.grammar import discover_grammar


def run():
    states, actions = tuple('wxyz'), ('p','q')
    def execute(maps, start, word):
        i = states.index(start)
        for a in word:
            i = maps[a][i]
        return states[i]
    def data(maps):
        return [(s,(a,),execute(maps,s,(a,))) for s in states for a in actions]
    def cases(maps, low, high):
        return [(s,w,execute(maps,s,w)) for n in range(low, high+1)
                for w in product(actions,repeat=n) for s in states]
    structured = {'p':(1,0,3,2),'q':(2,3,0,1)}
    g = discover_grammar(states,actions,data(structured))
    print('Structured model:', g.model_count, 'compatible model;', len(g.words), 'classes')
    print('Canonical representatives:', g.words)
    print('Inferred prefix rewrite rules:', g.rules)
    test = cases(structured,2,8)
    report = g.validate(test)
    assert report == {'exact':2032,'ambiguous':0,'failures':()}
    print('Unseen words lengths 2..8:', report['exact'], 'exact predictions')
    counts = Counter()
    exact = 0
    for p,q in product(permutations(range(4)),repeat=2):
        maps={'p':p,'q':q}
        fit=discover_grammar(states,actions,data(maps))
        counts[len(fit.words)]+=1
        check=fit.validate(cases(maps,2,6))
        assert not check['failures'] and not check['ambiguous']
        exact+=check['exact']
    assert sum(counts.values())==576 and exact==285696
    print('All 576 reversible worlds: class size distribution', sorted(counts.items()))
    print('All reversible worlds, held-out predictions:',exact)
    partial=discover_grammar(states,actions,data(structured)[:-1])
    print('One missing transition:',partial.model_count,'models;',len(partial.words),'joint classes')
    print('q q equals empty with missing transition?',partial.normal_form(('q','q'))==())
    print('Missing transition possibilities:',partial.possible_outcomes('z',('q',)))
    r=partial.validate(test)
    assert not r['failures']
    print('Partial evidence test:',r['exact'],'exact;',r['ambiguous'],'ambiguous')
    complete=discover_grammar(states,actions,data(structured)[:-1]+[('z',('q','p'),'w')])
    assert complete.model_count==1 and complete.words==g.words
    print('One two-step observation recovers missing transition:',complete.model_count,'model;',len(complete.words),'classes')
    def hidden(start,word):
        actual=execute(structured,start,word)
        if any(word[i:i+3]==('p','q','p') for i in range(len(word)-2)):
            actual=execute(structured,actual,('p',))
        return actual
    training=cases(structured,1,2)
    assert all(hidden(s,w)==t for s,w,t in training)
    fit=discover_grammar(states,actions,training)
    held=[(s,w,hidden(s,w)) for s,w,_ in cases(structured,3,8)]
    r=fit.validate(held)
    print('Hidden history control:',r['exact'],'correct;',len(r['failures']),'contradictions;',len(held),'total')
    s,w,t,_=r['failures'][0]
    try:
        discover_grammar(states,actions,training+[(s,w,t)])
    except ValueError as exc:
        print('Counterexample added:',str(exc))
    else:
        raise AssertionError('expected rejection')
    print('No semantic, observerhood or ontological conclusion follows.')


if __name__=='__main__':
    run()

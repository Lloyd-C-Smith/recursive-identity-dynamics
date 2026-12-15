"""Active model construction and bounded diagnosis; deterministic controls."""
from itertools import product
import random
from rid_identity.revision import learn_reset, diagnose
from examples.memory_lab import A, O, hidden, words


def family():
    # All three factors can vary: world, sensor, reference. The interpretation
    # of each factor is supplied by the experimental design, not discovered.
    return {''.join(map(str,(w,s,r))): {'ordinary':str(w^s),
            'calibrate':str(s^r), 'anchor':str(r)}
            for w,s,r in product(range(2), repeat=3)}


def run():
    for policy in ('active','coverage'):
        r=learn_reset(A,O,hidden,budget=20,max_depth=5,policy=policy)
        print(policy,'steps',r.spent,'state counts', [s.states_after for s in r.steps],
              'contradictions',sum(s.contradicted for s in r.steps),'status',r.status)
        if r.model:
            held=[(w,hidden(w)) for w in words(6,10)]
            check=r.model.validate(held)
            print('held out',check['exact'],check['ambiguous'],len(check['failures']),
                  'models',len(r.model.models),'discriminations',sum(s.reason=='discriminate' for s in r.steps))
    # Same query budgets and deterministic seeds across both policies.
    rng=random.Random(5401)
    paired=[]
    for n in (2,3,4):
        scores=[[],[]]
        for _ in range(16):
            maps=tuple(tuple(rng.randrange(n) for _ in A) for _ in range(n))
            out=tuple(rng.choice(O) for _ in range(n))
            def observe(word):
                state=0
                for a in word:
                    state=maps[state][A.index(a)]
                return out[state]
            held=[(w,observe(w)) for w in words(6,8)]
            for j,policy in enumerate(('active','coverage')):
                r=learn_reset(A,O,observe,budget=20,max_depth=5,policy=policy)
                scores[j].append(r.model.validate(held)['exact'] if r.model else 0)
        paired.extend(zip(*scores))
        print(n,'state worlds; exact out of',len(held),'per world; mean exact %',
              [round(100*sum(s)/(16*len(held)),4) for s in scores],
              'perfect worlds',[s.count(len(held)) for s in scores])
    print('Paired wins/ties/losses:',sum(a>b for a,b in paired),
          sum(a==b for a,b in paired),sum(a<b for a,b in paired))
    # An adversary that agrees on the entire permitted query menu cannot be
    # distinguished by either policy, whatever the number of queries.
    evil=lambda w: str(int(hidden(w)) ^ int(len(w)>5))
    truth=learn_reset(A,O,hidden,budget=20,max_depth=5)
    deceptive=learn_reset(A,O,evil,budget=20,max_depth=5)
    assert truth==deceptive
    check=deceptive.model.validate([(w,evil(w)) for w in words(6,10)])
    print('Out-of-menu adversary:',len(check['failures']),'contradictions')
    assert len(check['failures'])==1984
    models=family()
    for queries in [('ordinary',),('ordinary','calibrate'),('ordinary','calibrate','anchor')]:
        counts=[]; correct=0; calls=[]
        for target,table in models.items():
            r=diagnose(models,queries,table.__getitem__,budget=3)
            counts.append(len(r.compatible)); calls.append(len(r.observations))
            assert target in r.compatible
            correct += r.compatible==(target,)
        print('diagnosis',queries,'candidate counts',sorted(set(counts)),
              'unique correct',correct,'of',len(models),'calls',sorted(set(calls)))
    # A known sensor/reference interpretation isn't discovered merely by inference.
    # Renaming all model labels leaves the experiment choices unchanged.
    for table in models.values():
        original=diagnose(models,tuple(table),table.__getitem__,budget=3)
        renamed={str(i):m for i,m in enumerate(reversed(list(models.values())))}
        other=diagnose(renamed,tuple(table),table.__getitem__,budget=3)
        assert original.observations==other.observations
    print('Renaming the candidate models preserves every diagnostic query.')


if __name__=='__main__':
    run()

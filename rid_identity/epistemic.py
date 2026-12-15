"""Audit higher-order information across compatible partitions of finite worlds."""
from dataclasses import dataclass
from itertools import combinations, product
from functools import lru_cache
from math import prod
from .memory import _labels


class AccessLimit(ValueError):
    """Exact enumeration exceeds a declared bound."""


def _partitions(n):
    def grow(prefix):
        if len(prefix) == n:
            yield prefix
        else:
            for i in range(max(prefix)+2):
                yield from grow(prefix+(i,))
    yield from grow((0,))


def _know(partition, event):
    bad = {partition[i] for i in range(len(partition)) if i not in event}
    return frozenset(i for i,b in enumerate(partition) if b not in bad)


@dataclass(frozen=True)
class AccessAudit:
    worlds: tuple
    processes: tuple
    models: tuple
    evidence: tuple

    def _target(self, path, event, actual):
        if isinstance(path, str) or isinstance(event, str):
            raise ValueError('path and event must be collections')
        path = tuple(self.processes.index(p) for p in path)
        event = frozenset(self.worlds.index(w) for w in event)
        return path, event, self.worlds.index(actual)

    def _truth(self, model, target):
        path, event, actual = target
        for p in reversed(path):
            event = _know(model[p], event)
        return actual in event

    def assess(self, path, event, actual, *, objective='claim'):
        """Audit K_path(event) across all compatible information partitions.

        Claim-directed queries minimize the worst number of opposite-truth
        candidate pairs. Identify-directed queries minimize the largest model
        bucket. Both are one-step heuristics. Optimal minimizes expected
        query count under uniform weight on the remaining candidate models.
        """
        if objective not in ('claim', 'identify', 'optimal'):
            raise ValueError('unknown objective')
        target = self._target(path, event, actual)
        truths = tuple(self._truth(m, target) for m in self.models)
        values = tuple(sorted(set(truths)))
        if objective == 'optimal':
            query, cost = self._optimal(truths)
            return dict(possible=values, model_count=len(self.models),
                        true_models=sum(truths), query=query,
                        uniform_cost=(cost,len(self.models)))
        best = None
        if len(values) > 1:
            for p, name in enumerate(self.processes):
                for i,j in combinations(range(len(self.worlds)), 2):
                    counts = [[0,0],[0,0]]
                    for m,t in zip(self.models,truths):
                        counts[int(m[p][i] != m[p][j])][int(t)] += 1
                    if not all(sum(c) for c in counts):
                        continue
                    size = max(map(sum,counts))
                    ambiguity = max(c[0]*c[1] for c in counts)
                    query = (name,self.worlds[i],self.worlds[j])
                    score = (ambiguity,size,query) if objective == 'claim' else (size,query)
                    if best is None or score < best[0]:
                        best = (score,query)
        return dict(possible=values, model_count=len(self.models),
                    true_models=sum(truths), query=None if best is None else best[1])


    def _optimal(self, truths):
        if len(set(truths)) == 1:
            return None, 0
        if len(truths) > 32:
            raise AccessLimit('optimal policy limited to 32 candidate models')
        target = sum(1 << i for i,t in enumerate(truths) if t)
        full = (1 << len(truths))-1
        queries = []
        for p,name in enumerate(self.processes):
            for i,j in combinations(range(len(self.worlds)),2):
                mask = sum(1 << k for k,m in enumerate(self.models) if m[p][i]!=m[p][j])
                if mask not in (0,full):
                    queries.append(((name,self.worlds[i],self.worlds[j]),mask))
        visited = 0

        @lru_cache(None)
        def solve(live):
            nonlocal visited
            visited += 1
            if visited > 4096:
                raise AccessLimit('optimal policy search budget exceeded')
            if (live & target) in (0,live):
                return 0,None
            best = None
            for query, mask in queries:
                yes, no = live & mask, live & ~mask
                if not yes or not no:
                    continue
                cost = live.bit_count()+solve(yes)[0]+solve(no)[0]
                candidate = (cost,query)
                if best is None or candidate < best:
                    best = candidate
            if best is None:
                raise ValueError('target not identifiable under query menu')
            return best

        cost, query = solve(full)
        return query,cost


def infer_access(worlds, processes, observations=(), *, max_models=4096):
    """Enumerate partitions consistent with pairwise distinguishability receipts.

    Receipt (process, world1, world2, distinguishable) means the specified
    information channel can discriminate the two worlds, not merely that an
    observed action differed. Worlds, channels and truth of receipts are supplied.
    """
    worlds, processes = _labels(worlds), _labels(processes)
    if type(max_models) is not int or max_models < 1:
        raise ValueError('max_models must be a positive integer')
    if len(worlds) > 5 or len(processes) > 3:
        raise AccessLimit('at most five worlds and three processes')
    evidence = {}
    for p,a,b,d in observations:
        if p not in processes or a not in worlds or b not in worlds or type(d) is not bool:
            raise ValueError('invalid distinguishability receipt')
        if a == b and d:
            raise ValueError('a world cannot be distinguished from itself')
        key = (p,*sorted((a,b)))
        if key in evidence and evidence[key] != d:
            raise ValueError('contradictory receipts')
        evidence[key] = d
    partitions = tuple(_partitions(len(worlds)))
    choices = []
    for p in processes:
        checks = [(worlds.index(a),worlds.index(b),d) for (name,a,b),d in evidence.items() if name==p]
        compatible = tuple(s for s in partitions if all((s[i]!=s[j])==d for i,j,d in checks))
        if not compatible:
            raise ValueError('no compatible information partition')
        choices.append(compatible)
    if prod(map(len,choices)) > max_models:
        raise AccessLimit('compatible partition budget exceeded')
    return AccessAudit(worlds,processes,tuple(product(*choices)),
                       tuple((*key,value) for key,value in sorted(evidence.items())))

"""Prospective equivalence and exact, bounded zero-error historical references."""
from collections import defaultdict
from itertools import combinations
from .constructive import SynthesisLimit


def _transforms(n, transforms):
    maps = tuple(tuple(t) for t in transforms)
    if any(len(t) != n or any(type(i) is not int or not 0 <= i < n for i in t) for t in maps):
        raise ValueError('invalid transformation table')
    return maps


def prospective_profiles(values, transforms):
    """Include present value and values after each supplied transformation."""
    values = tuple(values)
    maps = _transforms(len(values), transforms)
    return tuple((v, *(values[t[i]] for t in maps)) for i, v in enumerate(values))


def preserves_equivalence(values, transform):
    values = tuple(values)
    t, = _transforms(len(values), (transform,))
    seen = {}
    return all(seen.setdefault(v, values[t[i]]) == values[t[i]] for i, v in enumerate(values))


def historical_conflicts(targets, evidence, transforms, *, retained=None):
    """Conflicts under known transformation and decoder-side fresh evidence.

    Sources sharing retained data and new evidence must have equal successor
    targets, or require different reference symbols. No unknown-transform claim.
    """
    targets, evidence = tuple(targets), tuple(evidence)
    n = len(targets)
    retained = (None,) * n if retained is None else tuple(retained)
    if len(evidence) != n or len(retained) != n:
        raise ValueError('common source domain required')
    edges = set()
    for t in _transforms(n, transforms):
        groups = defaultdict(list)
        for i, j in enumerate(t):
            groups[retained[i], evidence[j]].append(i)
        for g in groups.values():
            edges.update((i, j) for i, j in combinations(g, 2) if targets[t[i]] != targets[t[j]])
    return frozenset(edges)


def minimum_reference(n, edges, *, max_search=1000000):
    """Exact minimum reference alphabet by bounded graph colouring.

    Return (alphabet size, colour per source). A search-limit error is not
    evidence that a smaller reference is impossible. Empty domain uses zero.
    """
    if type(n) is not int or n < 0 or type(max_search) is not int or max_search < 1:
        raise ValueError('invalid colouring bounds')
    adj = [set() for _ in range(n)]
    for i, j in edges:
        if not 0 <= i < n or not 0 <= j < n or i == j:
            raise ValueError('invalid conflict edge')
        adj[i].add(j); adj[j].add(i)
    if not n:
        return 0, ()
    if not any(adj):
        return 1, (0,) * n
    # Fast exact bipartite case; important for the physical rebinding witness.
    colours = [-1] * n
    bipartite = True
    for root in range(n):
        if colours[root] >= 0:
            continue
        colours[root] = 0; queue = [root]
        for i in queue:
            for j in adj[i]:
                if colours[j] < 0:
                    colours[j] = 1 - colours[i]; queue.append(j)
                elif colours[j] == colours[i]:
                    bipartite = False
    if bipartite:
        return 2, tuple(colours)
    active = {i for i in range(n) if adj[i]}
    if len(active) > 900:
        raise SynthesisLimit('non-bipartite colouring recursion bound exceeded')
    visits = 0
    for k in range(3, len(active) + 1):
        colours = [0 if i not in active else -1 for i in range(n)]
        def search(todo):
            nonlocal visits
            visits += 1
            if visits > max_search:
                raise SynthesisLimit('reference colouring search budget exceeded')
            if not todo:
                return True
            def blocked(i):
                return {colours[j] for j in adj[i] if colours[j] >= 0}
            i = max(todo, key=lambda i: (len(blocked(i)), len(adj[i]), -i))
            used = max(colours)
            for c in range(min(k, used + 2)):
                if c not in blocked(i):
                    colours[i] = c
                    if search(todo - {i}):
                        return True
                    colours[i] = -1
            return False
        if search(active):
            return k, tuple(colours)
    raise AssertionError('finite graph always colourable')

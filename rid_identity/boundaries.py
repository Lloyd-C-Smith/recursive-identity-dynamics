"""Exact finite product decompositions; candidates, never a verdict of selfhood."""
from collections import deque
from itertools import combinations, product


class BoundaryLimit(ValueError):
    """A bound prevents an exhaustive result."""


def _partitions(n):
    """Restricted-growth strings, one per unordered set partition."""
    def grow(prefix, highest):
        if len(prefix) == n:
            yield tuple(prefix)
            return
        for value in range(highest+2):
            yield from grow(prefix+[value], max(highest, value))
    yield from grow([0], 0)


def _induced(partition, mapping):
    result = {}
    for s, t in enumerate(mapping):
        a, b = partition[s], partition[t]
        if a in result and result[a] != b:
            return None
        result[a] = b
    return tuple(result[i] for i in range(len(result)))


def _connected(size, maps):
    for start in range(size):
        seen, pending = {start}, [start]
        while pending:
            s = pending.pop()
            for m in maps:
                t = m[s]
                if t not in seen:
                    seen.add(t)
                    pending.append(t)
        if len(seen) != size:
            return False
    return True


def _closure(n, maps, cap):
    identity = tuple(range(n))
    seen, queue = {identity}, deque([identity])
    while queue:
        m = queue.popleft()
        for g in maps:
            t = tuple(g[x] for x in m)
            if t not in seen:
                if len(seen) >= cap:
                    raise BoundaryLimit('transformation closure budget exceeded')
                seen.add(t)
                queue.append(t)
    return tuple(sorted(seen))


def _selective(left, right, maps):
    a, b = max(left)+1, max(right)+1
    la, lb = [], []
    for m in maps:
        l, r = _induced(left, m), _induced(right, m)
        # The cut has already passed the product test for every primitive.
        if r == tuple(range(b)):
            la.append(l)
        if l == tuple(range(a)):
            lb.append(r)
    return _connected(a, la) and _connected(b, lb)


def discover_boundaries(states, transitions, *, max_classes=4096):
    """Find every nontrivial exact two-factor decomposition of supplied dynamics.

    A cut is two complementary state partitions such that each pair of factor
    values occurs exactly once and every primitive action induces a separate
    map on each factor. Selective control requires strong connectivity of each
    factor using only interventions that leave the other factor unchanged.
    Primitive and composed intervention menus are evaluated separately.
    """
    if isinstance(states, str):
        raise ValueError('states must be a collection of distinct labels')
    states = tuple(states)
    if not states or any(not isinstance(s, str) or not s.strip() for s in states) or len(set(states)) != len(states):
        raise ValueError('states must be distinct nonempty string labels')
    states = tuple(sorted(states))
    n = len(states)
    if n > 8:
        raise BoundaryLimit('at most eight states')
    if type(max_classes) is not int or max_classes < 1:
        raise ValueError('max_classes must be a positive integer')
    if not isinstance(transitions, dict) or not transitions:
        raise ValueError('supply a nonempty action-to-transition mapping')
    maps = []
    for action, table in transitions.items():
        if not isinstance(action, str) or not action.strip() or not isinstance(table, dict) or set(table) != set(states):
            raise ValueError('every action must have a complete transition table')
        if any(not isinstance(t, str) or t not in states for t in table.values()):
            raise ValueError('transitions must stay within the state alphabet')
        maps.append(tuple(states.index(table[s]) for s in states))
    # Composite closure is an explicit alternative intervention policy.
    composed = _closure(n, maps, max_classes)
    partitions = []
    for p in _partitions(n):
        size = max(p)+1
        if 1 < size < n and n % size == 0 and all(p.count(i) == n//size for i in range(size)):
            if all(_induced(p, m) is not None for m in maps):
                partitions.append(p)
    cuts = []
    for left, right in combinations(partitions, 2):
        a, b = max(left)+1, max(right)+1
        if a*b != n or len(set(zip(left, right))) != n:
            continue
        def blocks(p):
            return tuple(tuple(s for s, v in zip(states, p) if v == i) for i in range(max(p)+1))
        cuts.append(dict(factors=(blocks(left), blocks(right)),
                         primitive_selective=_selective(left, right, maps),
                         composed_selective=_selective(left, right, composed)))
    return dict(states=states, transformation_classes=len(composed), cuts=tuple(cuts),
                identity='not_determined')


def from_memory(discovery, *, max_classes=4096):
    """Retain one boundary report per compatible minimum-size predictive model."""
    n, actions = discovery.minimum_states, discovery.actions
    labels = tuple(str(i) for i in range(n))
    return tuple(discover_boundaries(labels, {
        a: {s: labels[m.transitions[i*len(actions)+j]] for i,s in enumerate(labels)}
        for j,a in enumerate(actions)
    }, max_classes=max_classes) for m in discovery.models)

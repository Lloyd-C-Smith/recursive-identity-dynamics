"""Finite repair and persistence. Components are indices, not privileged selves."""
from itertools import combinations
from collections import Counter
from fractions import Fraction


def repair_chain(n, slots, rules):
    """Exact neutral damage/repair Markov chain on occupied sets.

    Rules are (target, prerequisites), with prerequisites a collection of nodes.
    One occupied node is uniformly destroyed; a distinct eligible replacement
    is chosen uniformly. Failed occupancy goes to the absorbing empty set.
    """
    if type(n) is not int or type(slots) is not int or not 1 <= slots <= n <= 12:
        raise ValueError('require 1 <= slots <= n <= 12')
    rules = tuple((t, frozenset(p)) for t, p in rules)
    nodes = set(range(n))
    if any(t not in nodes or t in p or not p <= nodes for t, p in rules):
        raise ValueError('invalid repair prerequisites')
    failed = frozenset()
    chain = {failed: {failed: Fraction(1)}}
    for c in combinations(range(n), slots):
        s = frozenset(c); row = Counter()
        for lost in s:
            live = s - {lost}
            opts = {t for t, p in rules if t not in live and p <= live}
            if not opts:
                row[failed] += Fraction(1, slots)
            for t in opts:
                row[live | {t}] += Fraction(1, slots*len(opts))
        chain[s] = dict(row)
    return chain


def survival_kernel(chain, failed):
    """States guaranteeing indefinite survival under all positive-probability edges."""
    safe = set(chain)-set(failed)
    if any(not row or any(t not in chain or p < 0 for t, p in row.items()) or sum(row.values()) != 1 for row in chain.values()):
        raise ValueError('expected a finite stochastic transition table')
    while True:
        nxt = {s for s in safe if all(t in safe for t, p in chain[s].items() if p > 0)}
        if nxt == safe:
            return frozenset(safe)
        safe = nxt


def internally_repairable(candidate, rules):
    """Each single deletion can be restored by surviving candidate members alone."""
    candidate = frozenset(candidate)
    rules = tuple((t, frozenset(p)) for t, p in rules)
    return bool(candidate) and all(any(t == lost and p <= candidate-{lost} for t, p in rules) for lost in candidate)


def history_feedback_roles(transition, *, recurrent=False):
    """Gate 5 signature on four independently clampable Boolean coordinates.

    Return all (history, gate, readout, external) role assignments. A history
    copy, context-sensitive gate and a gate-dependent external distinction
    must coexist. Optionally require actual recurrent exercise of the gate.
    This is not an invariant under arbitrary redefinition of clamp coordinates.
    """
    from itertools import permutations
    t = tuple(transition)
    if len(t) != 16 or any(type(v) is not int or not 0 <= v < 16 for v in t):
        raise ValueError('expected a total four-bit transition table')
    def bit(s, i):
        return (s >> i) & 1
    cycles = set()
    if recurrent:
        for start in range(16):
            path = []
            while start not in path:
                path.append(start); start = t[start]
            cycles.add(frozenset(path[path.index(start):]))
    result = []
    for h,k,r,e in permutations(range(4)):
        if len({bit(t[s],h) ^ bit(s,r) for s in range(16)}) != 1:
            continue
        sensitive = {s for s in range(16) if bit(t[s]^t[s^(1<<h)],k)}
        if not sensitive:
            continue
        if not any(bit(t[s]^t[s^(1<<e)]^t[s^(1<<k)]^t[s^(1<<k)^(1<<e)],r) for s in range(16)):
            continue
        if recurrent and not any(len({bit(s,h) for s in cycle}) == 2 and
                                 any(s in sensitive and bit(t[s]^s,k) for s in cycle) for cycle in cycles):
            continue
        result.append((h,k,r,e))
    return tuple(result)

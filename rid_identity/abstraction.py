"""Exact finite causal quotients, never an observer or consciousness selector."""
from dataclasses import dataclass
from itertools import product
from math import prod
from .boundaries import _partitions, BoundaryLimit


def canonical(values):
    labels = {}
    return tuple(labels.setdefault(v, len(labels)) for v in values)


def refines(p, q):
    p, q = tuple(p), tuple(q)
    if len(p) != len(q):
        raise ValueError('partitions must have equal domains')
    mapping = {}
    return all(mapping.setdefault(a, b) == b for a, b in zip(p, q))


def _tables(transitions, n):
    if n < 1:
        raise ValueError('state space must be nonempty')
    tables = tuple(tuple(t) for t in transitions)
    if any(len(t) != n or any(type(x) is not int or not 0 <= x < n for x in t) for t in tables):
        raise ValueError('expected total transition tables on state indices')
    return tables


@dataclass(frozen=True)
class CausalQuotient:
    partition: tuple
    transitions: tuple
    depth_classes: tuple


def causal_quotient(outputs, transitions):
    """Coarsest stable partition refining supplied hashable outputs."""
    p = canonical(outputs)
    tables = _tables(transitions, len(p))
    counts = [len(set(p))]
    while True:
        q = canonical((p[i], tuple(p[t[i]] for t in tables)) for i in range(len(p)))
        if p == q:
            break
        p = q
        counts.append(len(set(p)))
    representatives = [p.index(i) for i in range(counts[-1])]
    maps = tuple(tuple(p[t[i]] for i in representatives) for t in tables)
    return CausalQuotient(p, maps, tuple(counts))


def minimal_abstractions(n, transitions):
    """All minimal nonconstant stable partitions, including identity if minimal.

    These need not be complementary product factors. Exhaustive, n <= 8.
    """
    if type(n) is not int or n < 1:
        raise ValueError('n must be a positive integer')
    if n > 8:
        raise BoundaryLimit('at most eight states for exhaustive abstraction')
    tables = _tables(transitions, n)
    valid = sorted((p for p in _partitions(n) if max(p) > 0 and
                    all(refines(p, tuple(p[i] for i in t)) for t in tables)),
                   key=lambda p: (max(p), p))
    minimal = []
    for p in valid:
        if not any(refines(p, q) for q in minimal):
            minimal.append(p)
    return tuple(minimal)


def world_abstraction(world, signature, operations, *, max_states=4096):
    """Bridge to World: enumerate all local configurations and explicit operations.

    Each operation is a callable from a world configuration to another one.
    This is a full preparation model, not a reachable-only or endogenous menu.
    """
    n, size = world.law.states, world.size
    if type(max_states) is not int or max_states < 1:
        raise ValueError('max_states must be positive')
    if prod([n] * size) > max_states:
        raise BoundaryLimit('world abstraction state budget exceeded')
    states = tuple(product(range(n), repeat=size))
    index = {s: i for i, s in enumerate(states)}
    tables = tuple(tuple(index[world.validate(op(s))] for s in states) for op in operations)
    return states, causal_quotient((signature(s) for s in states), tables)

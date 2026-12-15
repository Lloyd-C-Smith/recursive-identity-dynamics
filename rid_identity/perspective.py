"""Sensorimotor profiles, frame sections, temporal access and historical transport."""
from itertools import product
from ._binary import masks, compose, inverse, identity, rank


def sensorimotor_profile(sensory, action, environment=()):
    """(SA, SD_i S^-1), with invertible sensory/action bindings over GF(2)."""
    sensory, action = tuple(sensory), tuple(action)
    n = len(sensory)
    if len(action) != n or not n:
        raise ValueError('bindings must share a nonempty square dimension')
    sinv = inverse(sensory); inverse(action)
    env = tuple(tuple(d) for d in environment)
    if any(len(d) != n for d in env):
        raise ValueError('environmental maps must have the same dimension')
    return compose(sensory, action), tuple(compose(compose(sensory, masks(d, n)), sinv) for d in env)


def shared_roles(n, roles, edges, *, max_assignments=100000):
    """All compatible local role assignments under supplied permutation edges.

    Each edge is (source, destination, permutation), directed convention.
    An empty result is not evidence of absent causal integration.
    """
    if type(n) is not int or type(roles) is not int or n < 1 or roles < 1 or roles**n > max_assignments:
        raise ValueError('invalid or excessive assignment space')
    edges = tuple((i, j, tuple(p)) for i, j, p in edges)
    if any(not 0 <= i < n or not 0 <= j < n or sorted(p) != list(range(roles)) for i, j, p in edges):
        raise ValueError('invalid permutation edge')
    return tuple(s for s in product(range(roles), repeat=n) if all(s[j] == p[s[i]] for i, j, p in edges))


def temporal_access(n, contacts):
    """Exact source sets under simultaneous pairwise exchange of full archives."""
    if type(n) is not int or n < 1:
        raise ValueError('positive site count required')
    sources = [frozenset({i}) for i in range(n)]
    for i, j in contacts:
        if not 0 <= i < n or not 0 <= j < n:
            raise ValueError('invalid contact')
        sources[i] = sources[j] = sources[i] | sources[j]
    return tuple(sources)


def historical_transport(matrix, contrasts):
    """Ranks of initial-history dependence under successive M D_t updates.

    k' = M(a XOR (d AND k)) XOR b. External sequences/offsets are held fixed.
    The rank concerns selector-state dependence, not total physical information.
    """
    matrix = tuple(matrix); n = len(matrix)
    masks(matrix, n)
    current = identity(n); ranks = [n]
    for d in masks(contrasts, n):
        current = compose(tuple(r & d for r in matrix), current)
        ranks.append(rank(current))
    return tuple(ranks)

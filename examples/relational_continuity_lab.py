"""Gauge-invariant relations and temporal transport: a finite research control.

Binary local frames, four fixed positions, complete graph at each of two times.
The graph, position correspondence, and admissible local recodings are supplied.
"""
from collections import Counter, defaultdict
from itertools import combinations, permutations, product

N = 4
EDGES = tuple(combinations(range(N), 2))
TRIANGLES = tuple(combinations(range(N), 3))
EINDEX = {e: i for i, e in enumerate(EDGES)}


def bits(x, n):
    return tuple((x >> i) & 1 for i in range(n))


def pack(values):
    return sum(x << i for i, x in enumerate(values))


def cut(frame):
    f = bits(frame, N)
    return pack(f[i] ^ f[j] for i, j in EDGES)


CUTS = tuple(cut(f) for f in range(1 << N))


def triangle(edge_mask, t):
    return sum((edge_mask >> EINDEX[e]) & 1 for e in combinations(t, 2)) % 2


def spatial_signature(e):
    # Three fundamental triangles through vertex 0: independent cycle basis.
    return pack(triangle(e, t) for t in TRIANGLES if t[0] == 0)


def mixed_signature(before, after, bridge):
    # One square per edge, made of two spatial and two temporal links.
    return before ^ after ^ CUTS[bridge]


def history_signature(before, after, bridge):
    return spatial_signature(before), mixed_signature(before, after, bridge)


def recode(before, after, bridge, g0, g1):
    return before ^ CUTS[g0], after ^ CUTS[g1], bridge ^ g0 ^ g1


def normal_form(before, after, bridge):
    # Choose tree edges at time 0 and all bridges to have zero signs.
    f = pack(0 if i == 0 else ((before >> EINDEX[0, i]) & 1) for i in range(N))
    return recode(before, after, bridge, f, f ^ bridge)


def relabel(edge_mask, p):
    return pack((edge_mask >> EINDEX[tuple(sorted((p[i], p[j])))]) & 1 for i, j in EDGES)


def role_orbits(edge_mask):
    """Permutations preserving the switching class, not a personal identity test."""
    allowed = [p for p in permutations(range(N)) if
               spatial_signature(relabel(edge_mask, p)) == spatial_signature(edge_mask)]
    return tuple(tuple(sorted({p[i] for p in allowed})) for i in range(N))


def run():
    reps = defaultdict(set)
    signatures = Counter()
    per_snapshot_match = Counter()
    examples = {}
    for a, b, h in product(range(64), range(64), range(16)):
        sig = history_signature(a, b, h)
        nf = normal_form(a, b, h)
        assert nf[2] == 0 and all(not ((nf[0] >> EINDEX[0, i]) & 1) for i in range(1, N))
        reps[sig].add(nf)
        signatures[sig] += 1
        same_snapshot = spatial_signature(a) == spatial_signature(b)
        commuting = mixed_signature(a, b, h) == 0
        assert not commuting or same_snapshot
        if same_snapshot:
            per_snapshot_match['preserving' if commuting else 'nonpreserving'] += 1
        if a == b and h == 0:
            examples['preserving'] = (a,b,h)
    assert len(reps) == 512 and all(len(x) == 1 for x in reps.values())
    assert len({next(iter(x)) for x in reps.values()}) == 512
    assert set(signatures.values()) == {128}
    assert per_snapshot_match == {'preserving': 1024, 'nonpreserving': 7168}
    checks = 0
    for sig, v in reps.items():
        rep = next(iter(v))
        for g0, g1 in product(range(16), repeat=2):
            assert history_signature(*recode(*rep,g0,g1)) == sig
            checks += 1
    print('Two-time histories:', sum(signatures.values()))
    print('Gauge classes:', len(reps), '; histories per class:', next(iter(signatures.values())))
    print('Independent frame recoding checks:', checks)
    print('Identical snapshot cycle signatures:', sum(per_snapshot_match.values()), dict(per_snapshot_match))
    # Exhaust all pairs of static snapshots and all candidate temporal bridges.
    bridge_counts = Counter()
    for a,b in product(range(64), repeat=2):
        compatible = [h for h in range(16) if mixed_signature(a,b,h) == 0]
        assert len(compatible) == (2 if spatial_signature(a) == spatial_signature(b) else 0)
        if compatible:
            assert compatible[0] ^ compatible[1] == 15
        bridge_counts[len(compatible)] += 1
    print('Number of preserving temporal bridges for all snapshot pairs:', dict(sorted(bridge_counts.items())))
    # Same static representations; differing mixed history. One local bridge flip.
    a = 0b101010
    good = (a,a,0)
    bad = (a,a,1)
    assert spatial_signature(good[0]) == spatial_signature(bad[0])
    assert spatial_signature(good[1]) == spatial_signature(bad[1])
    assert mixed_signature(*good) == 0 and mixed_signature(*bad).bit_count() == 3
    print('Same-snapshot temporal counterexample: mixed discrepancies', mixed_signature(*bad).bit_count())
    # Change every local binary frame (from fixed references) at both times.
    recoded = recode(*good,15,15)
    assert recoded == good  # global inversion invisible to all relative maps
    # No vertex can be canonically selected on the static K4 from these invariants.
    orbit_shapes = Counter()
    for e in range(64):
        orbits = role_orbits(e)
        assert all(len(o) > 1 for o in orbits)
        orbit_shapes[tuple(sorted(len(o) for o in set(orbits)))] += 1
    print('Static switching-automorphism orbit sizes over 64 snapshots:', dict(sorted(orbit_shapes.items())))
    print('Canonical unique vertex choices: 0/64')
    # A known temporal pairing is supplied by the bridge interface. No token or
    # causal ancestry follows from exact compatibility of measured maps.
    print('Preservation of relational maps is not proof of historical identity.')


if __name__ == '__main__':
    run()

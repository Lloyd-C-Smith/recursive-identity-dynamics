"""C48 reversible countercurrent gas on the integer plane or a periodic grid.

One occupied binary track is one key (x, y, track). Values are tracer labels
for diagnostics. The law reads only keys. All updates return a new dictionary.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from itertools import product
from types import MappingProxyType
from typing import TypeVar

Site = tuple[int, int]
Slot = tuple[int, int, str]
Seed = tuple[tuple[int, int, int], tuple[int, int, int]]
Label = TypeVar("Label")
State = dict[Slot, Label]
Event = tuple[int, int, str, tuple[Label, ...]]
Pairs = tuple[tuple[str, str], ...]

S = (-1, 1)
_velocities: dict[str, tuple[int, int, int]] = {}


def _track(name: str, dy: int, charge: int = 0, dx: int = 0) -> str:
    if name in _velocities:
        raise RuntimeError(f"duplicate track {name}")
    _velocities[name] = (dx, dy, charge)
    return name


# Immutable vertical velocity is a physical constraint on each carrier.
A = MappingProxyType({a: _track(f"A{a:+d}", 1, a) for a in S})
B = MappingProxyType({b: _track(f"B{b:+d}", 1, b, b) for b in S})
U = _track("U", 1)
E1, E2 = _track("E1", 1), _track("E2", 1)
D = MappingProxyType({c: _track(f"D{c:+d}", -1, 5 * c) for c in S})
N, K, I = _track("N", -1), _track("K", -1), _track("I", -1)
F = MappingProxyType({
    (d, c): _track(f"F{d:+d}{c:+d}", -1, 2 * d, c) for d, c in product(S, repeat=2)
})
W = MappingProxyType({w: _track(f"W{w:+d}", -1, w) for w in (-5, 0, 5)})
T = MappingProxyType({t: _track(f"T{t:+d}", -1, t) for t in (-7, -3, 3, 7)})
L = MappingProxyType({
    (d, c): _track(f"L{d:+d}{c:+d}", -1, d) for d, c in product(S, repeat=2)
})
M = MappingProxyType({m: _track(f"M{m:+d}", -1, m) for m in (-6, -4, -2, 2, 4, 6)})
Z = _track("Z", -1)
V = MappingProxyType(_velocities)
del _velocities, _track


def conserved(keys: Iterable[str]) -> tuple[int, int, int]:
    """Count downward and upward tracks and sum their signed charge."""
    down = up = charge = 0
    for track in keys:
        _, dy, q = V[track]
        if dy == -1:
            down += 1
        else:
            up += 1
        charge += q
    return down, up, charge


def _collisions() -> dict[frozenset[str], tuple[str, Pairs]]:
    table: dict[frozenset[str], tuple[str, Pairs]] = {}

    def swap(kind: str, active: Pairs, passive: tuple[str | None, ...]) -> None:
        # A spectator occupies a required slot but keeps its own track.
        pairs = active + tuple((k, k) for k in passive if k is not None)
        before = frozenset(i for i, _ in pairs)
        after = frozenset(j for _, j in pairs)
        if (len(before) != len(pairs) or len(after) != len(pairs)
                or before == after or before in table or after in table):
            raise RuntimeError(f"overlapping {kind} reaction")
        if conserved(before) != conserved(after) or any(V[i][1] != V[j][1] for i, j in pairs):
            raise RuntimeError(f"nonconserving {kind} reaction")
        table[before] = (kind, pairs)
        table[after] = ("reverse " + kind, tuple((j, i) for i, j in pairs))

    # Meeting. Opposed charges need the reserve K to produce the T carrier.
    for a, b, c, u in product(S, S, S, (None, U)):
        base = ((A[a], E1), (B[b], E2), (D[c], F[b, c]))
        if a == b:
            for reserve in (None, K, I):
                swap("two", base + ((N, W[5 * c]),), (u, reserve))
        else:
            swap("three", base + ((N, W[0]), (K, T[5 * c - 2 * b])), (u,))

    # Front and back recruit fresh upward material at distinct sites.
    for passive in product((None, D[-1], D[1]), (None, N), (None, K, I)):
        for d, c in product(S, repeat=2):
            swap("front", ((U, A[d]), (F[d, c], L[d, c])), passive)
            swap("back with T", (
                (U, B[c]), (W[0], M[4 * c - 2 * d]), (T[5 * c - 2 * d], Z),
            ), passive)
        for c in S:
            swap("back", ((U, B[c]), (W[5 * c], M[4 * c])), passive)
    return table


TABLE = MappingProxyType(_collisions())


def collide(state: Mapping[Slot, Label], events: list[Event[Label]] | None = None) -> State[Label]:
    """Apply the local involution everywhere. Unlisted configurations stay fixed.

    Optionally append (x, y, reaction, active input labels) for each reaction.
    Event order across sites is incidental. Labels never participate in lookup.
    """
    sites: dict[Site, dict[str, Label]] = defaultdict(dict)
    for (x, y, track), tracer in state.items():
        if track not in V or type(x) is not int or type(y) is not int:
            raise ValueError(f"invalid slot {(x, y, track)!r}")
        sites[x, y][track] = tracer
    out = dict(state)
    for (x, y), local in sites.items():
        entry = TABLE.get(frozenset(local))
        if entry is None:
            continue
        kind, pairs = entry
        if events is not None:
            events.append((x, y, kind, tuple(local[i] for i, j in pairs if i != j)))
        for track in local:
            del out[x, y, track]
        for i, j in pairs:
            out[x, y, j] = local[i]
    return out


def stream(
    state: Mapping[Slot, Label], back: int = 1, torus: Site | None = None,
) -> State[Label]:
    """Translate occupied tracks one tick. Use back=-1 for inverse streaming.

    On a torus input coordinates must be canonical. Reducing arbitrary inputs
    modulo the dimensions could silently collapse distinct carriers.
    """
    if type(back) is not int or back not in S:
        raise ValueError("back must be 1 or -1")
    if torus is not None:
        width, height = torus
        if any(type(n) is not int or n <= 0 for n in (width, height)):
            raise ValueError("torus dimensions must be positive integers")
    out: State[Label] = {}
    for (x, y, track), tracer in state.items():
        if track not in V or type(x) is not int or type(y) is not int:
            raise ValueError(f"invalid slot {(x, y, track)!r}")
        dx, dy, _ = V[track]
        if torus is None:
            x, y = x + back * dx, y + back * dy
        else:
            if not (0 <= x < width and 0 <= y < height):
                raise ValueError("slot outside torus")
            x, y = (x + back * dx) % width, (y + back * dy) % height
        out[x, y, track] = tracer
    return out


def step(state: Mapping[Slot, Label], torus: Site | None = None) -> State[Label]:
    """Collide then stream."""
    return stream(collide(state), torus=torus)


def inverse(state: Mapping[Slot, Label], torus: Site | None = None) -> State[Label]:
    """Undo streaming first, then apply the same collision involution."""
    return collide(stream(state, -1, torus))


def stock(
    xs: Iterable[int], ys: Iterable[int], signs: Mapping[Site, int] | None = None,
    disabled: Iterable[Site] = (), seed: Seed | None = ((0, 0, 1), (0, 0, 1)),
) -> State[Slot]:
    """Prepare U, D, N, K at each site and optionally add one A and one B.

    The seed triples hold x, y and a sign. Disabled sites replace K with I.
    Unspecified D signs default to +1. Each tracer records its starting slot.
    """
    signs = {} if signs is None else signs
    inert = frozenset(disabled)
    state: State[Slot] = {}
    for x, y in product(xs, ys):
        if type(x) is not int or type(y) is not int:
            raise ValueError("site coordinates must be integers")
        c = signs.get((x, y), 1)
        if type(c) is not int or c not in S:
            raise ValueError("D sign must be 1 or -1")
        for track in (U, D[c], N, I if (x, y) in inert else K):
            state[x, y, track] = (x, y, track)
    if seed is not None:
        for (x, y, h), role in zip(seed, (A, B), strict=True):
            if type(x) is not int or type(y) is not int:
                raise ValueError("seed coordinates must be integers")
            if type(h) is not int or h not in S:
                raise ValueError("seed sign must be 1 or -1")
            track = role[h]
            state[x, y, track] = (x, y, track)
    return state


def mode_exchange(post: Mapping[Slot, Label], sites: Iterable[Site]) -> State[Label]:
    """Diagnostic swap of A and B roles at fixed sign, before streaming."""
    targets = frozenset(sites)
    change = {A[s]: B[s] for s in S} | {B[s]: A[s] for s in S}
    return {
        (x, y, change.get(k, k) if (x, y) in targets else k): tag
        for (x, y, k), tag in post.items()
    }


def counts(state: Mapping[Slot, Label]) -> Counter[Site]:
    """Measure occupation without charge, track identity or tracer labels."""
    return Counter((x, y) for x, y, _ in state)


def tallies(state: Mapping[Slot, Label]) -> tuple[int, int, int]:
    """Return (downward population, upward population, total charge)."""
    return conserved(k for _, _, k in state)

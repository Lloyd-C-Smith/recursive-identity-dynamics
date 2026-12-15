"""C56 closed 3x3 ensemble. Count fresh spatial responses at any site."""

from __future__ import annotations

from collections import Counter
from itertools import combinations, product

from rid_identity import countercurrent as gas

TORUS = (3, 3)
SITES = tuple(product(range(3), repeat=2))
DEADLINES = (7, 10, 13, 16)
EXAMPLE = {0: -1, 2: -1, 5: 1}


def prepare(charges, word):
    """A at three signed sites, U elsewhere. Bit 3*x+y controls D there."""
    if type(word) is not int or not 0 <= word < 512:
        raise ValueError("expected a nine-bit input word")
    if len(charges) != 3 or any(
        type(i) is not int or i not in range(9) or type(c) is not int or c not in gas.S
        for i, c in charges.items()
    ):
        raise ValueError("expected three sites with signed A tracks")
    state = {}
    for i, (x, y) in enumerate(SITES):
        rising = gas.A[charges[i]] if i in charges else gas.U
        source = gas.D[1 if word & (1 << i) else -1]
        for track in (gas.N, gas.K, source, rising):
            state[x, y, track] = (i, "D" if track == source else track)
    state[0, 0, gas.B[1]] = (-1, gas.B[1])
    return state


def _receipt(events):
    # The single B or W permits at most one admission per tick.
    for x, y, kind, tags in events:
        if kind in ("two", "three"):
            return x, y, tags[2][0]
    return None


def _undo(post, sites):
    """Repeat the involution on selected post-collision sites before streaming."""
    block = {slot: tag for slot, tag in post.items() if slot[:2] in sites}
    changed = gas.collide(block)
    if gas.counts(changed) != gas.counts(block) or gas.tallies(changed) != gas.tallies(block):
        raise ArithmeticError("unbalanced intervention")
    return {slot: tag for slot, tag in post.items() if slot[:2] not in sites} | changed


def trace(charges, word, *, cut=None, deadline=6):
    """Direct simulation, optionally undoing reverse fronts at one tick."""
    state = prepare(charges, word)
    first = {}
    movie = []
    for tick in range(deadline + 1):
        events = []
        post = gas.collide(state, events)
        receipt = _receipt(events)
        if receipt:
            first.setdefault(receipt[2], tick)
        if tick == cut:
            post = _undo(post, {(x, y) for x, y, k, _ in events if k == "reverse front"})
        state = gas.stream(post, torus=TORUS)
        movie.append(gas.counts(state))
    return first, movie


def _prefix(state, seen=frozenset(), history=()):
    """Resolve only the signs that matter by tick four, retaining multiplicity."""
    events = []
    post = gas.collide(state, events)
    options = [(post, events)]
    receipt = _receipt(events)
    if receipt and receipt[2] not in seen:
        x, y, index = receipt
        seen = seen | {index}
        # The placeholder + sign has identical spectator eligibility to -.
        alt = state.copy()
        alt[x, y, gas.D[-1]] = alt.pop((x, y, gas.D[1]))
        other = []
        options.append((gas.collide(alt, other), other))
    for after, reactions in options:
        extended = history + ((after, reactions),)
        if len(extended) == 5:
            yield extended, seen
        else:
            yield from _prefix(gas.stream(after, torus=TORUS), seen, extended)


def _following(post):
    events = []
    out = gas.collide(gas.stream(post, torus=TORUS), events)
    return out, events


def _first_fresh(post, seen):
    # The first unread admission time is determined before its sign acts.
    for tick in range(5, max(DEADLINES) + 1):
        post, events = _following(post)
        receipt = _receipt(events)
        if receipt and receipt[2] not in seen:
            return tick
    return max(DEADLINES) + 1


def _restoration(events, next_events):
    # Follow a U made by reverse front into back recruitment one tick later.
    backs = {(x, y, tags[0]) for x, y, k, tags in next_events if k in ("back", "back with T")}
    for x, y, k, tags in events:
        if k == "reverse front" and (x, (y + 1) % 3, tags[0]) in backs:
            return (x, y), tags[1][0]
    return None


def _chain(history, first):
    if first != 6:
        return False
    for tick in (2, 4):
        post, events = history[tick]
        later = history[tick + 1] if tick == 2 else _following(post)
        restored = _restoration(events, later[1])
        if not restored or restored[1] != _receipt(history[tick - 2][1])[2]:
            return False
        # Undo just this restoration. The admission at the same tick
        # consumes B, so no new sign can act on the intervening tick.
        altered = _undo(post, {restored[0]})
        after, _ = _following(altered)
        if _receipt(_following(after)[1]) is not None:
            return False
    return True


def census():
    """All symmetry representatives, retaining misses, losses and rescues."""
    totals = Counter()
    for positions in combinations(range(9), 3):
        for signs in product(gas.S, repeat=3):
            initial = prepare(dict(zip(positions, signs)), 511)
            for history, seen in _prefix(initial):
                mass = 1 << (9 - len(seen))
                totals["starts"] += mass
                post, events = history[4]
                ordinary = _first_fresh(post, seen)
                sites = {(x, y) for x, y, k, _ in events if k == "reverse front"}
                edited = _first_fresh(_undo(post, sites), seen) if sites else ordinary
                if len(seen) == 3:
                    totals["three"] += mass
                    if _chain(history, ordinary):
                        totals["chain"] += mass
                for end in DEADLINES:
                    hit, other = ordinary <= end, edited <= end
                    totals[end, "ordinary"] += mass * hit
                    totals[end, "edited"] += mass * other
                    totals[end, "loss"] += mass * (hit and not other)
                    totals[end, "rescue"] += mass * (other and not hit)
    return totals


if __name__ == "__main__":
    result = census()
    print("Two successive necessary restorations", result["chain"], "/", result["starts"])
    print("First fresh admission anywhere from tick 5 through deadline")
    print("Deadline    Ordinary    Undo at 4     Loss   Rescue")
    for end in DEADLINES:
        print(f"{end:8} {result[end, 'ordinary']:11} {result[end, 'edited']:12}"
              f" {result[end, 'loss']:8} {result[end, 'rescue']:8}")

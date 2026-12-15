"""C49B/C. Does assigning a whole successor help predict physical responses?

Use the reduced birth map of the three-dimensional C49 split extension.
Run both side channels with the original two-dimensional C48 law. The
assignment of whole individuals is never an input to either calculation.
"""
from collections import Counter
from functools import lru_cache
from itertools import permutations, product
import json

from rid_identity import countercurrent as gas
from rid_identity.abstraction import canonical
from rid_identity.individuation import (
    continuation_counts, invariant_blocks, necessity_edges, response_partition,
)


SIGNS = (-1, 1)
SIDES = (0, 1)
SWAPS = tuple(product(SIDES, repeat=2))
# Positions of the two pairs at ticks 2 and 4 must be strictly ordered.
PASTS = tuple(
    (a, b, u, v) for a, b, u, v in product(SIGNS, repeat=4)
    if -1-b-a < 1-v-u and -1-b < 1-v
)
CASES = tuple(product(PASTS, product(range(8), repeat=2)))


@lru_cache(maxsize=128)
def side_prefix(a, b, code, first, second=1):
    """Observe signed displacements at the first two side-plane contacts.

    This is the C48 projection *after* the supplied split. Bit 0 denotes
    inert stock at birth, bits 1 and 2 at the negative and positive exits.
    """
    sites = ((0, 0), (-1, 2), (1, 2))
    inert = [site for bit, site in enumerate(sites) if code & (1 << bit)]
    signs = {(0, 0): first, (first, 2): second}
    state = gas.stock(range(-1, 2), range(-2, 3), signs, inert,
                      seed=((0, 0, a), (0, 0, b)))
    moves = []
    # The panel fixes the second direction at +1. Capacity at a meeting depends
    # only on the two inherited signs and the local reserve, before that turn.
    for tick in range(3):
        after = gas.step(state)
        if tick in (0, 2):
            # Subtract vertical drift from the spatial count on the row
            # below the meeting. A front shifts one unit left or right.
            expected = Counter(x for x, y, t in state if y + gas.V[t][1] == -1)
            actual = Counter(x for x, y, _ in after if y == -1)
            if actual != expected:
                start = sum(x * n for x, n in expected.items())
                end = sum(x * n for x, n in actual.items())
                moves.append((tick, end - start))
        state = after
    return tuple(moves)


def motion(case, trial):
    """Physical response given a side, two parental edits and local controls."""
    history, codes = case
    side, (i, j), sign, (mask, value), exchange = trial
    a, b = history[1-i], history[3-j]
    if exchange:
        a, b = b, a
    code = (codes[side] & ~mask) | value
    return side_prefix(a, b, code, sign)


def panel(swaps, budget=0, inherited_exchange=False):
    # Local projections suffice since the two outgoing planes evolve
    # independently given the common parental switches.
    overrides = [(m, v) for m, v in product(range(8), repeat=2)
                 if m.bit_count() <= budget and v & ~m == 0]
    return product(SIDES, swaps, SIGNS, overrides,
                   SIDES if inherited_exchange else (0,))


def capacity(case, switches=(0, 0)):
    """After two surviving contacts, further stock is supplied in full."""
    return tuple(
        all(len(motion(case, (side, switches, sign, (0, 0), 0))) == 2 for sign in SIGNS)
        for side in SIDES
    )


def ancestry(case):
    return necessity_edges(
        capacity(case), [capacity(case, (1, 0)), capacity(case, (0, 1))]
    )


def pairings(edges):
    return tuple(
        pair for pair in permutations(SIDES)
        if all(j in edges[i] for i, j in enumerate(pair))
    )


def reserve_census():
    """C49B. Only birth and positive-exit reserves vary on each side."""
    counts = Counter()
    reflection = ((0, 1), (1, 0))
    for stocks in product((0, 1, 4, 5), repeat=2):
        case = ((-1, 1, -1, 1), stocks)
        edges = ancestry(case)
        group = (reflection,) if stocks[0] == stocks[1] else ()
        fixed = continuation_counts(edges, 2, group).bijections
        counts[len(pairings(edges)), fixed] += 1
    return sorted((raw, fixed, n) for (raw, fixed), n in counts.items())


def summary(case, task):
    """Prepare sufficient data before any trial. The panel checks minimality."""
    h, codes = case
    switches = ((0, 0),) if task == "ordinary" else SWAPS
    if task in ("ordinary", "parents"):
        # A failed birth hides the entire later obstruction on this branch.
        return tuple(
            (0,) if (k & 1) and h[1-i] != h[3-j] else
            (1, bool(k & 2) and h[3-j] != -1, bool(k & 4) and h[3-j] != 1)
            for k in codes for i, j in switches
        )

    # Keep only those reserve bits that can obstruct a contact.
    opposed = any(h[1-i] != h[3-j] for i, j in SWAPS)
    second_roles = h if task == "inherited" else h[2:]
    relevant = int(opposed)
    if 1 in second_roles:
        relevant |= 2
    if -1 in second_roles:
        relevant |= 4
    return h, tuple(k & relevant for k in codes)


def forecast_census():
    """Compare analytic and simulated equivalence classes, including membership."""
    panels = {
        "ordinary": panel(((0, 0),)),
        "parents": panel(SWAPS),
        "one_override": panel(SWAPS, 1),
        "all_overrides": panel(SWAPS, 3),
        "inherited": panel(SWAPS, 3, True),
    }
    classes = {}
    for task, trials in panels.items():
        observed = response_partition(CASES, trials, motion)
        predicted = canonical(summary(case, task) for case in CASES)
        if observed != predicted:
            raise AssertionError(f"insufficient or redundant summary for {task}")
        classes[task] = len(set(observed))
    return classes


def protection_scores(cases):
    """One birth reserve can be secured before a compulsory left swap."""
    def payoff(case, side):
        history, codes = case
        new = list(codes)
        new[side] &= ~1
        return sum(capacity((history, new), (1, 0)))

    # Group by available evidence, then choose the same protection for
    # each member. Maximise total live sides and break ties by both live.
    payoffs = [tuple(payoff(case, side) for side in SIDES) for case in cases]
    scores = {}
    for name, extra in (
        ("movement", lambda case: ()),
        ("with_pairings", lambda case: pairings(ancestry(case))),
        ("with_one_bit", lambda case: case[1][0] & 1),
        ("full", lambda case: case),
    ):
        groups = {}
        for case, values in zip(cases, payoffs):
            key = summary(case, "ordinary"), extra(case)
            groups.setdefault(key, []).append(values)
        best = [max((sum(arm), arm.count(2)) for arm in zip(*group))
                for group in groups.values()]
        scores[name] = sum(both for total, both in best)
    return scores


def run():
    edges = [ancestry(case) for case in CASES]
    options = [pairings(row) for row in edges]
    live = [case for case in CASES if all(capacity(case))]
    unique_joint = sum(
        len(links) == 1 and bool(row[0] & row[1]) for row, links in zip(edges, options)
    )
    return {
        "stock_census_raw_fixed_frequency": reserve_census(),
        "all_pairings_invariant_blocks": len(invariant_blocks(permutations(SIDES))),
        "preparations": len(CASES),
        "forecast_classes": forecast_census(),
        "number_of_pairings": dict(sorted(Counter(map(len, options)).items())),
        "unique_pairing_with_joint_dependency": unique_joint,
        "both_initially_capable": len(live),
        "both_protected_after_left_exchange": protection_scores(live),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

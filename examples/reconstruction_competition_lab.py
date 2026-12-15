"""C53–C55. When do two material pathways meet, and when is renewal useful?"""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations, product

from rid_identity import countercurrent as gas
from rid_identity.competition import (
    PASSIVE, REGENERATING, common_depth, competing_trials, coordinated_access,
    passive_limits, restoration_counts,
)


def depth_comparison(layers: int = 5) -> tuple[Fraction, Fraction, Fraction]:
    """Enumerate C53 first usable odd depths, with fair exposures and active K."""
    if type(layers) is not int or layers < 1:
        raise ValueError("layers must be a positive integer")
    exposures = list(product((False, True), repeat=layers))
    depths = {bits: tuple(2*i + 1 for i, avail in enumerate(bits) if avail)
              for bits in exposures}
    shared = independent = opposite = 0
    for bits, first in depths.items():
        shared += common_depth(first, first) is not None
        other = depths[tuple(not bit for bit in bits)]
        opposite += common_depth(first, other) is not None
        for second in depths.values():
            independent += common_depth(first, second) is not None
    size = len(exposures)
    return Fraction(shared, size), Fraction(independent, size**2), Fraction(opposite, size)


def _arm_field(word, order):
    """C54. Install 68 particles at tick -4, including remote compensators."""
    c, left_d, right_d, q_left, q_right, middle, left_u, right_u, near, far = word
    state = {}
    remote = 100

    def put(x, y, *tracks):
        for k in tracks:
            state[x, y, k] = (x, y, k)

    def spare(y, k):
        nonlocal remote
        remote += 1
        put(remote, y, k)

    def beam(x, tick, s):
        put(x, tick+4, gas.N, gas.K, gas.D[s])
        spare(tick+4, gas.D[-s])

    put(-2, 0, gas.A[1], gas.B[1])
    beam(-2, -4, 1)
    for x in (-2, 0):
        put(x, -4, gas.U)
    beam(0, 0, c)
    for x in (-1, 0, 1):
        put(x, -6, gas.U)
    beam(-1, 2, left_d)
    beam(1, 2, right_d)
    for x in (-2, 0, 2):
        beam(x, 4, near)

    # All three controls permute exactly the same local stock on row -8.
    stock = (
        gas.B[1] if middle == 1 else gas.E1,
        gas.U if left_u == 1 else gas.E1,
        gas.A[-q_left], gas.A[q_right],
        gas.U if right_u == 1 else gas.E1,
        gas.B[-1] if middle == -1 else gas.E1,
    )
    for x, index in zip((-6, -2, -1, 1, 2, 6), order, strict=True):
        put(x, -8, stock[index])
    for track in (gas.B[-middle], gas.A[q_left], gas.A[-q_right],
                  gas.E1 if left_u == 1 else gas.U, gas.E1 if right_u == 1 else gas.U):
        spare(-8, track)
    for x in (-5, -3, -1, 1, 3, 5):
        put(x, -14, gas.U)
    for x in (-5, -3, 3, 5):
        beam(x, 10, far)
    return state


def arm_audit() -> dict[str, Fraction]:
    """Direct C54 gas check of three placements on all 1,024 ten-sign words."""
    reference = None
    result = {}
    for name, order in (("ordinary", (0, 1, 2, 3, 4, 5)),
                        ("A exchanged", (0, 1, 3, 2, 4, 5)),
                        ("fixed deep", (1, 2, 5, 0, 3, 4))):
        received = Fraction()
        for word in product(gas.S, repeat=10):
            state = _arm_field(word, order)
            budget = (gas.counts(state), Counter(k for _, _, k in state))
            if reference is None:
                reference = budget
            if budget != reference or len(state) != 68:
                raise AssertionError("inconsistent supply")
            contacts = []
            for t in range(-4, 11):
                events = []
                state = gas.stream(gas.collide(state, events))
                contacts.extend(t for _, y, kind, _ in events
                                if y == 0 and kind in ("two", "three"))
            if contacts[:3] != [-4, 0, 2]:
                raise AssertionError("common prefix lost")
            if contacts[3:]:
                # Seven fair signs, three independent biases at 3/4.
                received += Fraction(3**word[3:6].count(1), 128 * 4**3)
        result[name] = received
    return result


def placement_census() -> dict[tuple[int, ...], tuple[int, int]]:
    """Return (all four rows received, any regeneration) in numbers of words."""
    census = {}
    for slots in combinations(range(8), 3):
        records = competing_trials(slots)
        census[slots] = (sum(len(r.rows) == 4 for r in records),
                         sum(r.regenerated for r in records))
    return census


def run(full_audit: bool = False) -> None:
    print("C53 | Five layers with shared, independent and opposite exposures")
    print(*depth_comparison())
    print("C54 | Aligned, independent and inverted supply")
    print(coordinated_access(), coordinated_access(middle=Fraction(1, 2)),
          coordinated_access(middle=Fraction(1, 4)))
    if full_audit:
        audit = arm_audit()
        print("C54 | Three fixed placements, 1,024 weighted words each")
        for name, probability in audit.items():
            print(name, probability)
        if (audit["ordinary"] != coordinated_access() or audit["fixed deep"] != 1
                or audit["A exchanged"] != coordinated_access(side=Fraction(1, 4))):
            raise AssertionError("C54 placement comparison failed")

    print("C55 | Every word, 56 placements, four groups measured anywhere")
    census = placement_census()
    best = max(score for score, n in census.values() if not n)
    print("Fully regenerating", census[REGENERATING][0], "of 128")
    print("Best without regeneration", best, "of 128")
    for control in ("displace_residue", "exchange_supply"):
        trials = competing_trials(control=control)
        print(control, sum(len(t.rows) == 4 for t in trials), "of 128")
    bypass = competing_trials(PASSIVE, control="disable_neighbour")
    print("After disabling neighbour, three remaining groups only",
          sum(t.rows == {1, 3, 5} for t in bypass), "of 128")

    print("C55 | Separate wider field, completions and fair-sign probability")
    print("blocks   complete   probability    passive unknown    passive informed")
    for m in (3, 6, 12):
        complete = sum(restoration_counts(m))
        chance = Fraction(complete, 16**m)
        blind, informed = passive_limits(m)
        print(f"{m:6} {complete:10} {float(chance):13.5g} {blind:18} {informed:19}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-audit", action="store_true", help="run the C54 physical census")
    run(parser.parse_args().full_audit)

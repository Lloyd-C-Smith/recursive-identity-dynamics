"""C56 physical intervention and exact probabilities of later reception.

Run with --full-audit to include a 32-exposure gas trajectory and a search
of all deterministic four-state accumulators for the stated initial law.
"""

import argparse
from fractions import Fraction
from itertools import permutations, product
from random import Random

from rid_identity.countercurrent import counts
from rid_identity.futures import ReconstructionEnsemble, forecast, reversal_census
from rid_identity.reconstruction import prepare_field, run_field


def physical_witness():
    """Same last exposure and future. Exchange the measured residue position."""
    down = ((1, -1),) * 4
    up = ((1, 1),) * 3 + down[-1:]
    packets = ((-1, 1, 1, -1, -1),) * 3
    reverse = (packets[0][:-1] + (1,),) + packets[1:]
    actual = run_field(1, down, packets)
    other = run_field(1, up, packets)
    flipped = run_field(1, down, reverse)
    if any(measured != forecast(1, history, inputs) for measured, history, inputs in (
        (actual, down, packets), (other, up, packets), (flipped, down, reverse)
    )):
        raise AssertionError("physical recruitment or sign response differs from the reduction")
    if (actual == other or run_field(1, down, packets, donor=up) != other or
            run_field(1, up, packets, donor=down) != actual):
        raise AssertionError("moving the acquired position did not exchange the responses")
    pilot = [run_field(1, h, packets, mirror=False) for h in (down, up)]
    if pilot[0] != pilot[1]:
        raise AssertionError("the original, failed coupling now distinguishes histories")
    return {
        name: tuple(int(p.responds) for p in readings)
        for name, readings in (("history 1", actual), ("history 2", other),
                               ("reverse first probe", flipped), ("failed coupling", pilot[0]))
    }


def audit_field():
    """One reproducible physical trajectory, separate from the ensemble means."""
    rng = Random(56)
    pairs = tuple(tuple(rng.choices((-1, 1), k=2)) for _ in range(32))
    probes = [tuple(rng.choices((-1, 1), k=5)) for _ in range(8)]
    probes[0] = probes[0][:3] + (-1, probes[0][-1])
    field = prepare_field(0, pairs, probes)
    measured = run_field(0, pairs, probes)
    if measured != forecast(0, pairs, probes):
        raise AssertionError("full trajectory differs from analytic prediction")
    return len(field), len(counts(field)), tuple(int(x.responds) for x in measured)


def _score_table(table):
    # Integer masses, initially 1/8 each. Every transition adds a factor of
    # 4 for cue noise and 16 for regime changes to the common denominator.
    negative = positive = [1] * 4
    for _ in range(32):
        left, right = [0] * 4, [0] * 4
        for i, (m, p) in enumerate(zip(negative, positive)):
            lo, hi = table[2*i], table[2*i+1]
            left[lo] += 3*m
            left[hi] += m
            right[lo] += p
            right[hi] += 3*p
        negative = [a*15+b for a, b in zip(left, right)]
        positive = [b*15+a for a, b in zip(left, right)]
    # Give each table the better readout for each terminal state.
    return sum(max(a, b) for a, b in zip(negative, positive))


def audit_accumulators():
    """All stationary four-state tables, uniform start, fixed 32-cue horizon."""
    reference = (0, 1, 0, 2, 1, 3, 2, 3)
    orbit = set()
    for perm in permutations(range(4)):
        relabelled = [0] * 8
        for state, cue in product(range(4), range(2)):
            relabelled[2*perm[state]+cue] = perm[reference[2*state+cue]]
        orbit.add(tuple(relabelled))
    best = _score_table(reference)
    if Fraction(best, 8 * 64**32) != ReconstructionEnsemble().alignment():
        raise AssertionError("counter alignment mismatch")
    ties = set()
    for table in product(range(4), repeat=8):
        score = _score_table(table)
        if score > best:
            raise AssertionError(f"better four-state table at this horizon {table}")
        if score == best:
            ties.add(table)
    if ties != orbit:
        raise AssertionError("maximizers differ from state relabellings")
    return len(ties)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-audit", action="store_true")
    args = parser.parse_args()
    print("Matched physical witness (responds at each of three offers)")
    for name, response in physical_witness().items():
        print(f"{name:24}", response)
    print("\n32 exposures, switch probability 1/16. Exact ensemble, rounded for display")
    print(f"{'Treatment':24} {'First':>10} {'Mean':>10} {'All eight':>10}")
    model = ReconstructionEnsemble()
    profiles = {name: model.profile(name) for name in
                ("retain", "reflex", "shuffle", "scramble", "invert", "no_feedback", "hold")}
    plans = [model.precommitted(word) for word in product((-1, 1), repeat=8)]
    profiles["best fixed completion"] = max(plans, key=lambda row: row.complete)
    if len({row.mean for row in plans}) != 1:
        raise AssertionError("fixed schedules have unequal expected access")
    for name, row in profiles.items():
        print(f"{name:24} {float(row.by_probe[0]):10.4%} {float(row.mean):10.4%} "
              f"{float(row.complete):10.4%}")
    print("Holding the acquired choice is a mathematical benchmark.")
    print("Fixed plans ignore history. Feedback improves mean access here but loses on completion.")
    print("\nSeparate diagnostic cuts with exactly three switches")
    print(reversal_census())
    if args.full_audit:
        print("Full field (particles, occupied sites, probe responses)", audit_field())
        print("Maximizers among 65,536 update tables", audit_accumulators())


if __name__ == "__main__":
    main()

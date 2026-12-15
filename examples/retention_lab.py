"""C51–C53. Separate holding a setting, choosing a record and using its content."""

from fractions import Fraction
from itertools import product
from statistics import mean

from rid_identity.retention import (
    AgeState, delayed_reception, donor_access, independent_clock_bound,
    lag_profile, matched_retention, reception_witness,
)


def payload_flips() -> tuple[int, int, int]:
    """Count all admitted payload contrasts and test whether any affect passage.

    The routing orientation is absorbed in the left sign of the routing pair.
    The independent impulse can be either sign even when the junction passes.
    """
    pairs = tuple(product((-1, 1), repeat=2))
    tested = changed_signs = changed_reception = 0
    for records in product(pairs, repeat=4):
        for route in pairs:
            state = AgeState(records, route)
            x, y = records[-state.age]
            for impulse in (-1, 1):
                left, _ = state.receive(x * y, -1, impulse)
                right, _ = state.receive(x * y, 1, impulse)
                tested += 1
                changed_signs += left != right
                changed_reception += reception_witness(left, right) is not None
    return tested, changed_signs, changed_reception


def run() -> dict:
    """Calculate all comparisons from the supplied laws and input measures."""
    holds = {arm: matched_retention(arm) for arm in ("intact", "invert", "erase", "scramble")}
    rates = {
        "no writes": mean(delayed_reception(write=0)),
        "every write": mean(delayed_reception()),
        "half writes": mean(delayed_reception(write=Fraction(1, 2))),
        "synchronous reflex": mean(delayed_reception(reflex=True)),
    }
    three, four = lag_profile(3), lag_profile(4)
    q3, q4 = three.older_after, four.older_after
    pooled = (q3 + q4) / 2
    ages = {
        "feedback": (three.mean + four.mean) / 2,
        "always older": mean(lag_profile(lag, fixed_age=4).mean for lag in (3, 4)),
        "always newer": mean(lag_profile(lag, fixed_age=3).mean for lag in (3, 4)),
        "independent clock upper bound": independent_clock_bound(),
    }
    donors = {
        "same source class": donor_access(q3, q4),
        "matched route frequency": donor_access(pooled, pooled),
        "opposite source class": donor_access(q4, q3),
    }
    return {
        "holds": holds, "delayed": rates, "ages": ages, "transfer": donors,
        "payload": payload_flips(),
    }


if __name__ == "__main__":
    results = run()
    print("C51   Matched retention      Same     Opposite     Pooled")
    for name, (same, other) in results["holds"].items():
        print(f"  {name:22} {str(same):>7}  {str(other):>10}  {str((same + other) / 2):>9}")
    for label, key in (
        ("C51   Mean reception over 24 launches, switch probability 1/8", "delayed"),
        ("C52   Mean reception over 32 launches, fixed lags with equal prior", "ages"),
        ("C52   Routing transfer to fresh records", "transfer"),
    ):
        print(label)
        for name, value in results[key].items():
            print(f"  {name:32} {float(value):.5%}")
    tested, changed, distinguished = results["payload"]
    print("C53   C52 admitted payload flips")
    print(f"  {tested} comparisons, {changed} changed working states, "
          f"{distinguished} with any change in future passage")

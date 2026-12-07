"""Exact bounded-reference calibration for a positive affine instrument.

The true lower and upper references lie in [0,e] and [1-e,1]. Each
may drift by at most d between epochs (0 <= d <= e < 1/2). Normalized
readings are exact or given as simultaneous valid intervals in [0,1].
This is partial identification, not a claim of trusted calibration.
"""
from .adaptive import _unit


def normalized(target, low, high):
    """Normalize a reading between two ordered instrument references."""
    target, low, high = map(_unit, (target, low, high))
    if not low <= target <= high or high == low:
        raise ValueError("require low <= target <= high and low < high")
    return (target-low)/(high-low)


def _interval(value):
    if isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise ValueError("reading interval requires two endpoints")
        lo, hi = map(_unit, value)
        if lo > hi:
            raise ValueError("reading interval must be ordered")
        return lo, hi
    x = _unit(value)
    return x,x


def change_bounds(before, after, *, reference_error, reference_drift):
    """Sharp bounds for true before-minus-after under the stated assumptions.

    Interval readings can incorporate sampling uncertainty supplied by the host;
    this function does not construct or validate their statistical coverage.
    For fixed readings, the extreme reference values solve a linear program.
    The extrema remain sharp for independent rectangular reading intervals by
    monotonicity of positive affine calibration in each normalized reading.
    """
    e,d = _unit(reference_error), _unit(reference_drift)
    if not 0 <= d <= e < .5:
        raise ValueError("require 0 <= reference_drift <= reference_error < 0.5")
    b0,b1 = _interval(before)
    a0,a1 = _interval(after)

    def exact(delta):
        if delta < 0:
            lo,hi = exact(-delta)
            return -hi,-lo
        return (1-2*e+d)*delta-d, (1-d)*delta+d

    lo,hi = exact(b0-a1)[0], exact(b1-a0)[1]
    return {"minimum_decline": lo, "maximum_decline": hi,
            "critical_normalized_change": d/(1-2*e+d),
            "direction": "decrease" if lo > 1e-12 else "increase" if hi < -1e-12 else
                         "unchanged" if lo == hi == 0 else "undetermined"}

"""Deterministic observational capacity, relative to specified preparations."""
from .abstraction import canonical, refines, causal_quotient


def compare_channels(left, right):
    """Compare left to right: equivalent, refines, coarsens, incomparable.

    Equality of output partitions, not equality of output labels or noisy channels.
    """
    left, right = canonical(left), canonical(right)
    finer, coarser = refines(left, right), refines(right, left)
    return ('equivalent' if finer and coarser else 'refines' if finer else
            'coarsens' if coarser else 'incomparable')


def capacity_quotient(channels, transitions):
    """Minimal all-word capacity profile for a finite configuration space."""
    channels = tuple(canonical(c) for c in channels)
    if len({len(c) for c in channels}) != 1 or not channels or not channels[0]:
        raise ValueError('channels require a common nonempty preparation set')
    return causal_quotient(channels, transitions)

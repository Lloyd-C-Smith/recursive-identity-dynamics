"""Linear historical inheritance and finite profile-preservation tests."""
from itertools import combinations
from ._binary import rank, masks
from .abstraction import refines


def preserves_profile(compressed, profile):
    """The complete stipulated future profile factors through the compression."""
    return refines(compressed, profile)


def recoverable(rows, target):
    rows, target = tuple(rows), tuple(target)
    return rank(rows+target) == rank(rows)


def recovery_supports(rows, target, *, max_carriers=16):
    """All inclusion-minimal sets of carrier indices spanning target row masks."""
    rows, target = tuple(rows), tuple(target)
    if len(rows) > max_carriers:
        raise ValueError('carrier budget exceeded')
    rank(rows+target)  # Validate masks even if target is empty.
    minimal = []
    for k in range(len(rows)+1):
        for c in combinations(range(len(rows)), k):
            support = frozenset(c)
            if not any(s <= support for s in minimal) and recoverable((rows[i] for i in c), target):
                minimal.append(support)
    return tuple(minimal)


def communication_bits(local, remote, target):
    """Minimum linear message width if remote plus local span the target.

    A sender need not know the target itself. None denotes impossible recovery.
    """
    local, remote, target = tuple(local), tuple(remote), tuple(target)
    if not recoverable(local+remote, target):
        return None
    return rank(local+target)-rank(local)


def causal_dependencies(transfer, width):
    """For a linear transfer, exact source-bit dependencies of each successor."""
    return tuple(frozenset(i for i in range(width) if r & (1 << i)) for r in masks(transfer, width))

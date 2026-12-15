"""Finite tests of continuity relative to a supplied physical relation.

Parents and successors are independently indexed from zero. A symmetry
permutes each layer separately. There is no built-in ancestry criterion.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import prod
from typing import Callable, Hashable, Iterable, TypeVar

from .abstraction import canonical


_Permutation = tuple[int, ...]
_Symmetry = tuple[_Permutation, _Permutation]
_Case = TypeVar("_Case")
_Trial = TypeVar("_Trial")


@dataclass(frozen=True)
class ContinuationCounts:
    """Numbers of equivariant deterministic functions and complete bijections."""

    functions: int
    bijections: int


def necessity_edges(
    baseline: Iterable[bool], interventions: Iterable[Iterable[bool]]
) -> tuple[frozenset[int], ...]:
    """Link each intervention to the successors losing a baseline capacity.

    Pass one row per parent intervention and one boolean per successor.
    Existing failures, rescues and effects requiring joint interventions
    cannot generate edges under this specific definition.
    """
    initial = tuple(baseline)
    if any(type(flag) is not bool for flag in initial):
        raise ValueError("baseline capacities must be booleans")
    rows = []
    for outcomes in interventions:
        after = tuple(outcomes)
        if len(after) != len(initial) or any(type(flag) is not bool for flag in after):
            raise ValueError("expected one boolean per successor")
        rows.append(frozenset(j for j, live in enumerate(initial) if live and not after[j]))
    return tuple(rows)


def _permutation(values: Iterable[int], size: int) -> _Permutation:
    result = tuple(values)
    if (len(result) != size or any(type(i) is not int for i in result)
            or set(result) != set(range(size))):
        raise ValueError("expected a permutation of the layer")
    return result


def _orbits(size: int, generators: list[_Permutation]) -> list[set[int]]:
    remaining = set(range(size))
    orbits = []
    while remaining:
        first = min(remaining)
        orbit, pending = {first}, [first]
        while pending:
            i = pending.pop()
            for g in generators:
                if g[i] not in orbit:
                    orbit.add(g[i])
                    pending.append(g[i])
        remaining.difference_update(orbit)
        orbits.append(orbit)
    return orbits


def _extends(parent: int, target: int, generators: list[_Symmetry]) -> bool:
    # Propagate f(gp)=g f(p). A conflict means the stabiliser of the
    # representative moves its proposed image, possibly via a long word.
    image = {parent: target}
    pending = [parent]
    while pending:
        i = pending.pop()
        for left, right in generators:
            j, s = left[i], right[image[i]]
            if j not in image:
                image[j] = s
                pending.append(j)
            elif image[j] != s:
                return False
    return True


def _permanent(weights: list[list[int]]) -> int:
    # One column per successor orbit. Combine prefixes using the same columns.
    counts = {0: 1}
    for row in weights:
        updated: dict[int, int] = {}
        for mask, count in counts.items():
            for j, weight in enumerate(row):
                bit = 1 << j
                if weight and not mask & bit:
                    chosen = mask | bit
                    updated[chosen] = updated.get(chosen, 0) + count * weight
        counts = updated
    return counts.get((1 << len(weights)) - 1, 0)


def continuation_counts(
    eligible: Iterable[Iterable[int]],
    successor_count: int,
    symmetries: Iterable[tuple[Iterable[int], Iterable[int]]] = (),
) -> ContinuationCounts:
    """Count single-successor maps and bijections for the generated group.

    Each row lists eligible successor indices for one parent. Each generator
    is a pair of permutations (parents, successors) preserving this relation.
    Omit generators for labelled counts. The bijection count uses subset
    dynamic programming, exponential in the number of successor orbits.
    """
    if type(successor_count) is not int or successor_count < 0:
        raise ValueError("expected a nonnegative successor count")
    rows = []
    for targets in eligible:
        values = tuple(targets)
        if any(type(j) is not int or not 0 <= j < successor_count for j in values):
            raise ValueError("invalid successor index")
        rows.append(frozenset(values))

    generators = []
    for parents, successors in symmetries:
        left = _permutation(parents, len(rows))
        right = _permutation(successors, successor_count)
        if any({right[j] for j in row} != rows[left[i]] for i, row in enumerate(rows)):
            raise ValueError("symmetry changes the eligibility relation")
        generators.append((left, right))

    sources = _orbits(len(rows), [p for p, _ in generators])
    targets = _orbits(successor_count, [s for _, s in generators])
    choices = []
    weights = []
    for source in sources:
        i = min(source)
        valid = {j for j in rows[i] if _extends(i, j, generators)}
        choices.append(len(valid))
        # The image of a transitive orbit is a whole orbit. It maps
        # bijectively precisely when the two finite orbit sizes agree.
        weights.append([
            len(valid & target) if len(source) == len(target) else 0
            for target in targets
        ])
    bijections = _permanent(weights) if len(sources) == len(targets) else 0
    return ContinuationCounts(prod(choices), bijections)


def invariant_blocks(
    assignments: Iterable[Iterable[int]],
) -> tuple[tuple[frozenset[int], frozenset[int]], ...]:
    """Smallest parent blocks with identical image sets in every given bijection.

    A row specifies the successor of each parent. Provide a nonempty family
    of complete pairings. An empty family supplies no evidence for continuity.
    """
    rows = [tuple(row) for row in assignments]
    if not rows:
        raise ValueError("at least one admissible pairing is required")
    size = len(rows[0])
    for row in rows:
        _permutation(row, size)
    # Pull all edges back through the first pairing. The connected
    # components are orbits of the resulting permutations of the parents.
    inverse = {child: parent for parent, child in enumerate(rows[0])}
    generators = [tuple(inverse[j] for j in row) for row in rows[1:]]
    return tuple(
        (frozenset(block), frozenset(rows[0][i] for i in block))
        for block in _orbits(size, generators)
    )


def response_partition(
    preparations: Iterable[_Case],
    experiments: Iterable[_Trial],
    response: Callable[[_Case, _Trial], Hashable],
) -> tuple[int, ...]:
    """Give each preparation its exact response class under a finite panel.

    Responses must be deterministic and hashable. The output uses RID's
    canonical labels in order of first occurrence, for use with refines().
    """
    panel = tuple(experiments)
    return canonical(tuple(response(case, trial) for trial in panel) for case in preparations)

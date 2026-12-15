"""Exact finite-horizon retention experiments with two distinct contact laws.

C51 delays the consequence of a choice. C52 routes one of two record ages.
These are working-state projections before spent material returns. Only the
analyst scores passage or has access to the lag defining the input ensemble.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from fractions import Fraction
from itertools import product

Pair = tuple[int, int]
Contact = tuple[int, int, int]  # medium, incoming payload, independent impulse
_SIGNS = (-1, 1)
_PAIRS = tuple(product(_SIGNS, repeat=2))
_HALF = Fraction(1, 2)
_EIGHTH = Fraction(1, 8)


def _probability(value: int | Fraction) -> Fraction:
    if type(value) not in (int, Fraction) or not 0 <= value <= 1:
        raise ValueError("probability must be an int or Fraction in [0, 1]")
    return Fraction(value)


def _check_length(contacts: int) -> None:
    if type(contacts) is not int or contacts < 1:
        raise ValueError("contacts must be a positive integer")


def _product(pair: Pair) -> int:
    return pair[0] * pair[1]


def _return(launch: Pair, medium: int, payload: int, impulse: int) -> Pair:
    right = payload if _product(launch) == medium else impulse
    return launch[0] * payload, launch[1] * right


def matched_retention(control: str = "intact") -> tuple[Fraction, Fraction]:
    """C51 one-step hold rates for matching and opposing current settings.

    Generate a retained pair from a previous launch. Independently prepare
    the current signs and draw both selectors fairly. An erased history uses
    an independent fair pair. A scramble replaces just the right arm.
    """
    if control not in ("intact", "invert", "erase", "scramble"):
        raise ValueError("unknown retention control")
    holds = Counter()
    totals = Counter()
    # The spare is independent of the return and present in all arms.
    for medium, prior, payload, impulse, spare in product(
        _SIGNS, _PAIRS, _SIGNS, _SIGNS, _PAIRS
    ):
        memory = _return(prior, medium, payload, impulse)
        if control == "invert":
            memory = (memory[0], -memory[1])
        elif control == "erase":
            memory = spare
        elif control == "scramble":
            memory = (memory[0], spare[1])
        for current in _PAIRS:
            match = _product(current) == medium
            for left, right in product(*zip(current, memory)):
                holds[match] += left * right == _product(current)
                totals[match] += 1
    return Fraction(holds[True], totals[True]), Fraction(holds[False], totals[False])


def delayed_reception(
    contacts: int = 24, *, switch: Fraction = _EIGHTH,
    write: Fraction = Fraction(1), reflex: bool = False,
) -> tuple[Fraction, ...]:
    """C51 passage probabilities for each launch, including failed prefixes.

    The medium reverses independently after each launch. A common write
    enables the delayed return with probability `write`. The faster reflex
    replaces both active signs directly on a write, changing the latency.
    """
    _check_length(contacts)
    if type(reflex) is not bool:
        raise ValueError("reflex must be a boolean")
    rho = 1 - 2 * _probability(switch)
    w = _probability(write)
    # Signed moments relative to the current medium. The pending launch
    # predates the first tested medium, so its initial contribution is zero.
    active = mixed = stored = previous = Fraction(0)
    rates = []
    for t in range(contacts):
        rates.append((1 + active) / 2)
        incoming = w * rho**2 * (previous + int(t > 0)) / 2
        previous = active
        if reflex:
            active = rho * (1 - w) * active + incoming
        else:
            active = rho * (active + 2 * mixed + stored) / 4
            mixed = rho * (1 - w) * (mixed + stored) / 2
            stored = rho * (1 - w) * stored + incoming
    return tuple(rates)


@dataclass(frozen=True)
class AgeState:
    """C52 clean working signs. Records are ordered from oldest to newest."""

    records: tuple[Pair, Pair, Pair, Pair]
    routing: Pair

    def __post_init__(self) -> None:
        if type(self.records) is not tuple or len(self.records) != 4:
            raise ValueError("four records are required")
        for pair in (*self.records, self.routing):
            if type(pair) is not tuple or len(pair) != 2 or any(
                type(v) is not int or v not in _SIGNS for v in pair
            ):
                raise ValueError("expected pairs of signs (-1, +1)")

    @property
    def age(self) -> int:
        """Which record the current routing pair selects before contact."""
        return 4 if _product(self.routing) == 1 else 3

    @property
    def products(self) -> tuple[int, ...]:
        """Four record products and routing product, sufficient for passage."""
        return tuple(map(_product, self.records)) + (_product(self.routing),)

    def receive(self, medium: int, payload: int, impulse: int) -> tuple[AgeState, bool]:
        """Return the next working state and sensitivity to the payload."""
        if any(type(v) is not int or v not in _SIGNS for v in (medium, payload, impulse)):
            raise ValueError("contacts require signs (-1, +1)")
        launch = self.records[-self.age]
        admitted = _product(launch) == medium
        right = payload if admitted else impulse
        routing = (self.routing[0] * payload, self.routing[1] * right)
        record = _return(launch, medium, payload, impulse)
        return AgeState((*self.records[1:], record), routing), admitted


def _selected(products: tuple[int, ...]) -> int:
    return products[0] if products[-1] == 1 else products[1]


def _advance(products: tuple[int, ...], medium: int, noise: int) -> tuple[int, ...]:
    # noise is the product of the two independent impulses. Actual outlet
    # product is +1 on admission, regardless of the incoming sign.
    launch = _selected(products)
    factor = 1 if launch == medium else noise
    return (*products[1:4], launch * factor, products[-1] * factor)


def reception_witness(a: AgeState, b: AgeState) -> tuple[Contact, ...] | None:
    """Shortest common continuation separating C52 passage, or None if none.

    Search pairs of the 32 possible product states. A common positive payload
    and either independent sign cover both possible products on a miss.
    """
    start = (a.products, b.products)
    queue = deque([(start, ())])
    seen = {start}
    while queue:
        (left, right), prefix = queue.popleft()
        if left == right:
            continue
        for medium, noise in _PAIRS:
            word = prefix + ((medium, 1, noise),)
            if _selected(left) != _selected(right):
                return word
            pair = (_advance(left, medium, noise), _advance(right, medium, noise))
            if pair not in seen:
                seen.add(pair)
                queue.append((pair, word))
    return None


@dataclass(frozen=True)
class LagProfile:
    """Exact passage curve and probability of choosing age four after it."""

    reception: tuple[Fraction, ...]
    older_after: Fraction

    @property
    def mean(self) -> Fraction:
        return sum(self.reception, Fraction(0)) / len(self.reception)


def lag_profile(
    lag: int, contacts: int = 32, *, error: Fraction = _EIGHTH,
    fixed_age: int | None = None,
) -> LagProfile:
    """Propagate every C52 clean product state for a fixed lag-three/four source.

    If supplied, `fixed_age` externally clamps the selector throughout.
    Each initial sign product and each prehistory sign is independently fair.
    """
    _check_length(contacts)
    if type(lag) is not int or lag not in (3, 4):
        raise ValueError("lag must be 3 or 4")
    if fixed_age is not None and (type(fixed_age) is not int or fixed_age not in (3, 4)):
        raise ValueError("fixed_age must be 3 or 4")
    e = _probability(error)
    # A state is four medium signs and five working products. Integer weights
    # give every row the same mass, including both noise signs on a hit.
    rows = {}
    for past in product(_SIGNS, repeat=4):
        for working in product(_SIGNS, repeat=5):
            if fixed_age is not None and working[-1] != (1 if fixed_age == 4 else -1):
                continue
            edges = Counter()
            hits = 0
            for medium, noise in _PAIRS:
                weight = e.numerator if medium != past[-lag] else e.denominator - e.numerator
                nxt = _advance(working, medium, noise)
                if fixed_age is not None:
                    nxt = (*nxt[:4], working[-1])
                edges[((*past[1:], medium), nxt)] += weight
                hits += weight * (_selected(working) == medium)
            rows[past, working] = (hits, tuple(edges.items()))
    weights = dict.fromkeys(rows, 1)
    rates = []
    for _ in range(contacts):
        updated = Counter()
        hits = 0
        for state, mass in weights.items():
            count, edges = rows[state]
            hits += mass * count
            for next_state, weight in edges:
                updated[next_state] += mass * weight
        weights = updated
        rates.append(Fraction(hits, sum(weights.values())))
    old = sum(mass for (_, work), mass in weights.items() if work[-1] == 1)
    return LagProfile(tuple(rates), Fraction(old, sum(weights.values())))


def donor_access(older_at_three: Fraction, older_at_four: Fraction, *,
                 error: Fraction = _EIGHTH) -> Fraction:
    """C52 transfer to fresh records in an equal mixture of fixed lag classes.

    Arguments give the probability of selecting the older record conditional
    on each recipient class. The donor supplies only the routing pair.
    """
    q3, q4 = _probability(older_at_three), _probability(older_at_four)
    return _HALF + (1 - 2 * _probability(error)) * (1 + q4 - q3) / 8


def independent_clock_bound(contacts: int = 32, *, error: Fraction = _EIGHTH) -> Fraction:
    """C52 upper bound for schedules independent of every input and record.

    Optimise each target launch separately under a fair mixture of the two
    fixed lags. A single schedule need not realise all these optima together.
    """
    _check_length(contacts)
    rho = 1 - 2 * _probability(error)
    corr = [sum((rho ** (d // lag) for lag in (3, 4) if d % lag == 0),
                Fraction(0)) / 2 for d in range(contacts)]
    total = Fraction(0)
    for target in range(contacts):
        best = [Fraction(0)] * (target + 1)
        for d in range(target - 3, -1, -1):
            for prev in (d + 3, d + 4):
                if prev <= target:
                    best[d] = max(best[d], (corr[prev] + best[prev]) / 2)
        total += (1 + best[0]) / 2
    return total / contacts

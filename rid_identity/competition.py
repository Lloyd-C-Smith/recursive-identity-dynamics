"""Material supply and competing contacts in the C48 countercurrent gas.

The C53 and C54 reductions require the specific depth and release geometries
in docs/competition.md. The finite C55 census measures spatial differences
directly. The longer C55 count uses a separate repeated field.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import comb
from typing import Iterable, Literal

from . import countercurrent as gas


def common_depth(front: Iterable[int], back: Iterable[int]) -> int | None:
    """Return the shared first usable depth, or None if the two arms miss.

    A carrier is recruited at its own first usable depth. A later shared
    opportunity cannot undo an earlier mismatch in the C53 construction.
    """
    def earliest(depths: Iterable[int]) -> int | None:
        first = None
        for depth in depths:
            if type(depth) is not int or depth < 1:
                raise ValueError("depths must be positive integers")
            if first is None or depth < first:
                first = depth
        return first

    f, b = earliest(front), earliest(back)
    return f if f == b else None


def coordinated_access(
    side: Fraction = Fraction(3, 4), middle: Fraction = Fraction(3, 4),
) -> Fraction:
    """Exact later reception under the C54 depth-four reduction.

    The two arguments are independent probabilities of positive supply
    orientations. The common incident sign, turn and outer supply are fair.
    The only scored opportunities are on row zero at ticks 4 and 10.
    """
    if not all(type(p) in (Fraction, int) and 0 <= p <= 1 for p in (side, middle)):
        raise ValueError("supply probabilities must be exact fractions in [0, 1]")
    access = Fraction()
    for c, turn, q, m, outer in product(gas.S, repeat=5):
        # A turn requires the middle arm. Otherwise use the outer supply.
        vertical = q == c
        diagonal = (m == c) if turn == -1 else (outer == 1)
        if vertical == diagonal:  # both shallow or both deep
            weight = (side if q == 1 else 1-side) * (middle if m == 1 else 1-middle)
            access += Fraction(weight, 8)
    return access


# The eight upward sites, numbered left to right within each row.
SUPPLY_SITES = ((-1, -3), (0, -3), (1, -3),
                (-2, -5), (-1, -5), (0, -5), (1, -5), (2, -5))
PROBE_SITES = ((3, -1), (0, 1), (-1, 3), (1, 3), (-2, 5), (0, 5), (2, 5))
REGENERATING = (0, 1, 2)
PASSIVE = (1, 4, 6)
Word = tuple[int, ...]
Control = Literal["intact", "displace_residue", "exchange_supply", "disable_neighbour"]


def competing_field(word: Word, neutral: Iterable[int] = REGENERATING) -> gas.State[gas.Slot]:
    """Prepare all 39 particles of the finite C55 field at tick -1.

    Supply three distinct U positions in SUPPLY_SITES and seven independent
    signs in PROBE_SITES order. Distant counter-signs balance the inventory.
    """
    slots = tuple(neutral)
    if (len(slots) != 3 or any(type(i) is not int or i not in range(8) for i in slots)
            or len(set(slots)) != 3):
        raise ValueError("choose three distinct supply positions from 0 through 7")
    if len(word) != 7 or any(type(s) is not int or s not in gas.S for s in word):
        raise ValueError("expected seven signs, each +1 or -1")
    field = {}

    def put(x: int, y: int, track: str) -> None:
        field[x, y, track] = (x, y, track)

    put(0, -1, gas.A[1])
    put(-1, -1, gas.B[1])
    put(3, -1, gas.A[-1])
    put(3, -1, gas.B[-1])
    for index, (x, y) in enumerate(SUPPLY_SITES):
        put(x, y, gas.U if index in slots else gas.A[1])
    for (x, y), sign in zip(PROBE_SITES, word, strict=True):
        put(x, y, gas.D[sign])
        put(x, y, gas.N)
        if y != -1:
            put(x, y, gas.K)
        put(x + 100, y, gas.D[-sign])
    return field


def _exchange(field: gas.State[gas.Slot], a: gas.Slot, b: gas.Slot) -> None:
    """Exchange particles in place, preserving site counts and track totals."""
    u = (a[0], a[1], b[2])
    v = (b[0], b[1], a[2])
    if a not in field or b not in field or u in field or v in field:
        raise ValueError("supply exchange unavailable in this preparation")
    field[u], field[v] = field.pop(b), field.pop(a)


@dataclass(frozen=True)
class CompetitionTrial:
    """First count-sensitive collision tick for each beam, including misses."""

    word: Word
    first_changes: tuple[int | None, ...]
    conversions: tuple[tuple[int, int, int], ...]  # tick, x, y for each new U

    @property
    def regenerated(self) -> bool:
        return bool(self.conversions)

    @property
    def rows(self) -> frozenset[int]:
        """Starting rows with at least one signal that affected motion."""
        return frozenset(y for (_, y), tick in zip(PROBE_SITES, self.first_changes, strict=True)
                         if tick is not None)


def _movie(
    word: Word, slots: tuple[int, ...], control: Control,
) -> tuple[tuple[tuple[int, int, int], ...], list[Counter[gas.Site]]]:
    field = competing_field(word, slots)
    if control == "disable_neighbour":
        _exchange(field, (3, -1, gas.A[-1]), (-1, -3, gas.A[1]))
    conversions = []
    frames = []
    for tick in range(-1, 5):
        if tick == 2 and control == "displace_residue":
            for x in gas.S:
                source = (x, -2, gas.L[1, x])
                if source in field:
                    field[-x, -2, source[2]] = field.pop(source)
        if tick == 3 and control == "exchange_supply":
            c = word[1]
            _exchange(field, (c, -1, gas.U), (-c, -1, gas.A[1]))
        events = []
        field = gas.stream(gas.collide(field, events))
        # The reverse-front reaction is a forward-time conversion of A to U.
        conversions.extend((tick, x, y) for x, y, kind, _ in events if kind == "reverse front")
        frames.append(gas.counts(field))
    return tuple(conversions), frames


def competing_trials(
    neutral: Iterable[int] = REGENERATING, *, control: Control = "intact",
) -> tuple[CompetitionTrial, ...]:
    """Compare all seven single-sign reversals on all 128 words.

    Changes to a matched copy are diagnostics. Exchanging the regenerated
    supply requires the fully regenerating placement. Disabling the neighbour
    uses the passive placement and also removes a previously demanded input.
    """
    slots = tuple(neutral)
    if control not in ("intact", "displace_residue", "exchange_supply", "disable_neighbour"):
        raise ValueError("unknown competition control")
    if control == "exchange_supply" and set(slots) != set(REGENERATING):
        raise ValueError("exchange_supply requires the regenerating placement")
    if control == "disable_neighbour" and set(slots) != set(PASSIVE):
        raise ValueError("disable_neighbour requires the passive placement")
    movies = {w: _movie(w, slots, control) for w in product(gas.S, repeat=7)}
    result = []
    for word, (conversions, frames) in movies.items():
        changes = []
        for i, s in enumerate(word):
            other = word[:i] + (-s,) + word[i+1:]
            paired = zip(frames, movies[other][1], strict=True)
            first = next((t for t, (a, b) in enumerate(paired, start=-1) if a != b), None)
            changes.append(first)
        result.append(CompetitionTrial(word, tuple(changes), conversions))
    return tuple(result)


def restoration_counts(blocks: int) -> tuple[int, ...]:
    """Complete C55 wider-field words by number of compulsory conversions.

    The coefficient of z**r in 2(1+z)(2+z)**(blocks-1) counts words
    requiring r restorations. The input space has 16**blocks words.
    """
    if type(blocks) is not int or blocks < 1:
        raise ValueError("blocks must be a positive integer")
    counts = [0] * (blocks+1)
    for k in range(blocks):
        term = comb(blocks-1, k) * 2**(blocks-k)
        counts[k] += term
        counts[k+1] += term
    return tuple(counts)


def passive_limits(blocks: int) -> tuple[int, int]:
    """Sharp wider-field passive optima for complete triples of blocks.

    Return (best mean under unknown fair interference, best with advance
    knowledge of the sides). Neither rival knows the offered sign word.
    """
    if type(blocks) is not int or blocks < 1 or blocks % 3:
        raise ValueError("exact optima require a positive multiple of three")
    return 2**(4*blocks//3), 2**(5*blocks//3)

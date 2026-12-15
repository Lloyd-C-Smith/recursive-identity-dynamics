"""Reversible three-slot transport on a line or a periodic ring.

A state is a sparse set of occupied (cell, channel) pairs. All cells use the
same collision permutation, then S stays, L moves left and R moves right.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from itertools import product

Slot = tuple[int, str]
State = frozenset[Slot]
Context = tuple[int, int, int, int]
_CHANNELS = ("S", "L", "R")
_VELOCITY = (0, -1, 1)


@dataclass(frozen=True)
class Transport:
    """A homogeneous, occupation-preserving permutation and optional period.

    Rule digit k is the local output for input k in S + 2L + 4R order.
    A finite initial state on the line has an empty background on both sides.
    """

    rule: str
    period: int | None = None
    _forward: tuple[int, ...] = field(init=False, repr=False)
    _reverse: tuple[int, ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.rule, str) or sorted(self.rule) != list("01234567"):
            raise ValueError("expected a permutation of the digits 0 through 7")
        table = tuple(map(int, self.rule))
        if any(i.bit_count() != j.bit_count() for i, j in enumerate(table)):
            raise ValueError("each collision must preserve occupation")
        if self.period is not None and (type(self.period) is not int or self.period < 3):
            raise ValueError("a ring needs at least three cells")
        object.__setattr__(self, "_forward", table)
        object.__setattr__(self, "_reverse", tuple(table.index(i) for i in range(8)))

    def _site(self, x: int) -> int:
        if type(x) is not int:
            raise ValueError("cell index must be an integer")
        return x if self.period is None else x % self.period

    def slot(self, x: int, channel: str) -> Slot:
        """Return the canonical slot address, wrapping only on the ring."""
        if channel not in _CHANNELS:
            raise ValueError("expected S, L or R")
        return self._site(x), channel

    def state(self, occupied: Iterable[Slot]) -> State:
        """Prepare a binary state, rejecting duplicate slots even across a seam."""
        result: set[Slot] = set()
        for cell, channel in occupied:
            key = self.slot(cell, channel)
            if key in result:
                raise ValueError(f"duplicate occupied slot {key}")
            result.add(key)
        return frozenset(result)

    def cell(self, state: State, x: int) -> tuple[int, int, int]:
        """Read the complete S, L, R frame in a prepared state."""
        i = self._site(x)
        return (int((i, "S") in state), int((i, "L") in state), int((i, "R") in state))

    def exchange(self, state: State, first: Slot, second: Slot) -> State:
        """Swap two slot values in a copy, preserving total occupation."""
        a, b = self.slot(*first), self.slot(*second)
        return state if (a in state) == (b in state) else state.symmetric_difference((a, b))

    def balanced_flip(self, state: State, target: Slot, *, receiver: int, ticks: int) -> State:
        """Flip a slot on a ring using a spare beyond the receiver's causal cone.

        The partner may depend on the preparation. Its distance is strictly
        greater than the steps left, so it cannot affect the receiver by the
        deadline. This is an analyst intervention in a matched copy.
        """
        if self.period is None:
            raise ValueError("use an explicit exchange on the line")
        if type(ticks) is not int or ticks < 0:
            raise ValueError("ticks must be a nonnegative integer")
        target = self.slot(*target)
        receiver = self._site(receiver)
        for offset in range(-(self.period // 2), (self.period + 1) // 2):
            if abs(offset) <= ticks:
                continue
            for channel in _CHANNELS:
                partner = self.slot(receiver + offset, channel)
                if (partner in state) != (target in state):
                    return self.exchange(state, target, partner)
        raise ValueError("no opposite slot beyond the receiver's causal cone")

    def _advance(self, state: State, backwards: bool) -> State:
        # Inverse streaming precedes inverse collision. Empty triples are fixed.
        cells: dict[int, int] = {}
        for x, channel in state:
            if x != self._site(x):
                raise ValueError("prepare ring coordinates with state() before stepping")
            j = _CHANNELS.index(channel)
            if backwards:
                x = self._site(x - _VELOCITY[j])
            cells[x] = cells.get(x, 0) | (1 << j)
        table = self._reverse if backwards else self._forward
        result = set()
        for x, code in cells.items():
            for j, channel in enumerate(_CHANNELS):
                if table[code] & (1 << j):
                    dest = x if backwards else self._site(x + _VELOCITY[j])
                    result.add((dest, channel))
        return frozenset(result)

    def step(self, state: State) -> State:
        """Return one collision and stream from a state prepared via state()."""
        return self._advance(state, False)

    def inverse(self, state: State) -> State:
        """Undo one full tick."""
        return self._advance(state, True)

    def trace(self, state: State, ticks: int) -> tuple[State, ...]:
        """Return the initial state and each subsequent tick without edits."""
        if type(ticks) is not int or ticks < 0:
            raise ValueError("ticks must be a nonnegative integer")
        result = [state]
        for _ in range(ticks):
            result.append(self.step(result[-1]))
        return tuple(result)

    def reciprocal_contexts(self) -> frozenset[Context]:
        """Find (S_i, L_i, S_{i+1}, R_{i+1}) supporting reciprocal raw copies.

        For all values of R_i and L_{i+1}, both cross the bond into the
        opposite cell and both stationary values stay fixed. Flipping either
        old record must make the opposite record insensitive to its new input.
        """
        table = self._forward
        contexts: set[Context] = set()
        for s, left, t, right in product(range(2), repeat=4):
            # R_i and L_{i+1} affect separate collisions. Test the two
            # input values in each independently, including a partner flip.
            a, b = s + 2 * left, t + 4 * right
            if all((table[a + 4*x] & 5) == s + 4*x and
                   (table[b + 2*x] & 3) == t + 2*x for x in (0, 1)):
                a, b = a ^ 2, b ^ 4
                if not ((table[a] ^ table[a + 4]) & 4 or
                        (table[b] ^ table[b + 2]) & 2):
                    contexts.add((s, left, t, right))
        return frozenset(contexts)

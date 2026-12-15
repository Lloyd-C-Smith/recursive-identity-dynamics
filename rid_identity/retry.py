"""C84. Follow a missed input until the labelled periodic gas repeats."""
from __future__ import annotations

from dataclasses import dataclass

from . import countercurrent as gas
from .access import ADMIT


@dataclass(frozen=True)
class Crossing:
    tick: int
    signs: tuple[int, int]
    carriers: tuple[gas.Slot, gas.Slot]
    reserve: bool
    admitted: bool


@dataclass(frozen=True)
class Orbit:
    first_reads: tuple[tuple[int, int], ...]
    period: int
    crossings: tuple[Crossing, ...]


def _redirect(state):
    """Reverse the heading of D7's L deposit, preserving charge and position."""
    slot, = (k for k, origin in state.items() if origin[:2] == (2, 1)
             and origin[2] in gas.D.values() and k[2] in gas.L.values())
    d, c = next(key for key, track in gas.L.items() if track == slot[2])
    target = slot[:2] + (gas.L[d, -c],)
    before = gas.tallies(state)
    if target in state:
        raise ArithmeticError("destination occupied")
    state[target] = state.pop(slot)
    if gas.tallies(state) != before:
        raise ArithmeticError("redirect changed inventory")


def retry(word: int = 129, *, redirect: int | None = None) -> Orbit:
    """Run the 3 × 3 field. Bit i sets D_i positive. D0 must be positive.

    The optional one-tick edit acts just before collision. A first read
    means a forward admission of that particular input, even if later undone.
    """
    if type(word) is not int or not 0 < word < 512 or not word & 1:
        raise ValueError("expected a nine-bit integer with D0 positive")
    if redirect is not None and (type(redirect) is not int or redirect not in (12, 18)):
        raise ValueError("redirect must be 12, 18 or None")
    signs = {divmod(i, 3): 1 if word >> i & 1 else -1 for i in range(9)}
    state = gas.stock(range(3), range(3), signs, [(1, 2)], seed=((0, 0, -1), (0, 0, -1)))
    target = (1, 2, gas.D[signs[1, 2]])
    reads, crossings = {}, []
    cut = redirect or 2
    start = None
    # A guard against a broken replay is never treated as evidence of loss.
    for t in range(400):
        if t == redirect:
            _redirect(state)
        if t == cut:
            start = state.copy()
        elif state == start:
            return Orbit(tuple(reads.items()), t - cut, tuple(crossings))

        events = []
        post = gas.collide(state, events)
        for _, _, kind, participants in events:
            if kind in ADMIT:
                x, y, _ = next(p for p in participants if p[2] in gas.D.values())
                reads.setdefault(3 * x + y, t)
        if t in (2, 23) and state.get((1, 0, target[2])) == target:
            front = [a for a in gas.S if (1, 0, gas.A[a]) in state]
            rear = [b for b in gas.S if (1, 0, gas.B[b]) in state]
            if front and rear:
                a, b = front[0], rear[0]
                carriers = (state[1, 0, gas.A[a]], state[1, 0, gas.B[b]])
                crossings.append(Crossing(t, (a, b), carriers, (1, 0, gas.K) in state,
                                          reads.get(5) == t))
        state = gas.stream(post, torus=(3, 3))
    raise ArithmeticError("labelled recurrence not established")

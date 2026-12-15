"""C48. Does an earlier sign change the need for a reserve on fresh carriers?"""

from __future__ import annotations

from collections import Counter
from itertools import product

from rid_identity import countercurrent as gas

# Union of all possible future signal addresses through the next three meetings.
FUTURE = ((1, 6), (0, 8), (2, 8), (-1, 10), (1, 10), (3, 10))
Frame = tuple[tuple[int, int, int], ...]
Movie = tuple[Frame, ...]


def prepare(
    first: int, future: dict[gas.Site, int], inert: bool, *, balance: bool = False,
) -> gas.State[gas.Slot]:
    """Run the entire preloaded field to the common encounter at tick six."""
    signs = {(0, 0): first, (-1, 2): 1, (1, 2): -1, (0, 4): 1}
    if balance:
        # A second initial signal compensates the first outside the active path.
        signs[2, 0] = -first
    if set(future) != set(FUTURE):
        raise ValueError("supply one sign at each future address")
    state = gas.stock(
        range(-4, 6), range(-12, 13), signs | future,
        disabled={(1, 6)} if inert else (),
    )
    original = gas.tallies(state)
    old = set()
    for meeting, x in enumerate((0, first, 0)):
        # A fresh meeting cohort must have left the previous one entirely behind.
        cohort = {tag for (i, y, _), tag in state.items() if (i, y) == (x, 0)}
        if old & cohort:
            raise AssertionError("a meeting carrier was reused")
        old.update(cohort)
        events = []
        state = gas.stream(gas.collide(state, events))
        kind = "two" if meeting == 0 or (meeting == 1 and first == 1) else "three"
        if len(events) != 1 or events[0][:3] != (x, 0, kind):
            raise AssertionError("unexpected prefix collision")
        state = gas.step(state)

    at_contact = {k: tag for (x, y, k), tag in state.items() if (x, y) == (1, 0)}
    expected = {
        gas.A[-first]: (1, -6, gas.U),
        gas.B[1]: (0, -6, gas.U),
    }
    for k in (gas.I if inert else gas.K, gas.D[future[1, 6]], gas.N):
        expected[k] = (1, 6, k)
    if at_contact != expected or old.intersection(at_contact.values()):
        raise AssertionError("incorrect participant origins")
    if original != gas.tallies(state):
        raise AssertionError("charge or population changed")
    return state


def exchange_charge(
    left: gas.State[gas.Slot], right: gas.State[gas.Slot],
) -> tuple[gas.State[gas.Slot], gas.State[gas.Slot]]:
    """Swap the A signs at the common encounter, keeping each tracer in place."""
    after = (left.copy(), right.copy())
    for state, sign in zip(after, (1, -1)):
        state[1, 0, gas.A[-sign]] = state.pop((1, 0, gas.A[sign]))
    return after


def measure(state: gas.State[gas.Slot]) -> tuple[Movie, int]:
    """Measure all spatial counts, removing free vertical drift at the cut.

    This subtraction aligns earlier exhaust across histories. Within a treatment
    the background drift is identical across all 64 choices of future signs.
    """
    baseline = Counter((x, y, gas.V[k][1]) for x, y, k in state)
    movie = []
    meetings = 0
    for tick in range(1, 7):
        events = []
        state = gas.stream(gas.collide(state, events))
        meetings += sum(kind in ("two", "three") for _, _, kind, _ in events)
        residual = gas.counts(state)
        for (x, y, dy), number in baseline.items():
            residual[x, y + tick * dy] -= number
        movie.append(tuple(sorted((x, y, n) for (x, y), n in residual.items() if n)))
    return tuple(movie), meetings


def run() -> dict[str, tuple[int, int]]:
    """Return the two numbers of distinct movies under each paired treatment."""
    treatments = ("stock", "inert", "balanced inert", "balanced inert, A swapped")
    records = {name: (Counter(), Counter()) for name in treatments}
    for word in product(gas.S, repeat=len(FUTURE)):
        future = dict(zip(FUTURE, word))
        ordinary = [prepare(first, future, False) for first in gas.S]
        inert = [prepare(first, future, True) for first in gas.S]
        paired = [prepare(first, future, True, balance=True) for first in gas.S]
        if gas.tallies(paired[0]) != gas.tallies(paired[1]):
            raise AssertionError("unbalanced transfer control")
        swapped = exchange_charge(*paired)
        observations = []
        for name, states in zip(treatments, (ordinary, inert, paired, swapped)):
            pair = tuple(measure(state) for state in states)
            for counts, (movie, _) in zip(records[name], pair):
                counts[movie] += 1
            observations.append(pair)
        full, off, balanced, exchanged = observations
        if off != balanced or exchanged != balanced[::-1]:
            raise AssertionError("reception did not follow the transplanted sign")
        if full[0] != full[1] or full[0] != off[0] or (off[0][1], off[1][1]) != (3, 0):
            raise AssertionError("unmatched motion or contact controls")
    return {name: (len(left), len(right)) for name, (left, right) in records.items()}


if __name__ == "__main__":
    print("C48 | Distinct motion records over 64 matched fields per history")
    print(f"{'Reserve and transfer':<30} {'-++':>5} {'+-+':>5}")
    for treatment, (left, right) in run().items():
        print(f"{treatment:<30} {left:5} {right:5}")

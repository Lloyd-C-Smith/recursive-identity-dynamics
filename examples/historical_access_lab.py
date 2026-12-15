"""C38 local roles, C42 hidden dependencies and C43 delayed diagnostics."""

from collections import Counter
from itertools import product

from rid_identity.transport import State, Transport


def bond_census(rule: str) -> dict:
    """Test every four-cell start, counting transitions at bond (0, 1)."""
    ring = Transport(rule, period=4)
    contexts = ring.reciprocal_contexts()

    def present(state, site):
        s, left, _ = ring.cell(state, site)
        t, _, right = ring.cell(state, site + 1)
        return (s, left, t, right) in contexts

    slots = tuple(product(range(4), "SLR"))
    transitions = Counter()
    ambiguous = []
    lost = 0
    silent = 0
    for word in range(1 << len(slots)):
        state = ring.state(slot for j, slot in enumerate(slots) if word & (1 << j))
        after = ring.step(state)
        if ring.inverse(after) != state:
            raise AssertionError("lost information in a reversible step")
        bonds = tuple(i for i in range(4) if present(state, i))
        if len(bonds) > 1:
            ambiguous.append(word)
        key = (0 in bonds, present(after, 0))
        transitions[key] += 1
        if key == (True, True):
            # Exchange two *arriving* bits in a matched copy. Are the only
            # changed slots the two records, and is the role now absent?
            alternative = ring.step(ring.exchange(state, (0, "R"), (1, "L")))
            if after ^ alternative == {(0, "L"), (1, "R")} and not present(alternative, 0):
                lost += 1
                # Vary the two next inputs independently in the altered
                # world. Their six collision outputs still encode both bits.
                incoming = {(0, "R"), (1, "L")}
                records = {(0, "L"), (1, "R")}
                outputs = records | {(0, "S"), (1, "S"), (3, "L"), (2, "R")}
                responses = [
                    ring.step((alternative - incoming) | choice)
                    for choice in (set(), {(0, "R")}, {(1, "L")}, incoming)
                ]
                if len({response & outputs for response in responses}) != 4:
                    raise AssertionError("lost an input from the joint collision outputs")
                silent += len({response & records for response in responses}) == 1
    return dict(contexts=contexts, transitions=transitions,
                ambiguous=tuple(ambiguous), losses_after_swap=lost, silent_pairs=silent)


_RING = Transport("02164357", period=61)
_LINE = Transport("02164357")
_FIXED = [(i, "R") for i in (-14, -12, -8, -7, -5, -3, -2, 10)]
_FIXED += [(i, "S") for i in (0, 1, 3, 4, 6, 9, 10, 12)]
_INPUTS = ((0, "R"), (-10, "R"), (5, "L"), (-26, "R"), (13, "L"))


def _start(world: Transport, word: tuple[int, ...]) -> State:
    # Each zero leaves a complementary occupation beyond the early test.
    start = 30 if world.period else -40
    slots = [slot if bit else (start + j // 3, "SLR"[j % 3])
             for j, (slot, bit) in enumerate(zip(_INPUTS, word))]
    return world.state(_FIXED + slots)


def receiver_trace(word: tuple[int, ...], *, reverse_h=False, reverse_q=False,
                   bypass=False, challenge=None) -> dict[int, tuple[int, int, int]]:
    """Return C42 receiver frames for one balanced five-bit preparation.

    The two optional early edits reverse the stored readings. The bypass
    exchanges S2 and R1. A later challenge at the same tick reverses L2 or R2.
    """
    if len(word) != 5 or any(bit not in (0, 1) for bit in word):
        raise ValueError("expected five binary inputs H, A, B, C, D")
    if challenge not in (None, "L", "R"):
        raise ValueError("challenge must be L, R or None")
    state = _start(_RING, word)
    frames = {}
    for tick in range(-1, 27):
        if (tick == 0 and reverse_h) or (tick == 10 and reverse_q):
            state = _RING.balanced_flip(state, (0, "S"), receiver=0, ticks=26-tick)
        if tick == 20:
            if bypass:
                state = _RING.exchange(state, (2, "S"), (1, "R"))
            if challenge:
                state = _RING.balanced_flip(state, (2, challenge), receiver=0, ticks=6)
        if len(state) != 21:
            raise AssertionError("occupation mismatch")
        frames[tick] = _RING.cell(state, 0)
        if tick < 26:
            state = _RING.step(state)
    return frames


def compare_routes() -> dict:
    """Independent simulation versus the conditional readout equations."""
    matched = 0
    separated = Counter()
    for word in product(range(2), repeat=5):
        for first, second in product((False, True), repeat=2):
            h, a, b, c, d = word
            h ^= first
            q = (a if h else b) ^ second
            panels = []
            for bypass in (False, True):
                trials = {cause: receiver_trace(word, reverse_h=first, reverse_q=second,
                                                bypass=bypass, challenge=cause)
                          for cause in (None, "L", "R")}
                frames = trials[None]
                readings = tuple(frames[t][0] for t in (0, 10, 26))
                if readings != (h, q, c if q else d):
                    raise AssertionError("unexpected reading")
                # Only the selected upstream vacancy can block D. If Q is
                # one, C gets through even when this path is obstructed.
                vulnerable = "R" if h and not bypass else "L"
                for channel in ("L", "R"):
                    expected = c if q else (0 if channel == vulnerable else d)
                    if trials[channel][26][0] != expected:
                        raise AssertionError("unexpected response to upstream edit")
                panels.append(trials)
            ordinary, exchanged = panels
            matched += ordinary[None] == exchanged[None]
            for channel in ("L", "R"):
                separated[channel] += ordinary[channel][26][0] != exchanged[channel][26][0]
    return {"matching_traces": matched, "separated_by_challenge": dict(separated)}


def diagnostics() -> dict:
    """Test the eight inputs on which the bypass actually moves matter."""
    late = []
    timely = 0
    for b, c, d in product(range(2), repeat=3):
        word = (1, 0, b, c, d)
        for world in (_RING, _LINE):
            state = world.trace(_start(world, word), 21)[-1]  # tick -1 to 20
            other = world.exchange(state, (2, "S"), (1, "R"))
            if state == other:
                raise AssertionError("inactive comparison")
            if world.period:
                trajectories = [world.trace(s, 77) for s in (state, other)]
                late.append(next((t for t, (x, y) in enumerate(zip(*trajectories), 20)
                                  if world.cell(x, 0) != world.cell(y, 0)), None))
            else:
                # C43 supplied diagnostic. Act at 21, before D arrives.
                readings = []
                for current in (state, other):
                    edited = world.exchange(world.step(current), (0, "S"), (0, "L"))
                    trace = world.trace(edited, 7)
                    if world.cell(trace[5], 0)[0] != d:
                        raise AssertionError("lost D at tick 26")
                    readings.append(world.cell(trace[7], 0)[0])
                if readings != [d, 0]:
                    raise AssertionError("unexpected diagnostic at tick 28")
                timely += readings[0] != readings[1]
    return {"ring_first_differences": tuple(late), "line_separated_at_28": timely}


def run() -> None:
    for rule in ("02164537", "04231657"):
        result = bond_census(rule)
        print("C38", rule, "bond transitions", dict(result["transitions"]),
              "lost after exchange", result["losses_after_swap"],
              "both records silent", result["silent_pairs"],
              "states with several bonds", len(result["ambiguous"]))
    print("C42", compare_routes())
    print("C43", diagnostics())


if __name__ == "__main__":
    run()

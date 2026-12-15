"""C56 field preparation and physical readouts for the C48 countercurrent gas.

All sources, controls and compensating particles are present at launch. The
four-position memory and coupling geometry are supplied by this preparation.
The evolution law has no access to a predicted age, hit, or regime.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, NamedTuple

from . import countercurrent as gas

Pair = tuple[int, int]
Probe = tuple[int, int, int, int, int]
Policy = Literal["retain", "reflex", "invert", "older", "newer"]
Field = gas.State[gas.Slot]
_COLUMNS = (-9, -6, 6, 9)


class ProbeReading(NamedTuple):
    """Did the newer record recruit the stock, and did the probe change motion?"""

    uses_newer: bool
    responds: bool


def _put(state: Field, x: int, y: int, track: str) -> None:
    slot = x, y, track
    if slot in state:
        raise ValueError(f"overlapping initial tracks at {slot}")
    state[slot] = slot


def _handoff(exposures: int) -> int:
    return 1 + 44 * exposures


def _stage(column: int, index: int) -> int:
    return column + 2 * index


def _lane(column: int, index: int, sign: int) -> int:
    return _stage(column, index) + (16 if sign > 0 else 8)


def _exposures(
    state: Field, index: int, pairs: Sequence[Pair], policy: Policy, mirror: bool, offset: int,
    padding: int,
) -> None:
    # A rising track stays on layer v=(t-y)/2. The marker moves along u=(t+y)/2=0.
    # A release at layer v can send it right by d columns before it meets U at v+d.
    polarity = -1 if mirror else 1
    length = len(pairs)

    def mask(v: int, x: int, release: bool) -> None:
        sign = polarity if release else -polarity
        _put(state, x, -2 * v, gas.A[sign])
        _put(state, x - padding - 48 * length, -2 * v, gas.A[-sign])

    # A real seed collision forms the marker at the selected starting position.
    base = -18 - 24 * length
    seed = _stage(base, index) - 1
    for track in (gas.A[polarity], gas.B[polarity], gas.D[1], gas.N):
        _put(state, seed, 0, track)
    _put(state, seed + padding, 0, gas.D[-1])
    _put(state, seed + 1, -2, gas.U)

    for j, (q, r) in enumerate(pairs):
        middle = 1 + 44 * j + 24
        end = middle + 20
        for k in range(4):
            x = _stage(base, k)
            # Reserve the same slots even when the reflex discards the old index.
            possible = {_lane(base, h, s) for h in (k, 2) for s in gas.S}
            target = _lane(base, 2 if policy == "reflex" else k, q)
            for dest in sorted(possible):
                mask(middle - (dest - x), x, dest == target)

        for sign in gas.S:
            for k in range(4):
                x = _lane(base, k, sign)
                _put(state, x, -2 * middle, gas.U)
                # Prearrange both lanes. Only one can contain the moving marker.
                for delta in gas.S:
                    h = min(3, max(0, k + delta))
                    dest = _stage(base + 24, h)
                    mask(end - (dest - x), x, delta == sign * r)
        base += 24
        for k in range(4):
            _put(state, _stage(base, k), -2 * end, gas.U)

    # The final release, if active, reaches the first probe's stock at x=0.
    for k in range(4):
        x = _stage(base, k)
        newer = k < 2
        if policy == "invert":
            newer = not newer
        elif policy in ("older", "newer"):
            newer = policy == "newer"
        mask(offset + x, x, newer)


def _ballast(j: int, size: int, slot: int, offset: int) -> int:
    return max(100_000, 4 * offset) + (1_000 * (j + 1) + 50 * slot) * size


def _probe_stock(state: Field, probes: Sequence[Probe], offset: int) -> None:
    def put(layer: int, x: int, track: str) -> None:
        # Translate the probe field by offset rising layers. Positive
        # disturbances approach the central U, negative ones move away.
        dx, dy, _ = gas.V[track]
        if dy > 0:
            _put(state, x - offset * dx, -2 * (layer + offset), track)
        else:
            _put(state, x - offset * abs(dx), -2 * layer, track)

    for j, (older, newer, challenge, disturbance, fresh) in enumerate(probes):
        u, v = 20 + 14 * j, 6 * j
        put(v, 0, gas.U)
        put(v + 1, 0, gas.U)
        for x in _COLUMNS:
            put(v, x, gas.A[challenge])
            put(-u, x, gas.D[fresh])
            put(-u, x, gas.N)

        # Two admissions launch vertical W records nine and six layers
        # before the probe. The first W to find U on layer v recruits B.
        for supply, launch, form, sign in (
            (v - 2, u - 9, u - 16, older),
            (v - 1, u - 6, u - 15, newer),
        ):
            put(supply, 0, gas.U)
            put(-form, -(supply + form), gas.F[1, 1])
            put(supply, -(supply + launch), gas.B[1])
            put(-launch, 0, gas.D[sign])
            put(-launch, 0, gas.N)
        put(v - 1, v + u - 9, gas.B[-1])
        put(-(u - 8), 0, gas.L[1, 1])
        put(-(u - 7), 0, gas.L[-1, 1])
        put(-(u - 10), -(u - 10 + v), gas.F[1, disturbance])

        # Opposite signs keep the inventory fixed across preparations.
        spares = [gas.F[1, -disturbance], gas.D[-older], gas.D[-newer]]
        spares += [gas.A[-challenge], gas.D[-fresh]] * len(_COLUMNS)
        for k, track in enumerate(spares):
            y = -2 * offset if gas.V[track][1] > 0 else 0
            _put(state, _ballast(j, len(probes), k, offset), y, track)


def prepare_field(
    index: int, pairs: Sequence[Pair], probes: Sequence[Probe], *,
    policy: Policy = "retain", mirror: bool = True,
) -> Field:
    """Prepare a C56 joint field with 14 + 72 T + 39 m occupied tracks.

    index is an integer from 0 to 3. Each exposure is (q, r). Each probe is
    (older, newer, challenge, disturbance, fresh). Signs are -1 or +1 and
    the first disturbance points away (-1). The policy changes only the
    prepared exposure and first outlet. Later choices always use the gas.
    """
    if type(index) is not int or not 0 <= index < 4:
        raise ValueError("index must be an integer in 0..3")
    if policy not in ("retain", "reflex", "invert", "older", "newer"):
        raise ValueError(f"unknown preparation policy {policy!r}")
    if type(mirror) is not bool:
        raise TypeError("mirror must be a boolean")
    for rows, width in ((pairs, 2), (probes, 5)):
        for row in rows:
            if len(row) != width or any(type(s) is not int or s not in gas.S for s in row):
                raise ValueError(f"expected {width} signs in each row, each -1 or +1")
    if not pairs:
        raise ValueError("at least one exposure pair is required")
    if not probes or probes[0][3] != -1:
        raise ValueError("a first probe with disturbance -1 is required")

    offset = _handoff(len(pairs)) + 100
    # Preserve the original spacing for the 32/8 experiment. Move remote
    # compensators farther away for longer fields so free fronts miss them.
    padding = max(10_000, 4 * (offset + 20 * len(probes)))
    state: Field = {}
    _exposures(state, index, pairs, policy, mirror, offset, padding)
    _probe_stock(state, probes, offset)
    return state


def _marker(state: Field, tick: int, mirror: bool) -> gas.Slot:
    track = gas.L[-1 if mirror else 1, 1]
    markers = [slot for slot in state if slot[1:] == (-tick, track)]
    if len(markers) != 1:
        raise RuntimeError("expected one acquired marker on the evidence layer")
    return markers[0]


def _reverse_probe(
    state: Field, tick: int, j: int, size: int, sign: int,
) -> Field:
    """Exchange all four copies of one offered sign with remote compensators."""
    other = state.copy()
    row = 2 * (20 + 14 * j) - tick
    for k, x in enumerate(_COLUMNS):
        far = _ballast(j, size, 4 + 2 * k, tick - 20 * (j + 1))
        left = other.pop((x, row, gas.D[sign]))
        right = other.pop((far, -tick, gas.D[-sign]))
        other[x, row, gas.D[-sign]] = right
        other[far, -tick, gas.D[sign]] = left
    return other


def run_field(
    index: int, pairs: Sequence[Pair], probes: Sequence[Probe], *,
    policy: Policy = "retain", mirror: bool = True, donor: Sequence[Pair] | None = None,
) -> tuple[ProbeReading, ...]:
    """Measure ages from recruitment events and reception from spatial counts.

    With donor, reposition only the acquired marker to its measured address
    in a second run under that exposure sequence. This intervention changes
    its location in the recipient. It preserves its track and label.

    At each probe evolve a second copy for one step with the offered sign
    reversed. Only the unedited probe trajectory continues to the next epoch.
    """
    state = prepare_field(index, pairs, probes, policy=policy, mirror=mirror)
    handoff = _handoff(len(pairs))
    offset = handoff + 100
    if donor is not None:
        if len(donor) != len(pairs):
            raise ValueError("donor and recipient must have equal exposure counts")
        source = prepare_field(index, donor, probes, policy=policy, mirror=mirror)
        for _ in range(handoff):
            source = gas.step(source)
        target = _marker(gas.collide(source), handoff, mirror)

    for _ in range(handoff):
        state = gas.step(state)
    post = gas.collide(state)
    if donor is not None:
        post[target] = post.pop(_marker(post, handoff, mirror))
    state = gas.stream(post)

    readings = []
    tick = handoff + 1
    for j, probe in enumerate(probes):
        deadline = offset + 20 * (j + 1)
        layer = offset + 6 * j
        recruits = []
        while tick < deadline:
            events: list[gas.Event[gas.Slot]] = []
            post = gas.collide(state, events)
            for x, y, kind, _ in events:
                if kind == "back" and x == 0 and tick - y == 2 * layer:
                    recruits.append(deadline - tick)
            state = gas.stream(post)
            tick += 1
        if recruits not in ([6], [9]):
            raise RuntimeError(f"unexpected central recruitment offsets {recruits!r}")
        alternate = _reverse_probe(state, tick, j, len(probes), probe[-1])
        state = gas.step(state)
        responds = gas.counts(state) != gas.counts(gas.step(alternate))
        readings.append(ProbeReading(recruits == [6], responds))
        tick += 1
    return tuple(readings)

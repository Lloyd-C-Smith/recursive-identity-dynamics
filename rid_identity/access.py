"""Physical replays and decision bounds for C57 through C84."""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from importlib.resources import files

from . import countercurrent as gas

ADMIT = ("two", "three")


def _data(name: str) -> str:
    return gzip.decompress(files(__package__).joinpath(name).read_bytes()).decode()


def _launch(row):
    """Decode a C73–C84 launch. Addresses are x * height + y."""
    width, height = row["shape"]
    if "tracks" in row:
        slots = (divmod(i, height) + (track,)
                 for track, sites in row["tracks"].items() for i in sites)
        return {s: s for s in slots}
    positives = set(row["positive"])
    signs = {divmod(i, height): 1 if i in positives else -1 for i in range(width * height)}
    inert = [divmod(i, height) for i in row["inert"]]
    a, b = row["pair"]
    return gas.stock(range(width), range(height), signs, inert, seed=((0, 0, a), (0, 0, b)))


def _digest(value):
    return hashlib.sha256(repr(value).encode("ascii")).hexdigest()


def _recipe(checkpoint):
    path = files(__package__).joinpath("checkpoints_73_84.json")
    return json.loads(path.read_text(encoding="utf-8"))[str(checkpoint)]


def replay(checkpoint: int) -> tuple[tuple[int, int, int, str], ...]:
    """Check 96 ordinary steps from one archived cut. Events include rereads."""
    if type(checkpoint) is not int or not 57 <= checkpoint <= 84:
        raise ValueError("choose a checkpoint from 57 to 84")
    if checkpoint <= 72:
        row = json.loads(_data("checkpoints.json.gz"))[str(checkpoint)]
        state = {tuple(slot): i for i, slot in enumerate(row["seed"])}
    else:
        row = _recipe(checkpoint)
        state = _launch(row)
    shape = tuple(row["shape"]) if row["shape"] else None
    for _ in range(row.get("start", 0)):
        state = gas.step(state, shape)
    log = []
    for tick in range(96):
        events = []
        post = gas.collide(state, events)
        nxt = gas.stream(post, torus=shape)
        if gas.inverse(nxt, shape) != state:
            raise ArithmeticError(f"C{checkpoint} inverse error at {tick}")
        log.extend(sorted((tick, x, y, k) for x, y, k, _ in events))
        state = nxt
    matched = ([list(event) for event in log] == row["events"] if "events" in row
               else _digest(log) == row["events_sha256"])
    if not matched or _digest(sorted(state)) != row["final"]:
        raise ArithmeticError(f"C{checkpoint} differs from reference")
    return tuple(log)


def recovery(omit: str | None = None, delays: int = 0) -> dict[int, int]:
    """C71. Return first read ticks by address after a two-site challenge.

    Suppress one specified recruitment or the first N attempts at the
    reconstructed contact. Detect recurrence after the final intervention.
    """
    if omit not in (None, "front", "back") or type(delays) is not int or delays < 0:
        raise ValueError("expected an optional role and a nonnegative delay count")
    shape = (3, 3)
    state = gas.stock(range(3), range(3), {divmod(i, 3): -1 for i in range(8)},
                      [(0, 1)], seed=None)
    for i in (0, 2, 4):
        x, y = divmod(i, 3)
        state[x, y, gas.A[-1]] = state.pop((x, y, gas.U))
    state[0, 0, gas.B[1]] = (0, 0, gas.B[1])
    state = gas.step(gas.step(state, shape), shape)
    a, b = (2, 0, gas.A[1]), (1, 1, gas.U)
    state[2, 0, gas.U], state[1, 1, gas.A[1]] = state.pop(a), state.pop(b)
    seen, reads = set(), {}
    tick = 2
    while True:
        # The unread addresses also depend on the phase of the D current.
        key = (tick % 3, frozenset(state))
        if tick > 5 and key in seen:
            return reads
        if tick > 5:
            seen.add(key)
        events = []
        post = gas.collide(state, events)
        for x, y, kind, _ in events:
            address = 3*x + (y+tick) % 3
            block = tick == 5 and kind == omit
            if delays and kind == "two" and address == 8 and (x, y) == (2, 1):
                delays -= 1
                block = True
            if block:
                post = {s: v for s, v in post.items() if s[:2] != (x, y)}
                post.update((s, v) for s, v in state.items() if s[:2] == (x, y))
                seen.clear()
            elif kind in ADMIT and address:
                reads.setdefault(address, tick)
        state = gas.stream(post, torus=shape)
        tick += 1


@dataclass(frozen=True)
class Turn:
    local: tuple
    native: int
    reads: tuple[int, ...]


def turn(history: str, heading: int | None = None) -> Turn:
    """C72. Hold the probe fixed and optionally redirect F after collision."""
    words = {"A": 45321869833799680, "B": 9293072814835713}
    if history not in words or heading not in (-1, 1, None):
        raise ValueError("use history A or B and heading -1, 1 or None")
    shape = (7, 9)
    signs = {divmod(i, 9): 1 if words[history] >> i & 1 else -1 for i in range(63)}
    state = gas.stock(range(7), range(9), signs)
    reads, seen = [], set()
    for tick in range(252):
        events = []
        post = gas.collide(state, events)
        if any(k.startswith("reverse") for _, _, k, _ in events):
            break
        if tick == 20:
            local = tuple(sorted((s, v) for s, v in state.items() if s[:2] == (3, 0)))
            native = next(c for c in gas.S if (3, 0, gas.F[-1, c]) in post)
            if heading is not None and heading != native:
                post[3, 0, gas.F[-1, heading]] = post.pop((3, 0, gas.F[-1, native]))
        for x, y, k, _ in events:
            if k in ADMIT:
                address = 9*x + (y+tick) % 9
                if address in seen:
                    raise ArithmeticError("reread before endpoint")
                seen.add(address)
                if tick > 20:
                    reads.append(tick)
        if len(reads) == 3:
            break
        state = gas.stream(post, torus=shape)
    return Turn(local, native, tuple(reads))


def _turn_rows():
    """One eligible launch prefix per row, including repeated observations."""
    rows = csv.reader(_data("interventions.csv.gz").splitlines())
    next(rows)
    for row in rows:
        site, history, trace, *bins = map(int, row)
        left, right = tuple(bins[:4]), tuple(bins[4:])
        if len(bins) != 8 or min(bins) < 0 or sum(left) != 8 or sum(right) != 8:
            raise ArithmeticError("incomplete continuation weights")
        yield site, history, trace, left, right


def access_bounds(metric: str = "mean") -> dict[str, Fraction]:
    """Best action per information cell on 3,744 eligible C72 prefixes."""
    weights = {"mean": (0, 1, 2, 3), "any": (0, 1, 1, 1), "three": (0, 0, 0, 1)}
    if metric not in weights:
        raise ValueError("choose mean, any or three")
    groups = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    count = native = 0
    for site, history, trace, left, right in _turn_rows():
        cue = history & 1
        scores = [sum(a*b for a, b in zip(weights[metric], side, strict=True))
                  for side in (left, right)]
        native += scores[cue]
        count += 8
        keys = dict(fixed=0, local=(site, cue), bit=(site, cue, (trace >> 11) & 1),
                    pattern=(site, cue, trace), history=history)
        for name, key in keys.items():
            for j in (0, 1):
                groups[name][key][j] += scores[j]
    return {"native": Fraction(native, count),
            **{name: Fraction(sum(max(v) for v in cells.values()), count)
               for name, cells in groups.items()}}


@dataclass(frozen=True)
class AccessCycle:
    period: int
    first_reads: tuple[tuple[int, int], ...]


def spares(checkpoint: int = 78, *, alternate: bool = False, omit: bool = False) -> AccessCycle:
    """C78 P/Q or C79 S1/S0. Optional veto of the sole reaction at tick 2.

    Track labelled recurrence after the intervention. Keep every carrier
    and apply ordinary streaming on the veto tick.
    """
    if type(checkpoint) is not int or checkpoint not in (78, 79):
        raise ValueError("choose 78 or 79")
    row = _recipe(checkpoint)
    shape = tuple(row["shape"])
    height = shape[1]
    if alternate:
        row["tracks"][gas.U] = [3, 4, 6, 8] if checkpoint == 78 else [5, 6, 9, 10, 12, 20]
    state = _launch(row)
    first = {}
    start = None
    cut = 3 if omit else 0
    for t in range(10000):
        if t == cut:
            start = state.copy()
        elif state == start:
            return AccessCycle(t - cut, tuple(first.items()))
        events = []
        post = gas.collide(state, events)
        if omit and t == 2:
            if len(events) != 1 or events[0][:3] != (1, 0, "two"):
                raise ArithmeticError("expected a single admission at the intervention")
            post = state
        else:
            for x, y, kind, labels in events:
                if kind in ADMIT:
                    addr = height * x + (y + t) % height
                    if addr not in first:
                        if not any(a * height + b == addr and k in gas.D.values()
                                   for a, b, k in labels):
                            raise ArithmeticError("input address and tracer differ")
                        first[addr] = t
        state = gas.stream(post, torus=shape)
    raise ArithmeticError("labelled recurrence not established")

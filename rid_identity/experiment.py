"""Compare histories under a common set of interventions.

Each cell is a separate trial. Histories and probes are labels chosen by
the caller. Their order affects display and which tied witness is shown.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass
from fractions import Fraction
from itertools import islice, product
from math import factorial, prod
from typing import Any

from .abstraction import canonical
from .inheritance import preserves_profile


def _check_number(n, name, minimum=0):
    if type(n) is not int or n < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _check_label(value):
    try:
        hash(value)
    except TypeError as exc:
        raise ValueError("use hashable labels and readings") from exc
    if value != value:
        raise ValueError("values must compare equal to themselves")


def _labels(values, name, limit=None):
    if isinstance(values, (str, bytes)):
        raise ValueError(f"supply a collection of {name}")
    items = tuple(values if limit is None else islice(values, limit + 1))
    if limit is not None and len(items) > limit:
        raise ValueError("experiment exceeds max_cells")
    for item in items:
        _check_label(item)
    if not items or len(set(items)) != len(items):
        raise ValueError(f"{name} must be nonempty and distinct")
    return items


@dataclass(frozen=True)
class Witness:
    """Earliest distinguishing test and the two measured outcomes."""

    probe: Hashable
    depth: int
    left: Hashable
    right: Hashable


@dataclass(frozen=True)
class Effects:
    """Paired outcomes, scored from the first experiment to the second."""

    retained: int
    lost: int
    gained: int
    failed_both: int


@dataclass(frozen=True)
class Continuity:
    """All matching successors per history and number of complete pairings."""

    candidates: dict
    bijections: int


@dataclass(frozen=True)
class Decision:
    """Best mean score at each information level and score of a supplied policy."""

    fixed: Fraction
    with_view: Fraction
    full: Fraction
    actual: Fraction | None
    best_actions: dict


@dataclass(frozen=True)
class Experiment:
    """A complete, immutable table of histories by probes.

    Build from measurements with measure(), or from a deterministic process
    with replay(). Each depth adds probes to all the preceding depths.
    """

    histories: tuple
    probes: tuple
    rows: tuple[tuple, ...]
    depths: tuple[int, ...]

    def __post_init__(self):
        histories = _labels(self.histories, "histories")
        probes = _labels(self.probes, "probes")
        rows = tuple(tuple(row) for row in self.rows)
        depths = tuple(self.depths)
        if len(rows) != len(histories) or any(len(row) != len(probes) for row in rows):
            raise ValueError("one outcome per history and probe required")
        if len(depths) != len(probes):
            raise ValueError("one depth per probe required")
        for d in depths:
            _check_number(d, "depth")
        for row in rows:
            for value in row:
                _check_label(value)
        object.__setattr__(self, "histories", histories)
        object.__setattr__(self, "probes", probes)
        object.__setattr__(self, "rows", rows)
        object.__setattr__(self, "depths", depths)

    @classmethod
    def measure(cls, histories: Iterable, probes: Iterable, response: Callable, *,
                depth: Callable | None = None, check: bool = False,
                max_cells: int = 100_000) -> Experiment:
        """Call response(history, probe) on independent trials.

        With check=True, repeat the entire panel in reverse order and reject
        any inconsistent reading. An experiment with a fixed seed may use
        the seed as part of the history or probe.
        """
        _check_number(max_cells, "max_cells", 1)
        hs = _labels(histories, "histories", max_cells)
        ps = _labels(probes, "probes", max_cells // len(hs))
        depths = tuple(0 if depth is None else depth(p) for p in ps)
        for d in depths:
            _check_number(d, "depth")
        rows = tuple(tuple(response(h, p) for p in ps) for h in hs)
        result = cls(hs, ps, rows, depths)
        if check:
            for i in reversed(range(len(hs))):
                for j in reversed(range(len(ps))):
                    if response(hs[i], ps[j]) != rows[i][j]:
                        raise ValueError(f"inconsistent replay for {hs[i]!r}, {ps[j]!r}")
        return result

    @classmethod
    def replay(cls, histories: Iterable, inputs: Iterable, *, start: Callable,
               step: Callable, observe: Callable, horizon: int,
               intervene: Callable | None = None, check: bool = False,
               max_cells: int = 100_000, max_steps: int = 2_000_000) -> Experiment:
        """Try every input word through horizon, including the empty word.

        Histories are strings or tuples of events. Each trial starts fresh,
        plays the history, applies the optional edit once, plays the probe,
        then takes one reading. Both step and intervene return the next state.
        """
        _check_number(horizon, "horizon")
        _check_number(max_cells, "max_cells", 1)
        hs = _labels(histories, "histories", max_cells)
        if any(not isinstance(h, (str, tuple)) for h in hs):
            raise ValueError("use a tuple or string for each history")
        _check_number(max_steps, "max_steps", 1)
        alphabet = _labels(inputs, "inputs", max_cells)
        cells = width = len(hs)
        transitions = 0
        for length in range(1, horizon + 1):
            width *= len(alphabet)
            cells += width
            transitions += width * length
            if cells > max_cells:
                raise ValueError("experiment exceeds max_cells")
        transitions += sum(map(len, hs)) * (cells // len(hs))
        if transitions * (2 if check else 1) > max_steps:
            raise ValueError("experiment exceeds max_steps")
        words = (w for n in range(horizon + 1) for w in product(alphabet, repeat=n))

        def trial(history, future):
            state = start()
            for event in history:
                state = step(state, event)
            if intervene is not None:
                state = intervene(state)
            for event in future:
                state = step(state, event)
            return observe(state)

        return cls.measure(hs, words, trial, depth=len, check=check, max_cells=max_cells)

    def _indices(self, depth):
        if depth is not None:
            _check_number(depth, "depth")
        return tuple(i for i, d in enumerate(self.depths) if depth is None or d <= depth)

    def _signatures(self, indices):
        return tuple(tuple(row[j] for j in indices) for row in self.rows)

    def groups(self, depth: int | None = None) -> tuple[tuple, ...]:
        """Group histories agreeing on every probe through depth, inclusive."""
        groups = defaultdict(list)
        for h, row in zip(self.histories, self._signatures(self._indices(depth))):
            groups[row].append(h)
        return tuple(tuple(block) for block in groups.values())

    @property
    def curve(self) -> tuple[tuple[int, int], ...]:
        """Return (depth, cumulative number of distinguishable groups)."""
        by_depth = defaultdict(list)
        for index, d in enumerate(self.depths):
            by_depth[d].append(index)
        labels = (0,) * len(self.histories)
        points = []
        for d in sorted(by_depth):
            labels = canonical(zip(labels, self._signatures(by_depth[d])))
            points.append((d, len(set(labels))))
        return tuple(points)

    def witness(self, left: Hashable, right: Hashable) -> Witness | None:
        """Find a separating probe of minimum depth, breaking ties by input order."""
        a, b = (self.rows[self.histories.index(h)] for h in (left, right))
        first = min((j for j in range(len(a)) if a[j] != b[j]),
                    key=self.depths.__getitem__, default=None)
        if first is None:
            return None
        return Witness(self.probes[first], self.depths[first], a[first], b[first])

    def sufficient(self, view: Callable, depth: int | None = None) -> bool:
        """Can every measured outcome be recovered from view(history)?"""
        labels = tuple(view(h) for h in self.histories)
        for label in labels:
            _check_label(label)
        return preserves_profile(labels, self._signatures(self._indices(depth)))

    def _align(self, other, depth):
        columns = {p: j for j, p in enumerate(other.probes)}
        if (set(self.probes) != set(columns)
                or self.depths != tuple(other.depths[columns[p]] for p in self.probes)):
            raise ValueError("the probe labels and depths must agree")
        indices = self._indices(depth)
        return self._signatures(indices), other._signatures([columns[self.probes[j]] for j in indices])

    def continuity(self, other: Experiment, depth: int | None = None) -> Continuity:
        """Match response profiles across time, allowing missing and shared successors."""
        before, after = self._align(other, depth)
        targets = defaultdict(list)
        for h, profile in zip(other.histories, after):
            targets[profile].append(h)
        matches = {key: tuple(values) for key, values in targets.items()}
        candidates = {h: matches.get(row, ()) for h, row in zip(self.histories, before)}
        # Matching by equality produces independent complete bipartite blocks.
        sizes = Counter(before)
        count = prod(factorial(n) for n in sizes.values()) if sizes == Counter(after) else 0
        return Continuity(candidates, count)

    def effects(self, other: Experiment, *, success: Callable[[Any], bool]) -> Effects:
        """Pair trials by history and probe label, including all failures."""
        before, after = self._align(other, None)
        if set(self.histories) != set(other.histories):
            raise ValueError("the history labels must agree")
        edited = dict(zip(other.histories, after))
        counts = [0] * 4
        for h, row in zip(self.histories, before):
            for a, b in zip(row, edited[h]):
                x, y = success(a), success(b)
                if type(x) is not bool or type(y) is not bool:
                    raise ValueError("success must return a boolean")
                counts[2 * x + y] += 1
        return Effects(*reversed(counts))

    def decide(self, view: Callable, *, score: Callable, policy: Callable | None = None,
               weight: Callable | None = None) -> Decision:
        """Choose one probe as an action, given only view(history).

        Sum scores within each view before optimising. The policy receives
        only that view. Positive weights default to one per history.
        """
        totals = [Fraction(0)] * len(self.probes)
        cells = {}
        actual = full = mass = Fraction(0)
        for h, row in zip(self.histories, self.rows):
            key = view(h)
            _check_label(key)
            w = Fraction(1 if weight is None else weight(h))
            if w <= 0:
                raise ValueError("history weights must be positive")
            mass += w
            rewards = [w * Fraction(score(x)) for x in row]
            full += max(rewards)
            if key not in cells:
                cells[key] = [Fraction(0)] * len(row)
            for j, reward in enumerate(rewards):
                totals[j] += reward
                cells[key][j] += reward
        optima = {}
        value = Fraction(0)
        for key, sums in cells.items():
            best = max(sums)
            value += best
            optima[key] = tuple(p for p, s in zip(self.probes, sums) if s == best)
            if policy is not None:
                choice = policy(key)
                if choice not in self.probes:
                    raise ValueError("policy returned an unknown action")
                actual += sums[self.probes.index(choice)]
        return Decision(max(totals) / mass, value / mass, full / mass,
                        None if policy is None else actual / mass, optima)

    def value_of_information(self, view: Callable, record: Callable, *, score: Callable,
                             weight: Callable | None = None) -> InformationValue:
        """Value of adding a record to the available view.

        A view gains exactly when its record groups share no optimal action.
        Keep all maximisers, including ties. Callbacks must be deterministic.
        """
        base = {h: view(h) for h in self.histories}
        coarse = self.decide(base.__getitem__, score=score, weight=weight)
        fine = self.decide(lambda h: (base[h], record(h)), score=score, weight=weight)
        common = {}
        for (context, _), choices in fine.best_actions.items():
            if context in common:
                common[context].intersection_update(choices)
            else:
                common[context] = set(choices)
        conflicts = tuple(key for key, actions in common.items() if not actions)
        return InformationValue(coarse.with_view, fine.with_view, conflicts)


@dataclass(frozen=True)
class InformationValue:
    """Two policy bounds and the original contexts requiring different actions."""

    before: Fraction
    after: Fraction
    conflicts: tuple

    @property
    def gain(self) -> Fraction:
        return self.after - self.before

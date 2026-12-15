"""Exact finite reductions of C82–C84. No particle simulation in this module."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import product

SIGNS = (-1, 1)


def _sign(x):
    return (x > 0) - (x < 0)


def revision_scores(rule: str = "update", *, contrast: int = 2) -> tuple[Fraction, ...]:
    """C82. Expected fresh admissions in each of three successive periods.

    j is the preference, b the estimate of which opening is informative,
    s the hidden sign. Average over both initial orientations and all 27
    equally likely schedules without ever resetting the reader.
    """
    if rule not in ("update", "freeze_middle", "ordinary") or contrast not in (1, 2):
        raise ValueError("choose update, freeze_middle or ordinary and contrast 1 or 2")
    # Table rows 23, 27 and 52 from the selected C82 family. Index by
    # sign(opening * b), then by agreement * j with an offset of two.
    rows = {-1: (-1, -1, 2, 2, 2), 0: (-1, 0, 1, 2, 2), 1: (0, 1, 2, 1, 2)}
    lengths = (24, 32, 40)
    scores = [Fraction(0) for _ in range(3)]
    for initial in SIGNS:
        live = Counter({(0, 0, s): 1 for s in SIGNS})
        for phase, z in enumerate((initial, -initial, initial)):
            ends = Counter()
            for t in range(1, max(lengths) + 1):
                after = Counter()
                hits = 0
                for (j, b, s), count in live.items():
                    for r, g in product(SIGNS, repeat=2):
                        h = r * g
                        # Joint mass of return r and opening g, in sixteenths.
                        mass = count * (4 + h * s * (2 + contrast * z * g))
                        if not mass:
                            continue
                        if (_sign(j) * r if j else 1) == g:
                            hits += mass
                        j2 = h * rows[_sign(g * b)][2 + h * j]
                        b2 = max(-2, min(2, b + _sign(j) * r))
                        if rule == "freeze_middle" and phase == 1:
                            b2 = b
                        elif rule == "ordinary":
                            b2 = 0
                        after[j2, b2, s] += 15 * mass
                        after[j2, b2, -s] += mass
                active = sum(t <= n for n in lengths)
                scores[phase] += Fraction(active * hits, 2 * len(lengths) * 16 * live.total())
                live = after
                if t in lengths:
                    # Move all three potential endpoints to a common denominator.
                    for state, count in live.items():
                        ends[state] += count * 256 ** (max(lengths) - t)
            live = ends
    return tuple(scores)


# C83–C84. The hidden sign starts fair and flips with probability 1/16.
# The observer of the experiment can compute its conditional mean m.
# The installed reader only uses its position j, return r and exposure.
_FIVE = ((1, -1, 2), (1, 1, 2))
_NINE = ((1, -1, 3), (1, 0, 4), (2, 0, 4), (2, 1, 4))


def _chance(m, r, action, right):
    return (4 + 3 * r * m) / 8 if action == "L" else right


def _update(m, r, action, hit):
    k = 3 * r * (2 * hit - 1) if action == "L" else 0
    return Fraction(7, 8) * (4 * m + k) / (4 + k * m)


def _move(j, r, exposed):
    if exposed and j == 0:
        return "R"
    return "L" if j * r >= 0 else "R"


def _write(j, r, action, hit, table):
    evidence = r * (2 * hit - 1)
    if j == 0:
        return evidence if action == "L" else 0
    column = 0 if action == "R" else (1 if j * evidence < 0 else 2)
    return _sign(j) * table[abs(j) - 1][column]


def _prefix(returns, outcomes, right, table):
    m, probability = Fraction(0), Fraction(1)
    j, exposed, actions = 0, False, ""
    for r, hit in zip(returns, map(int, outcomes), strict=True):
        if exposed and not hit:
            raise ArithmeticError("prefix closed before the test")
        action = _move(j, r, exposed)
        actions += action
        p = _chance(m, r, action, right)
        probability *= (p if hit else 1 - p) / 2
        m = _update(m, r, action, hit)
        j = _write(j, r, action, hit, table)
        exposed = table == _NINE and not hit
    return m, probability, j, actions


def _values(right, *, survival=False):
    """Return a short-horizon evaluator with a local cache.

    A missing position means optimise over both actions. Exposure None
    supplies a new opportunity even after a miss (C83). False/True is the
    C84 flag, where a second consecutive miss closes access.
    """
    @lru_cache(None)
    def future(m, j, exposed, n):
        if not n:
            return Fraction(int(survival))
        value = Fraction(0)
        for r in SIGNS:
            choices = ("L", "R") if j is None else (_move(j, r, exposed),)
            value += max(branch(m, j, exposed, n, r, a) for a in choices) / 2
        return value

    def branch(m, j, exposed, n, r, action, *, suppress=False):
        p = _chance(m, r, action, right)
        total = Fraction(0)
        for hit, weight in ((1, p), (0, 1 - p)):
            if not hit and exposed:
                continue
            flag = None if exposed is None else not hit
            j2 = j
            if j is not None and not suppress:
                j2 = _write(j, r, action, hit, _FIVE if exposed is None else _NINE)
            later = future(_update(m, r, action, hit), j2, flag, n - 1)
            total += weight * (later + (0 if survival else hit))
        return total

    return future, branch


def exploration() -> dict[str, tuple[Fraction, ...]]:
    """C83. Expected cumulative admissions after two left misses and a late cue."""
    right = Fraction(5, 8)
    m, _, j, _ = _prefix((-1, 1), "00", right, _FIVE)
    future, branch = _values(right)
    r = -1
    horizons = (1, 2, 3)

    def take(position, action, **kwargs):
        return tuple(branch(m, position, None, n, r, action, **kwargs) for n in horizons)

    # Withhold the first result from the optimiser. It receives the
    # immediate intake, but begins the continuation with the unconditioned prior.
    blind = tuple(_chance(m, r, "L", right) + future(Fraction(7, 8) * m, None, None, n - 1)
                  for n in horizons)
    return {"ordinary left": take(j, "L"), "force right": take(j, "R"),
            "suppress first write": take(j, "L", suppress=True),
            "best after right": take(None, "R"), "best after left": take(None, "L"),
            "hide first result": blind}


@dataclass(frozen=True)
class Rescue:
    outcomes: str
    actions: str
    mass: Fraction
    response: str
    best_responses: tuple[str, ...]
    intake: tuple[Fraction, ...]
    survival: tuple[Fraction, ...]


def rescue() -> tuple[Rescue, ...]:
    """C84. Swap acquired positions across three histories at equal exposure.

    Two-letter responses give actions for a late then an early cue. The
    three best responses optimise immediate intake, four-date intake and
    four-date survival, respectively. '=' records a tie for that cue.
    """
    right = Fraction(9, 16)
    returns = (-1, 1, -1, 1, 1, 1, 1, -1, 1, 1)
    words = ("0111010110", "0101111010", "0101110110")
    prefixes = [_prefix(returns, w, right, _NINE) for w in words]
    intake, reads = _values(right)
    survival, live = _values(right, survival=True)
    result = []
    for w, (m, mass, j, actions) in zip(words, prefixes, strict=True):
        def best(branch, n):
            answer = ""
            for r in SIGNS:
                l, k = (branch(m, None, True, n, r, a) for a in ("L", "R"))
                answer += "L" if l > k else "R" if l < k else "="
            return answer

        def transfers(evaluate):
            return tuple(evaluate(m, other, True, 4) for _, _, other, _ in prefixes)

        result.append(Rescue(w, actions, mass, "".join(_move(j, r, True) for r in SIGNS),
                             (best(reads, 1), best(reads, 4), best(live, 4)),
                             transfers(intake), transfers(survival)))
    return tuple(result)

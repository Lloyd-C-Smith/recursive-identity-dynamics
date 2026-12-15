"""C49D/C50. Exact five-site rotor reduction, separate from the C48 gas."""

from collections import Counter
from fractions import Fraction
from functools import cache
from itertools import product
from math import factorial

SIGNS = (-1, 1)
STATES = tuple((0,) + tail for tail in product(range(3), repeat=4))
EXPOSURE = tuple((i, (i + 1) % 5) for i in range(5))
HELD_OUT = tuple((i, (i + 2) % 5) for i in range(5))


def contact(x, i, j, payload, kick):
    """Update the destination mod 3 and remove the common rotation."""
    y = list(x)
    y[j] += kick + payload * (x[i] == x[j])
    return tuple((v - y[0]) % 3 for v in y)


def bridge():
    """Exhaust all inputs to 0→1 and 0→3, then measure readiness of 3→1."""
    results = Counter()
    for x, a, b, c, d in product(STATES, SIGNS, SIGNS, SIGNS, SIGNS):
        y = contact(x, 0, 1, a, b)
        ready = tuple(y[i] == y[j] for i, j in HELD_OUT)
        for edge, hit in zip(HELD_OUT, ready):
            results[edge] += hit
        results["joint"] += all(ready)
        last = contact(y, 0, 3, c, d)[3] == y[1]
        results["both updates"] += last
        results["omit first"] += contact(x, 0, 3, c, d)[3] == x[1]
        results["omit middle"] += y[3] == y[1]
        results["blind middle"] += contact(y, 0, 3, 0, d)[3] == y[1]
        results["changed by flip"] += last != (contact(y, 0, 3, -c, d)[3] == y[1])
    return {key: Fraction(n, len(STATES) * 16) for key, n in results.items()}


@cache
def outcomes(x, edge):
    """All eight equiprobable orientations and sign pairs, with multiplicity."""
    return tuple(contact(x, i, j, b, c)
                 for (i, j), b, c in product((edge, edge[::-1]), SIGNS, SIGNS))


def train(n):
    if type(n) is not int or n < 0:
        raise ValueError("exposure count must be a nonnegative integer")
    mass = Counter(STATES)
    for _ in range(n):
        updated = Counter()
        for x, weight in mass.items():
            for edge in EXPOSURE:
                for y in outcomes(x, edge):
                    updated[y] += weight
        mass = updated
    return mass


@cache
def paths(x, remaining):
    """Count future words by the number of admissions, including zero."""
    if not remaining:
        return (1,)
    counts = [0] * (len(remaining) + 1)
    for pos, (i, j) in enumerate(remaining):
        rest = remaining[:pos] + remaining[pos + 1:]
        hit = int(x[i] == x[j])
        for y in outcomes(x, (i, j)):
            for k, number in enumerate(paths(y, rest)):
                counts[k + hit] += number
    return tuple(counts)


def scores(mass):
    total = sum(mass.values())
    words = factorial(5) * 8**5
    ready = sum(w * (x[i] == x[j]) for x, w in mass.items() for i, j in HELD_OUT)
    counts = [0] * 6
    for x, weight in mass.items():
        for k, n in enumerate(paths(x, HELD_OUT)):
            counts[k] += weight * n
    if sum(counts) != total * words:
        raise AssertionError("incomplete test population")
    return Fraction(ready, total * 5), tuple(Fraction(c, total * words) for c in counts)


if __name__ == "__main__":
    print("Five-site rotor | 0→1, 0→3, 3→1")
    for key, value in bridge().items():
        print(key, value)
    print("Exposures | first | all five | none")
    for length in (0, 20):
        first, hist = scores(train(length))
        print(f"{length:9} | {float(first):.3%} | {float(hist[5]):.3%} | {float(hist[0]):.3%}")

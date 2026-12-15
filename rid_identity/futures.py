"""Exact finite forecasts for C56's prepared two-age reconstruction field.

The field mechanics live in reconstruction.py. This reduction propagates
probability over environments, choices and actual receipts, including misses.
A positive sign favours the older age. There is no action optimiser in the gas.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import combinations
from math import comb


@dataclass(frozen=True)
class ReceptionProfile:
    """Unconditional per-offer probabilities and the law of total receipts."""

    by_probe: tuple[Q, ...]
    by_count: tuple[Q, ...]

    @property
    def mean(self) -> Q:
        return sum(self.by_probe, Q()) / len(self.by_probe)

    @property
    def complete(self) -> Q:
        return self.by_count[-1]


def _positive(n: int, name: str) -> None:
    if type(n) is not int or n < 1:
        raise ValueError(f"{name} must be a positive integer")


def _signs(word: Sequence[int], length: int) -> None:
    if len(word) != length or any(type(v) is not int or v not in (-1, 1) for v in word):
        raise ValueError(f"expected {length} signs from -1 and +1")


def forecast(index: int, pairs: Sequence[Sequence[int]],
             probes: Sequence[Sequence[int]]) -> tuple[tuple[bool, bool], ...]:
    """Predict the intact field's (uses newer, responds) pairs from its inputs.

    Each later packet is (older, newer, challenge, disturbance, fresh sign).
    This is an analytic prediction to compare against independent gas events.
    """
    if type(index) is not int or index not in range(4):
        raise ValueError("the initial position must be 0, 1, 2 or 3")
    _positive(len(pairs), "exposures")
    _positive(len(probes), "probes")
    for pair in pairs:
        _signs(pair, 2)
        index = min(3, max(0, index + pair[0] * pair[1]))
    _signs(probes[0], 5)
    if probes[0][3] != -1:
        raise ValueError("the first disturbance must point outwards")
    inward = index < 2
    results = []
    for packet in probes:
        _signs(packet, 5)
        older, newer, challenge, disturbance, fresh = packet
        use_newer = inward or disturbance == 1
        response = (newer if use_newer else older) == challenge
        results.append((use_newer, response))
        inward = use_newer and response and fresh == -newer
    return tuple(results)


@dataclass(frozen=True)
class ReconstructionEnsemble:
    """Fair initial regime, uniform position, independent conditional noise.

    hazard is the chance of reversal after each exposure or probe. quality
    is the chance that the exposure product indicates the current regime.
    Supply exact fractions for reproducible comparisons.
    """

    exposures: int = 32
    hazard: Q = Q(1, 16)
    quality: Q = Q(3, 4)

    def __post_init__(self) -> None:
        _positive(self.exposures, "exposures")
        for q in (self.hazard, self.quality):
            if type(q) not in (int, Q) or not 0 <= q <= 1:
                raise ValueError("probabilities must be exact fractions in [0, 1]")

    def alignment(self, policy: str = "retain") -> Q:
        """Chance that the first choice agrees with the next regime.

        The first probe occurs *after* a possible final regime switch.
        'shuffle' breaks position/regime association within each last cue.
        """
        if policy == "reflex":
            return Q(self.quality * (1 - self.hazard) + (1 - self.quality) * self.hazard)
        if policy == "scramble":
            return Q(1, 2)
        if policy not in ("retain", "invert", "shuffle"):
            raise ValueError(f"unknown first-choice policy {policy!r}")
        states = {(h, i): Q(1, 8) for h in (-1, 1) for i in range(4)}
        for _ in range(self.exposures):
            updated = defaultdict(Q)
            joint = defaultdict(Q)
            for (h, i), mass in states.items():
                for cue, p in ((h, self.quality), (-h, 1 - self.quality)):
                    j = min(3, max(0, i + cue))
                    for regime, w in ((h, 1 - self.hazard), (-h, self.hazard)):
                        weight = mass * p * w
                        updated[regime, j] += weight
                        joint[cue, regime, 1 if j >= 2 else -1] += weight
            states = updated
        if policy == "shuffle":
            # Within each fair final cue, draw independent regime and age
            # from its conditional marginals. Each cue has mass one half.
            return sum((2 * sum(joint[cue, h, a] for a in (-1, 1))
                        * sum(joint[cue, k, h] for k in (-1, 1))
                        for cue in (-1, 1) for h in (-1, 1)), Q())
        correct = sum((p for (h, i), p in states.items() if (i >= 2) == (h == 1)), Q())
        return 1 - correct if policy == "invert" else correct

    def profile(self, policy: str = "retain", probes: int = 8) -> ReceptionProfile:
        """Score a first-choice control, remove feedback or hold the inference.

        'hold' grants persistent access to the acquired choice. 'no_feedback'
        blocks later inward fronts while leaving the random disturbances.
        """
        _positive(probes, "probes")
        initial = "retain" if policy in ("hold", "no_feedback") else policy
        alignment = self.alignment(initial)
        # Simultaneous sign reversal preserves the joint acquisition law.
        states = {(h, a, 0): (alignment if h == a else 1 - alignment) / 2
                  for h in (-1, 1) for a in (-1, 1)}
        return self._propagate(states, probes, policy, ())

    def precommitted(self, schedule: Iterable[int]) -> ReceptionProfile:
        """Fix every age in advance, +1 older, -1 newer. No access to cues."""
        plan = tuple(schedule)
        _positive(len(plan), "schedule length")
        _signs(plan, len(plan))
        return self._propagate({(h, plan[0], 0): Q(1, 2) for h in (-1, 1)},
                               len(plan), "fixed", plan)

    def _propagate(self, states: dict[tuple[int, int, int], Q], probes: int,
                   policy: str, plan: tuple[int, ...]) -> ReceptionProfile:
        rates = []
        counts = [Q()] * (probes + 1)
        for j in range(probes):
            rate = Q()
            updated = defaultdict(Q)
            for (h, age, received), mass in states.items():
                if not mass:
                    continue
                hit = Q(7, 8) if h == age else Q(1, 2)
                rate += mass * hit
                for y, prob in ((1, hit), (0, 1 - hit)):
                    if j + 1 == probes:
                        counts[received + y] += mass * prob
                        continue
                    # An independent disturbance spends U with probability
                    # 3/8. Otherwise only a successful newer route can send
                    # an inward front, with conditional probability one half.
                    if plan:
                        newer = int(plan[j + 1] == -1)
                    elif policy == "hold":
                        newer = int(age == -1)
                    elif policy == "no_feedback" or age == 1 or not y:
                        newer = Q(3, 8)
                    else:
                        newer = Q(11, 16)
                    for regime, p in ((h, 1 - self.hazard), (-h, self.hazard)):
                        weight = mass * prob * p
                        updated[regime, -1, received + y] += weight * newer
                        updated[regime, 1, received + y] += weight * (1 - newer)
            rates.append(rate)
            states = updated
        return ReceptionProfile(tuple(rates), tuple(counts))


@dataclass(frozen=True)
class ReversalCensus:
    timings: int
    above_blind: int
    above_reflex: int
    above_blind_every_visit: int
    missing_first_visit: int


def reversal_census(exposures: int = 32) -> ReversalCensus:
    """Exactly three switches, quality 3/4. Score separate copies after each cue.

    Each timing has the same weight. Starting with the other phase gives the
    reflected counter. These diagnostic probes do not update the accumulator.
    """
    _positive(exposures, "exposures")
    if exposures < 3:
        raise ValueError("three switches require at least three transitions")
    blind = reflex = every = missing = 0
    # Use a common denominator across cuts. Each cue quadruples the
    # denominator and the initial position has mass 1/4.
    denominator = 4 ** (exposures + 1)
    for switches in combinations(range(1, exposures + 1), 3):
        a = b = c = d = 1
        positive = True
        visit = 0
        totals, lengths = [0] * 4, [0] * 4
        for t in range(1, exposures + 1):
            up, down = (3, 1) if positive else (1, 3)
            a, b, c, d = (down*(a+b), up*a+down*c, up*b+down*d, up*(c+d))
            if t in switches:
                positive = not positive
                visit += 1
            aligned = (c+d) if positive else (a+b)
            totals[visit] += aligned * 4 ** (exposures - t)
            lengths[visit] += 1
        # Receipt is affine increasing in alignment. Copying the last cue
        # aligns with probability 1/4 at each of the three switches.
        blind += 2 * sum(totals) > exposures * denominator
        reflex += 4 * sum(totals) > (3 * exposures - 6) * denominator
        every += all(2 * n > duration * denominator for n, duration in zip(totals, lengths))
        missing += lengths[0] == 0
    return ReversalCensus(comb(exposures, 3), blind, reflex, every, missing)

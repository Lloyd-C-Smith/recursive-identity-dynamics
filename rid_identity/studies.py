"""Small reproducible experiments with the same comparison interface."""
from functools import lru_cache
from itertools import permutations, product

from .access import recovery, turn
from .dynamics import LocalLaw, World
from .experiment import Experiment


def cache(*, reset=False):
    """A five-key LRU cache with the same keys and last lookup in every trial."""
    histories = tuple("".join(order) + "E" for order in permutations("ABCD"))
    probes = product(range(4), "ABCDE")

    def read(history, probe):
        @lru_cache(maxsize=5)
        def lookup(key):
            return key

        for key in history:
            lookup(key)
        if reset:
            # Replace only recency order. All keys and values are identical.
            for key in "ABCDE":
                lookup(key)
        pressure, query = probe
        for key in range(pressure):
            lookup(key)
        hits = lookup.cache_info().hits
        lookup(query)
        return lookup.cache_info().hits > hits

    return Experiment.measure(histories, probes, read, depth=lambda p: p[0])


def network(*, erase=False):
    """Two pulses enter a three-node line. Only the last node is read."""
    law = LocalLaw.compile(
        states=2, messages=2, max_degree=2,
        emit=lambda x: x, offer=lambda x: 1, update=lambda x, inbox: inbox[1] % 2,
    )
    line = World(law, 3, ((0, 1), (1, 2)))

    def pulse(state, bit):
        return line.intervene(line.step(state), {0: int(bit)})

    return Experiment.replay(
        ("00", "01", "10", "11"), ("0",), start=lambda: (0, 0, 0),
        step=pulse, observe=lambda s: s[-1], horizon=2,
        intervene=(lambda s: line.intervene(s, {0: 0, 1: 0})) if erase else None,
    )


def controller(*, reversal=False):
    """A calibration lamp indicates whether a switch currently reverses a cue.

    A prior test sent 0 and recorded its output. Each history consists of
    that reading and a fresh cue. Test both possible actions on each history.
    """
    def received(history, action):
        calibration, cue = history
        target = cue ^ calibration ^ int(reversal)
        return action == target

    return Experiment.measure(product((0, 1), repeat=2), (0, 1), received)


def particles():
    """C72. Count further fresh contacts under the two possible turns."""
    return Experiment.measure(("A", "B"), ("left", "right"),
                              lambda h, p: len(turn(h, -1 if p == "left" else 1).reads))


def recovery_times():
    """C71. Test three addresses at successive deadlines after a missed contact."""
    readings = {
        "ordinary": recovery(),
        "delayed": recovery(delays=1),
        "front removed": recovery(omit="front"),
        "back removed": recovery(omit="back"),
    }
    probes = product((3, 7, 14, 19, 26), (4, 8, 3))

    def available(history, probe):
        deadline, address = probe
        tick = readings[history].get(address)
        return tick is not None and tick <= deadline

    return Experiment.measure(readings, probes, available, depth=lambda p: p[0])


def turn_sweep():
    """C72. All 3,744 eligible prefixes and the two eight-future histograms.

    The first field of a history is a row number. It keeps repeated cases
    separate. Exclude it from any view modelling information at the turn.
    """
    from .access import _turn_rows

    histories, scores = [], []
    for index, (site, signs, trace, left, right) in enumerate(_turn_rows()):
        histories.append((index, site, signs, trace))
        scores.append((left, right))
    return Experiment(tuple(histories), (-1, 1), tuple(scores), (0, 0))


def retry_times(*, redirect=None):
    """C84. Exchange D1 and D7 to keep the sign inventory matched."""
    from .retry import retry

    results = {name: dict(retry(word, redirect=redirect).first_reads)
               for name, word in (("D7 positive", 129), ("D7 negative", 3))}
    probes = ((2, 5), (7, 7), (9, 3), (23, 5), (23, 2), (23, None))

    def read(history, probe):
        tick, address = probe
        times = results[history]
        if address is None:
            return str(sum(t <= tick for t in times.values()))
        return "Received" if address in times and times[address] <= tick else "Unread"

    return Experiment.measure(results, probes, read, depth=lambda p: p[0])


def spare_positions(*, omit=False):
    """C78. Test D9 under two layouts with the same 14 particles."""
    from .access import spares

    results = {label: dict(spares(alternate=other, omit=omit).first_reads)
               for label, other in (("Layout P", False), ("Layout Q", True))}
    probes = ((2, 7), (30, 8), (53, 9), (125, 8), (173, 9), (187, 7))

    def read(history, probe):
        tick, address = probe
        times = results[history]
        return address in times and times[address] <= tick

    return Experiment.measure(results, probes, read, depth=lambda p: p[0])

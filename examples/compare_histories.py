"""Five experiments. Run with python -m examples.compare_histories."""
from fractions import Fraction

from rid_identity import studies
from rid_identity.access import access_bounds


def main():
    cache = studies.cache()
    reset = studies.cache(reset=True)
    print("LRU cache", cache.curve)
    print("After normalising lookup order", reset.curve)
    print("Matched changes", cache.effects(reset, success=bool))
    print("First difference", cache.witness("ABCDE", "BACDE"))

    line = studies.network()
    print("Signal propagation", line.curve)
    print("After clearing both upstream nodes", studies.network(erase=True).curve)
    print("Compatible pairings with a fresh copy",
          [line.continuity(studies.network(), d).bijections for d in range(3)])

    def follow_calibration(h):
        return h[0] ^ h[1]

    for reversal in (False, True):
        task = studies.controller(reversal=reversal)
        cue = task.decide(lambda h: h[1], score=int)
        result = task.decide(lambda h: h, score=int, policy=follow_calibration)
        print("Reversal", reversal, "cue optimum", cue.with_view,
              "calibrated policy", result.actual)
    print("Recovery deadlines", studies.recovery_times().curve)
    print("Opposing turns", studies.particles().rows)

    # A row holds eight possible futures per action. Sum within each
    # information group before taking the maximum. Preserve all repeats.
    turns = studies.turn_sweep()

    def mean_reads(histogram):
        return Fraction(sum(i * count for i, count in enumerate(histogram)), 8)

    def local(h):
        return h[1], h[2] & 1

    native = turns.decide(local, score=mean_reads, policy=lambda k: 2 * k[1] - 1)
    results = dict(fixed=native.fixed, native=native.actual, local=native.with_view)
    for name, view in [
        ("bit", lambda h: (local(h), (h[3] >> 11) & 1)),
        ("pattern", lambda h: (local(h), h[3])),
        ("history", lambda h: h[2]),
    ]:
        results[name] = turns.decide(view, score=mean_reads).with_view
    value = turns.value_of_information(local, lambda h: h[3], score=mean_reads)
    print("Trace changes the best turn in", len(value.conflicts),
          "of", len(native.best_actions), "local groups. Mean gain", value.gain)
    assert value.before == results["local"] and value.after == results["pattern"]
    assert results == access_bounds()
    print("C72 mean reads", {k: round(float(v), 5) for k, v in results.items()})


if __name__ == "__main__":
    main()

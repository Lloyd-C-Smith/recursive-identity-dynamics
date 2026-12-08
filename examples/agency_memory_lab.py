"""Matched-memory test of operational agency: no personal identity assumed."""
from collections import Counter, defaultdict
from itertools import product, permutations

VALUES = tuple(range(4))  # two binary output coordinates
TABLES = tuple(product(VALUES, repeat=2))


def encode_raw(before):
    return before[0] | (before[1] << 2)


def effect(before):
    return before[0] ^ before[1]


def predict_factored(before, new_zero):
    return new_zero ^ effect(before)


def predict_raw(before, new_zero):
    # Translate the old command-1 outcome by the observed baseline change.
    # Same inputs, four memory bits, two XOR operations; no self variable.
    return before[1] ^ (before[0] ^ new_zero)


def parity(x):
    return x.bit_count() % 2


def projection(masks, value):
    return sum(parity(m & value) << i for i, m in enumerate(masks))


def subspaces():
    # Every unordered two-dimensional linear row space exactly once.
    return tuple(sorted({tuple(sorted((a, b, a ^ b)))
                         for a in range(1, 16) for b in range(a + 1, 16)}))


def prediction_groups(code):
    """Collect observed next outputs for a given stored code and new baseline.

    No semantic feature is given to this search; the examples specify an
    additive context shift. All 16 prior tables have equal weight.
    """
    groups = defaultdict(Counter)
    for before, new_zero in product(TABLES, VALUES):
        groups[code(before), new_zero][predict_raw(before, new_zero)] += 1
    return groups


def optimum_correct(code):
    return sum(max(outcomes.values()) for outcomes in prediction_groups(code).values())


def correct_policy(table, target):
    return next((a for a, value in enumerate(table) if value == target), None)


def control_score(predicted, actual, target):
    action = correct_policy(predicted, target)
    return (target not in actual) if action is None else actual[action] == target


def invertible_encodings():
    # Ordered independent rows over GF(2); exact finite enumeration.
    for a in range(1, 16):
        for b in range(1, 16):
            if b == a:
                continue
            span = {0, a, b, a ^ b}
            for c in range(1, 16):
                if c in span:
                    continue
                span3 = span | {x ^ c for x in span}
                for d in range(1, 16):
                    if d not in span3:
                        yield a, b, c, d


def run():
    # Learn an unknown two-command response by observing each command once.
    # Shift all outputs by the same hidden XOR offset, then probe command zero.
    n = exact = stale = decisions = 0
    for before, new_zero in product(TABLES, VALUES):
        # Separate simulator implementation: apply one context shift to both.
        shift = before[0] ^ new_zero
        actual = (before[0] ^ shift, before[1] ^ shift)
        f, r = predict_factored(before, new_zero), predict_raw(before, new_zero)
        assert f == r == actual[1]
        exact += int(f == actual[1]); stale += int(before[1] == actual[1]); n += 1
        for target in VALUES:
            assert control_score((new_zero, f), actual, target)
            decisions += 1
    print('Stable action effects:', exact, '/', n, 'exact new command-1 predictions;', decisions, 'correct target/abstention decisions')
    print('Unadapted lookup:', stale, '/', n)
    # Deletion test: best possible decoder given retained information.
    for name, code in [('full raw table', lambda t: t), ('effect register only', effect),
                       ('baseline register only', lambda t:t[0]),
                       ('command-one row only', lambda t:t[1]),
                       ('control-present flag only', lambda t:effect(t)!=0)]:
        print(name, optimum_correct(code), '/', n)
    spaces = subspaces(); assert len(spaces) == 35
    scores = Counter(); perfect = []
    for space in spaces:
        score = optimum_correct(lambda t:projection(space[:2], encode_raw(t)))
        scores[score] += 1
        if score == n: perfect.append(space)
    print('All 35 two-bit linear summary spaces:', dict(sorted(scores.items())))
    print('Perfect row space:', perfect)
    assert perfect == [(5,10,15)]
    # Every invertible full-memory re-encoding permits the very same predictions
    # and decisions. Test all possible linear basis choices, not just two models.
    counts = Counter(); checks = 0
    for rows in invertible_encodings():
        decoder = {projection(rows,encode_raw(t)):t for t in TABLES}
        assert len(decoder) == 16
        for before, new_zero in product(TABLES, VALUES):
            recovered = decoder[projection(rows,encode_raw(before))]
            assert predict_raw(recovered,new_zero) == predict_factored(before,new_zero)
            checks += 1
        score = optimum_correct(lambda t:projection(rows[:2],encode_raw(t)))
        counts[score] += 1
    print('All full-rank four-bit encodings:', sum(counts.values()), 'full-memory comparisons:',checks)
    print('Retain first two bits, optimal exact predictions out of 64:',dict(sorted(counts.items())))
    # Target task distinguishes every response table: different tables cannot
    # share a deterministic correct action/abstention policy on all targets.
    # Some tables have two correct actions for one target; test intersections.
    def allowed(t, target):
        a = {i for i,y in enumerate(t) if y == target}
        return a if a else {None}
    separated=0
    for i, t in enumerate(TABLES):
        for u in TABLES[i+1:]:
            assert any(not (allowed(t,x) & allowed(u,x)) for x in VALUES)
            separated += 1
    print('Pairwise incompatible exact-control policies:', separated, '=> minimum 16 distinguishable stored states before a fresh baseline measurement')
    # Context can also change the action-dependent effect, with identical
    # training observations and identical fresh command-zero output.
    mismatches = total = 0
    for old, new_zero, new_delta in product(TABLES,VALUES,VALUES):
        if new_delta == effect(old): continue
        actual = new_zero ^ new_delta
        mismatches += int(predict_factored(old,new_zero)!=actual)
        total += 1
    print('Action-effect change adversary:',mismatches,'/',total,'wrong command-1 forecasts')
    assert mismatches == total == 192
    print('An operational effect is learned from interventions; ownership, existence of a self and consciousness are not inferred.')


if __name__ == '__main__':
    run()

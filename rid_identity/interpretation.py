"""Finite historical inference, channel selection and resource-bounded diagnosis."""
from collections import Counter
from fractions import Fraction
from ._binary import masks


def affine_candidates(width, observations):
    """Consistent affine Boolean laws, encoded as mask plus high intercept bit."""
    if type(width) is not int or not 0 <= width <= 16:
        raise ValueError('width must be between 0 and 16')
    observations = tuple(observations)
    masks((x for x, _ in observations), width)
    if any(y not in (0, 1) for _, y in observations):
        raise ValueError('observations must be binary')
    return tuple(f for f in range(1 << (width+1)) if all(
        (f & (x | (1 << width))).bit_count() % 2 == y for x, y in observations))


def bind_history(actions, outcomes):
    """Join (tag, preparation, binary action) and (tag, binary success) records."""
    actions, outcomes = tuple(actions), tuple(outcomes)
    results = dict(outcomes)
    tags = {tag for tag, _, _ in actions}
    if len(tags) != len(actions) or len(results) != len(outcomes) or tags != results.keys():
        raise ValueError('historical tags must match uniquely')
    if any(a not in (0, 1) or results[tag] not in (0, 1) for tag, _, a in actions):
        raise ValueError('actions and success bits must be binary')
    return tuple((x, a ^ (1-int(results[tag]))) for tag, x, a in actions)


def sensor_accuracy(laws, sensor, *, preparations=None):
    """Exact Bayes-optimal accuracy, uniform law and preparation priors.

    Each law is a complete target table; sensor is a single common readout table.
    The law is unknown to the decoder. No claim of equal processing cost.
    """
    sensor, laws = tuple(sensor), tuple(tuple(t) for t in laws)
    if not sensor or not laws or any(len(t) != len(sensor) for t in laws):
        raise ValueError('nonempty tables must have a common domain')
    xs = tuple(range(len(sensor)) if preparations is None else preparations)
    if not xs or any(type(x) is not int or not 0 <= x < len(sensor) for x in xs):
        raise ValueError('invalid preparation indices')
    groups = {}
    for law in laws:
        for x in xs:
            groups.setdefault(sensor[x], Counter())[law[x]] += 1
    return Fraction(sum(max(c.values()) for c in groups.values()), len(laws)*len(xs))


def diagnose_tests(tests, capacity, *, recharge=False, max_beliefs=4096):
    """Binary diagnostic tests on uniformly likely hidden keys.

    Predict a test result; success restores one unit if recharge, failure costs
    one. Zero reserve is terminal. Return initial optimal joint survival/key
    accuracy and whether all observable equivalence classes can be resolved safely.
    """
    tests = tuple(tuple(t) for t in tests)
    if not tests or not tests[0] or any(len(t) != len(tests[0]) or any(v not in (0, 1) for v in t) for t in tests):
        raise ValueError('nonempty binary test tables must share a domain')
    if type(capacity) is not int or capacity < 1 or type(max_beliefs) is not int or max_beliefs < 1:
        raise ValueError('positive capacity and belief bound required')
    n = len(tests[0]); full = (1 << n)-1
    ones = tuple(sum(1 << i for i, v in enumerate(t) if v) for t in tests)
    beliefs = {full}; queue = [full]
    for b in queue:
        for m in ones:
            for c in (b & m, b & ~m):
                if c and c not in beliefs:
                    if len(beliefs) == max_beliefs:
                        raise ValueError('diagnostic belief budget exceeded')
                    beliefs.add(c); queue.append(c)
    states = [(b, c) for b in beliefs for c in range(1, capacity+1)]
    edges = {}
    for b, c in states:
        edges[b, c] = [tuple((s, r) for s, r in ((good, min(capacity, c+int(recharge))), (b ^ good, c-1)) if s)
                       for m in ones for good in (b & m, b & ~m)]
    win = {s for s in states if all(s[0] & m in (0, s[0]) for m in ones)}
    value = dict.fromkeys(states, 1)
    while True:
        nxt = win | {s for s in states if any(all(t in win for t in a) for a in edges[s])}
        v = {s: max([value[s]] + [sum(value.get(t, 0) for t in a) for a in edges[s]]) for s in states}
        if nxt == win and v == value:
            break
        win, value = nxt, v
    return dict(guaranteed_observable_resolution=(full, capacity) in win,
                optimal_survival_correct_key=Fraction(value[full, capacity], n),
                belief_count=len(beliefs))


def provenance_candidates(routes, audits):
    """Identify routing hypotheses from (context, trusted value, ordered banks).

    A route is a table of bank indices, one per context. Conflicting or
    ambiguous archives remain conflicting or ambiguous; no tie is hidden.
    """
    routes = tuple(tuple(r) for r in routes)
    audits = tuple((c, value, tuple(banks)) for c, value, banks in audits)
    if any(type(c) is not int or c < 0 or not banks for c, _, banks in audits):
        raise ValueError('invalid audit context or empty bank')
    if any(c >= len(r) or type(r[c]) is not int or not 0 <= r[c] < len(banks)
           for r in routes for c, _, banks in audits):
        raise ValueError('route outside audited bank domain')
    return tuple(r for r in routes if all(banks[r[c]] == value for c, value, banks in audits))


def local_effect(baseline, intervened):
    """Signed binary change under a matched local intervention (Gate 8)."""
    baseline, intervened = tuple(baseline), tuple(intervened)
    if len(baseline) != len(intervened) or any(v not in (0, 1) for v in baseline+intervened):
        raise ValueError('matched binary observations required')
    return tuple(int(a) ^ int(b) for a, b in zip(baseline, intervened))

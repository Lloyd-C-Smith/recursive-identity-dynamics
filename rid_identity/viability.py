"""Finite survival-relevant state abstraction from controlled transition counts.

The host supplies observed state labels, actions, and an absorbing failure label.
This is a finite Markov model, not an autonomous observer or a causal discovery API.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, log, log1p, expm1, sqrt


def _integer(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return value


def _label(value):
    return isinstance(value, str) and bool(value.strip())


def _counts(counts, failure):
    if not _label(failure) or not isinstance(counts, dict) or not counts:
        raise ValueError("provide live-state counts and a failure label")
    if failure in counts or not all(_label(s) for s in counts):
        raise ValueError("failure must not have a live transition row; use string states")
    states = tuple(sorted(counts))
    first = counts[states[0]]
    if not isinstance(first, dict) or not first or not all(_label(a) for a in first):
        raise ValueError("provide a nonempty common action alphabet")
    actions = tuple(sorted(first))
    rows, sizes = {}, {}
    for s in states:
        if not isinstance(counts[s], dict) or set(counts[s]) != set(actions):
            raise ValueError("every live state needs counts for every action")
        for a in actions:
            row = counts[s][a]
            if not isinstance(row, dict) or not set(row) <= set(states + (failure,)):
                raise ValueError("unknown next state or invalid transition counts")
            n = sum(_integer(v, "count") for v in row.values())
            if not n:
                raise ValueError("every state-action row needs observations")
            rows[s, a] = {t: Fraction(row.get(t, 0), n) for t in states + (failure,)}
            sizes[s, a] = n
    return states, actions, rows, sizes


def _project(row, blocks):
    return tuple(sum((row[t] for t in block), Fraction(0)) for block in blocks)


def _tv(x, y):
    return sum(abs(a-b) for a, b in zip(x, y)) / 2


@dataclass(frozen=True)
class ViabilityModel:
    blocks: tuple
    actions: tuple
    failure: str
    transitions: tuple  # block, action, destination block; exact rational probabilities
    empirical_defect: Fraction

    def block_of(self, state):
        for i, block in enumerate(self.blocks):
            if state in block:
                return i
        raise ValueError("unobserved state: no certified representation")


def fit_self_model(counts, *, failure="failed", tolerance=0.0):
    """Discover a controlled partition; exact coarsest refinement at tolerance zero.

    Positive tolerance uses deterministic complete-link splitting, not globally
    minimal clustering. Counts describe an empirical kernel, not known true laws.
    """
    if type(tolerance) not in (int, float) or not isfinite(tolerance) or not 0 <= tolerance <= 1:
        raise ValueError("tolerance must be between zero and one")
    tol = Fraction(str(tolerance))
    states, actions, rows, _ = _counts(counts, failure)
    blocks = (states, (failure,))
    while True:
        signatures = {s: tuple(_project(rows[s, a], blocks) for a in actions) for s in states}
        refined = []
        for block in blocks[:-1]:
            groups = []
            for s in block:
                for group in groups:
                    if all(all(_tv(x, y) <= tol for x, y in zip(signatures[s], signatures[t])) for t in group):
                        group.append(s)
                        break
                else:
                    groups.append([s])
            refined.extend(tuple(g) for g in groups)
        new = tuple(refined) + ((failure,),)
        if new == blocks:
            break
        blocks = new
    transitions = tuple(signatures[block[0]] for block in blocks[:-1])
    transitions += (tuple(tuple(Fraction(int(i == len(blocks)-1)) for i in range(len(blocks))) for _ in actions),)
    defect = max(_tv(signatures[s][j], transitions[i][j])
                 for i, block in enumerate(blocks[:-1]) for s in block for j in range(len(actions)))
    return ViabilityModel(blocks, actions, failure, transitions, defect)


def survival_plan(model, *, horizon, budget, costs):
    """Finite-horizon optimal survival on the learned quotient (no external action)."""
    h, b = _integer(horizon, "horizon"), _integer(budget, "budget")
    if not isinstance(costs, dict) or set(costs) != set(model.actions):
        raise ValueError("costs must specify every action")
    c = [_integer(costs[a], "cost") for a in model.actions]
    n = len(model.blocks)
    if (h+1)*(b+1)*n*n*len(c) > 2_000_000:
        raise ValueError("planning problem exceeds operation budget")
    values, policy = {}, {}
    for k in range(b+1):
        for i in range(n):
            values[0, k, i] = float(i != n-1)
    for t in range(1, h+1):
        for k in range(b+1):
            for i in range(n):
                options = [(sum(float(p)*values[t-1, k-c[j], m]
                                for m, p in enumerate(model.transitions[i][j])), j)
                           for j in range(len(c)) if c[j] <= k and i != n-1]
                if options:
                    value, j = max(options, key=lambda item: (item[0], -c[item[1]], -item[1]))
                    values[t, k, i], policy[t, k, i] = value, model.actions[j]
                else:
                    values[t, k, i], policy[t, k, i] = 0.0, None
    return {"survival": {s: values[h, b, i] for i, block in enumerate(model.blocks) for s in block},
            "policy": policy, "values": values}


def audit_self_model(model, holdout, *, horizon, confidence=0.95):
    """Uniform holdout bound for the fixed model; independent IID draws per row.

    Includes empirical mismatch plus a union-Hoeffding multinomial TV radius.
    Bounds apply to full-state optimum and lifted quotient policy separately.
    Do not reuse holdout for model selection without correcting multiplicity.
    """
    h = _integer(horizon, "horizon")
    if type(confidence) not in (int, float) or not 0 < confidence < 1:
        raise ValueError("confidence must be strictly between zero and one")
    states, actions, rows, sizes = _counts(holdout, model.failure)
    if set(states) != {s for block in model.blocks[:-1] for s in block} or actions != model.actions:
        raise ValueError("holdout must cover every fitted state and action")
    m = len(states)*len(actions)
    k = len(model.blocks)
    factor = log(m)-log1p(-confidence)+k*log(2)
    eps = max(float(_tv(_project(rows[s,a], model.blocks), model.transitions[model.block_of(s)][j]))
              + sqrt(factor/(2*sizes[s,a])) for s in states for j, a in enumerate(actions))
    eps = min(1.0, eps)
    error = 0.0 if h == 0 else (1.0 if eps == 1 else -expm1(h*log1p(-eps)))
    return {"confidence": confidence, "row_tv_bound": eps, "survival_error_bound": error,
            "lifted_policy_regret_bound": min(1.0, 2*error), "rows": m}

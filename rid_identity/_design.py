"""Bounded experimental decision theory, independent of storage and execution.

Likelihoods describe conditionally independent, repeatable preparations. The host
specifies the model family and terminal utilities; no physical access is inferred.
"""
from functools import lru_cache
from math import exp, fsum, log, log2, sqrt

from . import _hypotheses as h
from ._validation import _number
from .adaptive import _unit


def _allowed(study, allowed):
    if not set(allowed) <= set(study["experiments"]):
        raise ValueError("unknown experiment in the explicit allowlist")
    return sorted(set(allowed))


def _live(study):
    # A tiny nonzero likelihood is not a logical refutation, even after underflow.
    return [] if study["contradicted"] else sorted(k for k, v in study["log_weights"].items() if v is not None)


def compatible(study, allowed):
    """Exact likelihood-equivalence classes on the supplied experiment alphabet."""
    allowed = _allowed(study, allowed)
    groups = {}
    for model in _live(study):
        signature = tuple(tuple(sorted(study["experiments"][name]["likelihoods"][model].items())) for name in allowed)
        groups.setdefault(signature, []).append(model)
    return {"classes": sorted(groups.values()), "allowed": allowed,
            "contradicted": study["contradicted"], "identifiable": len(groups) == len(_live(study)) and bool(groups)}


def claims(study, values):
    """Bounds a normalized scalar across every logically surviving supplied model."""
    values = {k: _unit(v) for k,v in h.bounded_mapping(values, "claim values", 16).items()}
    if set(values) != set(study["priors"]):
        raise ValueError("provide the claim value for every hypothesis")
    live = _live(study)
    if not live:
        return {"minimum": None, "maximum": None, "invariant": False, "models": [], "contradicted": True}
    lo, hi = min(values[k] for k in live), max(values[k] for k in live)
    return {"minimum": lo, "maximum": hi, "invariant": lo == hi, "models": live, "contradicted": False}


def utility_table(study, utilities):
    table = {}
    for decision, row in h.bounded_mapping(utilities, "terminal decisions", 32).items():
        row = h.bounded_mapping(row, "utility row", 16)
        if set(row) != set(study["priors"]):
            raise ValueError("utility row must include every hypothesis")
        table[decision] = {k: _unit(v) for k,v in row.items()}
    return table


def plan(study, allowed, *, objective, horizon, utilities=None):
    """Exact bounded Bayesian lookahead, with an explicit option to stop.

    Resource constraints apply at every branch. Enumerates outcome-contingent
    policies by dynamic programming; a bounded search raises rather than silently
    substituting a heuristic. Only the first experiment may be executed.
    """
    allowed = _allowed(study, allowed)
    _number("horizon", horizon, 1, 8)
    if objective not in ("information", "identify", "utility"):
        raise ValueError("unknown Bayesian objective")
    if objective == "utility":
        utilities = utility_table(study, utilities)
    elif utilities is not None:
        raise ValueError("utilities are only accepted for the utility objective")
    p = h.posterior(study)
    if p is None:
        return {"experiment": None, "ranking": [], "value": None, "stop_value": None, "terminal_decision": None, "nodes": 0}
    models, units = sorted(p), sorted(study["remaining"])
    total = fsum(p.values())
    start = tuple(p[m]/total for m in models)
    budget = tuple(study["remaining"][k] for k in units)
    experiments = {}
    for name in allowed:
        spec = study["experiments"][name]
        cost = tuple(spec["cost"].get(k, 0) for k in units)
        outcomes = sorted(next(iter(spec["likelihoods"].values())))
        rows = tuple(tuple(spec["likelihoods"][m][o] for m in models) for o in outcomes)
        experiments[name] = cost, rows
    decisions = ({m: tuple(float(k == m) for k in models) for m in models} if objective == "identify"
                 else {d: tuple(utilities[d][m] for m in models) for d in sorted(utilities)} if objective == "utility" else {})

    def terminal(weights):
        if objective == "information":
            return fsum(w * log2(w) for w in weights if w > 0), None
        name = max(sorted(decisions), key=lambda d: fsum(a*b for a,b in zip(weights, decisions[d])))
        return fsum(a*b for a,b in zip(weights, decisions[name])), name

    nodes = 0
    expansions = 0

    def branches(name, weights, remaining, depth):
        nonlocal expansions
        cost, rows = experiments[name]
        expansions += len(rows)
        if expansions > 500000:
            raise ValueError("experimental search limit exceeded; reduce horizon or allowlist")
        rest = tuple(a-b for a,b in zip(remaining,cost))
        terms = []
        for row in rows:
            joint = tuple(a*b for a,b in zip(weights,row))
            mass = fsum(joint)
            if mass:
                terms.append(mass * solve(tuple(x/mass for x in joint), rest, depth-1))
        return fsum(terms)

    @lru_cache(maxsize=100000)
    def solve(weights, remaining, depth):
        nonlocal nodes
        nodes += 1
        if nodes > 100000:
            raise ValueError("experimental search limit exceeded; reduce horizon or allowlist")
        value, _ = terminal(weights)
        if depth:
            for name, (cost, _) in experiments.items():
                if all(a >= b for a,b in zip(remaining,cost)):
                    value = max(value, branches(name, weights, remaining, depth))
        return value

    stop, terminal_decision = terminal(start)
    ranking = []
    for name, (cost, _) in experiments.items():
        if all(a >= b for a,b in zip(budget,cost)):
            value = branches(name, start, budget, horizon)
            immediate = value if horizon == 1 else branches(name, start, budget, 1)
            ranking.append({"experiment": name, "value": value, "gain": max(0., value-stop),
                            "immediate_value": immediate, "cost": study["experiments"][name]["cost"]})
    # Prefer immediate progress on a tie; avoid spending resources on a useless
    # first test merely because a useful test can follow it.
    info = {r["experiment"]: r["information_bits"] for r in h.scores(study, allowed)}
    ranking.sort(key=lambda r: (-round(r["value"], 12), -round(r["immediate_value"],12),
                               -round(info[r["experiment"]],12), sum(r["cost"].values()), r["experiment"]))
    best = ranking[0] if ranking and ranking[0]["value"] > stop+1e-12 else None
    return {"experiment": best["experiment"] if best else None, "ranking": ranking,
            "value": best["value"] if best else stop, "stop_value": stop,
            "terminal_decision": terminal_decision, "nodes": nodes}


def robust_detection(study, allowed, nulls, *, iterations=4096):
    """One-shot minimax design against composite alternatives, with a certificate.

    A detection is an outcome impossible under *all* supplied live null models.
    Optimize mixtures of individually affordable tests. Multiplicative weights
    yields a primal feasible mixture and a dual upper bound; the gap is explicit.
    No false-positive tolerance, timing model or hidden execution is inferred.
    """
    allowed = _allowed(study, allowed)
    _number("iterations", iterations, 1, 20000)
    if not nulls or not set(nulls) <= set(study["priors"]):
        raise ValueError("supply nonempty null hypotheses from the study")
    live = _live(study)
    nulls = sorted(set(nulls) & set(live))
    alternatives = sorted(set(live) - set(nulls))
    names, matrix = [], []
    for name in allowed:
        spec = study["experiments"][name]
        if h.affordable(spec["cost"], study["remaining"]) and nulls and alternatives:
            rows = spec["likelihoods"]
            witnesses = [o for o in rows[nulls[0]] if all(rows[n][o] == 0 for n in nulls)]
            names.append(name)
            matrix.append([fsum(rows[a][o] for o in witnesses) for a in alternatives])
    if not names:
        return {"mixture": {}, "lower_bound": None, "upper_bound": None, "gap": None,
                "nulls": nulls, "alternatives": alternatives, "detection_by_alternative": {}}
    # The dual adversary puts more weight on hard-to-detect alternatives.
    # Its best response is an upper bound; the averaged primal play is a lower bound.
    n = len(alternatives)
    eta = sqrt(2*log(max(2,n))/iterations)
    logs, counts, total = [0.]*n, [0]*len(names), [0.]*n
    upper = 1.
    for i in range(iterations):
        top = max(logs)
        weights = [exp(x-top) for x in logs]
        z = fsum(weights)
        weights = [w/z for w in weights]
        scores = [fsum(w*v for w,v in zip(weights,row)) for row in matrix]
        j = max(range(len(names)), key=lambda k: scores[k])
        upper = min(upper, scores[j])
        counts[j] += 1
        for k,v in enumerate(matrix[j]):
            total[k] += v
            logs[k] -= eta*v
        # A pure design can already be optimal; stop when the certificate closes.
        if upper - min(total)/(i+1) <= 1e-12:
            break
    probabilities = {name: c/(i+1) for name,c in zip(names,counts) if c}
    detection = {a: fsum(probabilities.get(name,0)*row[k] for name,row in zip(names,matrix))
                 for k,a in enumerate(alternatives)}
    lower = min(detection.values())
    upper = max(lower, upper)
    return {"mixture": probabilities, "lower_bound": lower, "upper_bound": upper,
            "gap": upper-lower, "nulls": nulls, "alternatives": alternatives,
            "detection_by_alternative": detection, "iterations": i+1}

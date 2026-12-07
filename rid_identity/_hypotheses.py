"""Discrete Bayesian experimental design with an exact integer resource ledger."""
from collections.abc import Mapping
from math import exp, fsum, log, log2

from ._validation import _number, _text
from .adaptive import _unit


def key(value):
    return _text("identifier", value, identifier=True)


def bounded_mapping(values, label, maximum, *, empty=False):
    if not isinstance(values, Mapping) or len(values) > maximum or (not values and not empty):
        raise ValueError(f"{label} must be a mapping of {'0' if empty else '1'} to {maximum} entries")
    return {key(k): v for k, v in values.items()}


def resources(values):
    return {k: _number(k, v, 0, 2**53 - 1) for k, v in bounded_mapping(values, "resources", 16, empty=True).items()}


def affordable(cost, remaining):
    return set(cost) <= set(remaining) and all(v <= remaining[k] for k, v in cost.items())


def debit(cost, remaining):
    if not affordable(cost, remaining):
        raise ValueError("experiment or plan exceeds its declared resource budget")
    return {k: v - cost.get(k, 0) for k, v in remaining.items()}


def probabilities(values, label, maximum):
    p = {k: _unit(v) for k, v in bounded_mapping(values, label, maximum).items()}
    total = fsum(p.values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"{label} probabilities must sum to one")
    return {k: v / total for k, v in p.items()}


def define(priors, experiments, budget):
    priors = probabilities(priors, "priors", 16)
    if len(priors) < 2 or any(v <= 0 for v in priors.values()):
        raise ValueError("supply at least two hypotheses with positive prior probability")
    budget = resources(budget)
    specs = {}
    for name, spec in bounded_mapping(experiments, "experiments", 32).items():
        if not isinstance(spec, Mapping) or set(spec) != {"likelihoods", "cost"}:
            raise ValueError("experiment requires likelihoods and cost")
        rows = bounded_mapping(spec["likelihoods"], "likelihoods", 16)
        if set(rows) != set(priors):
            raise ValueError("experiment needs a likelihood row for every hypothesis")
        rows = {h: probabilities(p, "outcomes", 32) for h, p in rows.items()}
        outcomes = set(next(iter(rows.values())))
        if any(set(p) != outcomes for p in rows.values()):
            raise ValueError("all hypotheses must use the same experiment outcome names")
        cost = resources(spec["cost"])
        if not set(cost) <= set(budget):
            raise ValueError("experiment cost names must be declared in the study budget")
        specs[name] = {"likelihoods": rows, "cost": cost}
    return {"priors": priors, "log_weights": {h: log(p) for h, p in priors.items()},
            "experiments": specs, "budget": budget, "remaining": budget.copy(), "revision": 0,
            "contradicted": False, "observations": 0}


def posterior(study):
    if study["contradicted"]:
        return None
    return {h: exp(v) if v is not None else 0.0 for h, v in study["log_weights"].items()}


def _entropy(p):
    return -fsum(v * log2(v) for v in p.values() if v > 0)


def scores(study, allowed):
    p = posterior(study)
    if p is None:
        return []
    result = []
    for name in sorted(allowed):
        spec = study["experiments"][name]
        cost = spec["cost"]
        if not affordable(cost, study["remaining"]):
            continue
        rows = spec["likelihoods"]
        outcomes = next(iter(rows.values()))
        entropy_after = 0.0
        for outcome in outcomes:
            joint = {h: p[h] * rows[h][outcome] for h in p}
            mass = fsum(joint.values())
            if mass:
                entropy_after += mass * _entropy({h: v / mass for h, v in joint.items()})
        gain = max(0.0, _entropy(p) - entropy_after)
        burden = fsum(cost[k] / study["budget"][k] for k in cost if study["budget"][k])
        result.append({"experiment": name, "information_bits": gain, "score": gain / (1 + burden), "cost": cost})
    return sorted(result, key=lambda r: (-r["score"], -r["information_bits"], r["experiment"]))


def observe(study, name, outcome):
    spec = study["experiments"][name]
    if outcome not in next(iter(spec["likelihoods"].values())):
        raise ValueError("outcome is not in this experiment's declared outcome vocabulary")
    study["remaining"] = debit(spec["cost"], study["remaining"])
    updated = {h: v + log(spec["likelihoods"][h][outcome]) if v is not None and spec["likelihoods"][h][outcome] > 0 else None
               for h, v in study["log_weights"].items()}
    finite = [v for v in updated.values() if v is not None]
    if not finite:
        study["contradicted"] = True
    else:
        top = max(finite)
        normalizer = top + log(fsum(exp(v - top) for v in finite))
        study["log_weights"] = {h: v - normalizer if v is not None else None for h, v in updated.items()}
    study["revision"] += 1
    study["observations"] += 1
    return {"experiment": name, "outcome": outcome, "posterior": posterior(study),
            "contradicted": study["contradicted"], "remaining": study["remaining"], "revision": study["revision"]}

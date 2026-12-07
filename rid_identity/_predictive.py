"""Small, dependency-free state-conditioned transition models.

Candidate families are fixed by the engine. Grouped validation keeps repeated
measurements of the same initial state in the same fold. This is model selection,
not proof of a causal law; controlled observations remain the host's responsibility.
"""
from math import fsum, sqrt

WINDOW = 64


def _features(values, names, family):
    x = [values[k] for k in names]
    return [1.0] + (x if family != "constant" else []) + (
        [x[i] * x[j] for i in range(len(x)) for j in range(i, len(x))]
        if family == "quadratic" else [])


def _fit(samples, names, family):
    if family == "local":
        groups = {}
        for sample in samples:
            groups.setdefault(tuple(sample["before"][k] for k in names), []).append(sample)
        points = [{"x": list(x), "after": {k: fsum(s["after"][k] for s in group) / len(group)
                                             for k in names}} for x, group in sorted(groups.items())]
        return {"family": family, "points": points, "rank": len(points)}
    # Reorthogonalized modified Gram-Schmidt, skipping linearly dependent
    # columns instead of inverting singular normal equations.
    design = [_features(s["before"], names, family) for s in samples]
    q, columns, r = [], [], []
    for j in range(len(design[0])):
        v = [row[j] for row in design]
        coeff = [0.0] * len(q)
        for _ in range(2):
            for i, qi in enumerate(q):
                c = fsum(a * b for a, b in zip(qi, v))
                coeff[i] += c
                v = [a - c * b for a, b in zip(v, qi)]
        norm = sqrt(fsum(a * a for a in v))
        if norm <= 1e-9 * sqrt(len(samples)):
            continue
        q.append([a / norm for a in v])
        columns.append(j)
        r.append(coeff + [norm])  # upper-triangular matrix, stored by column
    weights = {}
    for k in names:
        y = [s["after"][k] - s["before"][k] for s in samples]
        z = [fsum(a * b for a, b in zip(qi, y)) for qi in q]
        beta = [0.0] * len(q)
        for i in range(len(q) - 1, -1, -1):
            beta[i] = (z[i] - fsum(r[j][i] * beta[j] for j in range(i + 1, len(q)))) / r[i][i]
        weights[k] = beta
    return {"family": family, "columns": columns, "weights": weights, "rank": len(q)}


def evaluate(model, before, names):
    if model["family"] == "local":
        x = [before[k] for k in names]
        # A nearest-state regressor can retain sharply separated response regimes.
        # It predicts absolute outcomes, not increments across a discontinuity.
        nearest = min(model["points"], key=lambda p: (fsum((a-b)**2 for a,b in zip(x, p["x"])), p["x"]))
        return nearest["after"].copy()
    x = _features(before, names, model["family"])
    return {k: min(1.0, max(0.0, before[k] + fsum(
        x[j] * w for j, w in zip(model["columns"], model["weights"][k])))) for k in names}


def _error(predicted, actual):
    return fsum(abs(predicted[k] - actual[k]) for k in actual) / len(actual)


def fit(samples, names):
    """Fit all eligible families, select by grouped out-of-state validation."""
    if not samples:
        raise ValueError("cannot fit without observations")
    groups = {}
    for sample in samples:
        key = tuple(sample["before"][k] for k in names)
        groups.setdefault(key, []).append(sample)
    keys = sorted(groups)
    n = len(keys)
    # Deterministic grouped folds, at most five. With one distinct initial
    # state there is no evidence about generalization; report that explicitly.
    folds = [keys[i::min(n, 5)] for i in range(min(n, 5))] if n > 1 else []
    candidates = []
    for family, minimum in (("constant", 1), ("affine", 3), ("quadratic", 6), ("local", 6)):
        if n < minimum:
            continue
        errors = []
        eligible = True
        for test in folds:
            test_set = set(test)
            training = [s for key in keys if key not in test_set for s in groups[key]]
            model = _fit(training, names, family)
            # Reject saturated high-order fits that can merely interpolate
            # the distinct training states; allow a 1D affine line from 2 points.
            if family == "quadratic" and model["rank"] >= len(keys) - len(test):
                eligible = False
                break
            for key in test:
                errors.extend(_error(evaluate(model, s["before"], names), s["after"]) for s in groups[key])
        if not eligible:
            continue
        model = _fit(samples, names, family)
        model["validation_mae"] = fsum(errors) / len(errors) if errors else None
        model["training_mae"] = fsum(_error(evaluate(model, s["before"], names), s["after"]) for s in samples) / len(samples)
        candidates.append(model)
    # A tie goes to the simpler family. Do not reward tiny floating-point noise.
    best = min(candidates, key=lambda m: (round(m["validation_mae"] or 0.0, 10),
                                          ("constant", "affine", "quadratic", "local").index(m["family"])))
    # Range checks alone miss unobserved joint directions (e.g. training x=y
    # but prediction x!=y). Keep an orthonormal basis of observed state differences.
    anchor = list(keys[0])
    basis = []
    for key in keys[1:]:
        v = [a - b for a, b in zip(key, anchor)]
        for _ in range(2):
            for q in basis:
                c = fsum(a * b for a, b in zip(v, q))
                v = [a - c * b for a, b in zip(v, q)]
        length = sqrt(fsum(a * a for a in v))
        if length > 1e-9:
            basis.append([a / length for a in v])
    return {"selected": best, "candidates": candidates, "samples": len(samples), "distinct": n,
            "anchor": anchor, "basis": basis,
            "ranges": {k: [min(s["before"][k] for s in samples), max(s["before"][k] for s in samples)] for k in names}}


def prediction(fitted, before, names):
    outside = [k for k, (lo, hi) in fitted["ranges"].items() if before[k] < lo - 1e-9 or before[k] > hi + 1e-9]
    v = [before[k] - a for k, a in zip(names, fitted["anchor"])]
    for q in fitted["basis"]:
        c = fsum(a * b for a, b in zip(v, q))
        v = [a - c * b for a, b in zip(v, q)]
    outside_hull = sqrt(fsum(a * a for a in v)) > 1e-8
    model = fitted["selected"]
    predictions = {m["family"]: evaluate(m, before, names) for m in fitted["candidates"]}
    disagreement = max(abs(p[k] - predictions[model["family"]][k]) for p in predictions.values() for k in names)
    return {"prediction": predictions[model["family"]], "family": model["family"],
            "validation_mae": model["validation_mae"], "training_mae": model["training_mae"],
            "samples": fitted["samples"], "distinct_states": fitted["distinct"],
            "outside_ranges": outside, "outside_affine_hull": outside_hull,
            "outside_support": bool(outside or outside_hull), "disagreement": disagreement,
            "alternatives": [{"family": m["family"], "prediction": predictions[m["family"]],
                              "validation_mae": m["validation_mae"], "rank": m["rank"]} for m in fitted["candidates"]]}

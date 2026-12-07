"""RID 4: persistent state-dependent models, experimental inference and planning.

Every action and experiment is a recommendation. The host supplies permissions,
measurements, objective floors and resource units, and remains responsible for
execution and safety. No new permissions or external actions are inferred.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from math import fsum
from uuid import uuid4

from . import _predictive as predictive
from . import _hypotheses as hypotheses
from . import _design as design
from .adaptive import _signals, _unit
from ._types import EventConflictError, InvalidTransitionError, VersionConflictError
from ._validation import _number

_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS rid_science_events (
        identity_id TEXT NOT NULL, sequence INTEGER NOT NULL, event_id TEXT NOT NULL,
        decision_id TEXT, command_json TEXT NOT NULL, result_json TEXT NOT NULL,
        PRIMARY KEY (identity_id, sequence), UNIQUE (identity_id, event_id),
        UNIQUE (identity_id, decision_id), FOREIGN KEY (identity_id, decision_id)
            REFERENCES rid_science_events(identity_id, event_id)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS rid_science_heads (
        identity_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL, state_json TEXT NOT NULL,
        FOREIGN KEY (identity_id, sequence) REFERENCES rid_science_events(identity_id, sequence)
    ) WITHOUT ROWID""",
)

_key = hypotheses.key


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _measure(values):
    values = _signals(values)
    if len(values) > 8:
        raise ValueError("a scientific context supports at most eight measured signals")
    return values


def _names(values, maximum, *, empty=False):
    if not isinstance(values, (list, tuple)) or len(values) > maximum or (not values and not empty):
        raise ValueError("supply a bounded list or tuple of names")
    names = sorted(_key(v) for v in values)
    if len(set(names)) != len(names):
        raise ValueError("duplicate names")
    return names


def _context(state, name, values, *, create=False):
    if not set(state["needs"]) <= set(values):
        raise ValueError("every operating requirement must be measured")
    ctx = state["contexts"].get(name)
    if ctx is None:
        ctx = {"signals": sorted(values), "revision": 0, "actions": {}, "blocks": {}}
        if create:
            state["contexts"][name] = ctx
    if sorted(values) != ctx["signals"]:
        raise ValueError("a context must retain its measured signal names")
    return ctx


def _learn(state, cmd):
    before, after = cmd["before"], cmd["after"]
    if set(before) != set(after):
        raise ValueError("before and after must contain the same measurements")
    ctx = _context(state, cmd["context"], before, create=True)
    name = cmd["action"]
    old = ctx["actions"].get(name, {"samples": [], "streak": 0, "total": 0})
    samples = old["samples"][:]
    error = None
    streak = 0
    pending = old.get("pending")
    sample = {"before": before, "after": after}
    # Model misspecification and interpolation errors are not evidence of drift.
    # Compare exact matched initial states against stable replicate observations.
    reference = samples[:-1] if pending and samples and samples[-1] == pending else samples
    matched = [s["after"] for s in reference if s["before"] == before]
    if samples:
        p = predictive.prediction(predictive.fit(samples, ctx["signals"]), before, ctx["signals"])
        error = max(abs(p["prediction"][k] - after[k]) for k in after)
    matched_error = None
    if len(matched) >= 3:
        mean = {k: fsum(m[k] for m in matched) / len(matched) for k in after}
        spread = max(abs(m[k] - mean[k]) for m in matched for k in after)
        matched_error = max(abs(mean[k] - after[k]) for k in after)
        if spread <= 0.10 and matched_error >= 0.25:
            streak = 1
            if pending and pending["before"] == before and max(
                    abs(pending["after"][k] - after[k]) for k in after) <= 0.10:
                streak = 2
    samples.append(sample)
    changed = streak >= 2
    if changed:
        # Earlier evidence remains in immutable event receipts; archive the
        # previous active model and dependency blocks before starting a revision.
        ctx.setdefault("retired", []).append({"revision": ctx["revision"],
            "actions": ctx["actions"], "blocks": ctx["blocks"]})
        ctx["revision"] += 1
        ctx["actions"] = {}
        ctx["blocks"] = {}
        samples, streak = samples[-2:], 0
    ctx["actions"][name] = {"samples": samples[-predictive.WINDOW:], "streak": streak,
                            "pending": sample if streak else None,
                            "total": old["total"] + 1, "last_error": error}
    return {"context": cmd["context"], "action": name, "revision": ctx["revision"],
            "changed": changed, "suspect": bool(streak), "forecast_error": error,
            "matched_error": matched_error, "matched_replicates": len(matched),
            "samples": len(ctx["actions"][name]["samples"])}


def _forecast(ctx, action, before):
    record = ctx["actions"].get(action)
    if record is None:
        return None
    p = predictive.prediction(predictive.fit(record["samples"], ctx["signals"]), before, ctx["signals"])
    return dict(p, suspect=bool(record["streak"]), revision=ctx["revision"])


def _action_specs(values):
    result = {}
    for name, spec in hypotheses.bounded_mapping(values, "actions", 12).items():
        if not isinstance(spec, Mapping) or set(spec) - {"requires", "cost"}:
            raise ValueError("actions accept requires and cost mappings")
        result[name] = {"requires": _signals(spec.get("requires", {}), empty=True),
                        "cost": hypotheses.resources(spec.get("cost", {}))}
    return result


def _deficit(needs, values):
    return fsum(max(0.0, floor - values[k]) for k, floor in needs.items())


def _plan(state, cmd):
    before, actions, budget = cmd["before"], cmd["actions"], cmd["budget"]
    ctx = _context(state, cmd["context"], before)
    if not set(cmd["guards"]) <= set(before):
        raise ValueError("guard names must be measured signals")
    for spec in actions.values():
        if not set(spec["requires"]) <= set(before) or not set(spec["cost"]) <= set(budget):
            raise ValueError("action requires undeclared measurements or resources")
    models = {name: predictive.fit(record["samples"], ctx["signals"])
              for name, record in ctx["actions"].items() if name in actions and
              len(record["samples"]) >= 4 and not record["streak"]}
    base = {"action": None, "plan": [], "prediction": None, "predicted_final": None,
            "context": cmd["context"], "revision": ctx["revision"], "before": before,
            "budget": budget, "projected_remaining": budget, "subgoals": [],
            "reason": "no supported feasible improvement", "diagnostics": sorted(set(actions) - set(models))}
    for name, fitted in models.items():
        p = predictive.prediction(fitted, before, ctx["signals"])
        err = p["validation_mae"] if p["validation_mae"] is not None else p["training_mae"]
        if p["outside_support"] or err > cmd["max_error"]:
            base["diagnostics"].append(name)
    base["diagnostics"].sort()
    best = (_deficit(state["needs"], before), 0.0, 0, ())
    winner = None

    def visit(values, remaining, path, steps, uncertainty):
        nonlocal best, winner
        if len(path) == cmd["horizon"]:
            return
        for name in sorted(models):
            spec = actions[name]
            if any(values[k] + 1e-9 < floor for k, floor in spec["requires"].items()):
                continue
            if not hypotheses.affordable(spec["cost"], remaining):
                continue
            p = predictive.prediction(models[name], values, ctx["signals"])
            if p["outside_support"] and not cmd["allow_extrapolation"]:
                continue
            # Validation MAE is a model-comparison diagnostic, not a confidence interval.
            # Host may set a tighter tolerance or reject the forecast entirely.
            err = p["validation_mae"] if p["validation_mae"] is not None else p["training_mae"]
            if err > cmd["max_error"]:
                continue
            after = p["prediction"]
            if any(after[k] + 1e-9 < floor for k, floor in cmd["guards"].items()):
                continue
            rem = hypotheses.debit(spec["cost"], remaining)
            new_path, new_steps = path + (name,), steps + [p]
            risk = uncertainty + err + 0.01 / p["samples"]
            used = fsum((budget[k] - rem[k]) / budget[k] for k in budget if budget[k])
            rank = (_deficit(state["needs"], after) + risk, used, len(new_path), new_path)
            if rank < best:
                best, winner = rank, (new_path, new_steps, rem)
            visit(after, rem, new_path, new_steps, risk)

    visit(before, budget, (), [], 0.0)
    if winner is None:
        return base
    path, steps, remaining = winner
    subgoals = [{"signal": k, "minimum": floor, "for": name} for name in path[1:]
                for k, floor in actions[name]["requires"].items() if before[k] < floor]
    return dict(base, action=path[0], plan=list(path), prediction=steps[0]["prediction"],
                predicted_final=steps[-1]["prediction"], projected_remaining=remaining,
                step_models=steps, subgoals=subgoals,
                reason="state-conditioned forecasts improve the operating deficit within the supplied budget")


def _probe(state, cmd):
    control, perturbed = cmd["control"], cmd["perturbed"]
    if set(control) != set(perturbed):
        raise ValueError("matched interventions must contain the same measurements")
    ctx = _context(state, cmd["context"], control, create=True)
    block = ctx["blocks"].setdefault(cmd["block"], {"control": control, "trials": {}})
    if block["control"] != control:
        raise ValueError("a matched block must have exactly the same control measurements")
    group = _encode(cmd["parts"])
    if group in block["trials"]:
        raise InvalidTransitionError("a group already has an observation in this matched block")
    block["trials"][group] = {k: control[k] - perturbed[k] for k in state["needs"]}
    return {"context": cmd["context"], "block": cmd["block"], "parts": cmd["parts"],
            "loss": block["trials"][group], "revision": ctx["revision"]}


def _dependencies(state, ctx):
    losses, matched = {}, {}
    for block in ctx["blocks"].values():
        trials = block["trials"]
        for group, loss in trials.items():
            losses.setdefault(group, []).append(loss)
            parts = json.loads(group)
            singles = [_encode([p]) for p in parts]
            if len(parts) > 1 and all(s in trials for s in singles):
                matched.setdefault(group, []).append({k: loss[k] - fsum(trials[s][k] for s in singles) for k in loss})
    def mean(rows):
        return {k: fsum(r[k] for r in rows) / len(rows) for k in state["needs"]}
    result = []
    for group in sorted(losses):
        rows = losses[group]
        average = mean(rows)
        residuals = matched.get(group, [])
        result.append({"parts": json.loads(group), "trials": len(rows), "mean_loss": average,
                       "status": "support" if len(rows) >= 3 and max(average.values()) >= 0.2 else "unresolved",
                       "matched_blocks": len(residuals), "joint_excess": mean(residuals) if residuals else None})
    return result


class Scientist:
    """Use via ``Identity.science``. Transactional evidence, not a runtime executor."""

    def __init__(self, store):
        self._store = store
        with store._transaction(write=True):
            for sql in _SCHEMA:
                store._db.execute(sql)

    def snapshot(self):
        with self._store._lock:
            row = self._store._db.execute("SELECT state_json FROM rid_science_heads WHERE identity_id = ?",
                                          (self._store.identity_id,)).fetchone()
            return json.loads(row[0]) if row else None

    def _state(self):
        state = self.snapshot()
        if state is None:
            raise InvalidTransitionError("configure the scientific self first")
        return state

    def configure(self, needs=None, *, event_id=None, expected_version=None):
        """Form a scientific self, or adopt an existing adaptive self's ID and needs."""
        return self._apply({"op": "configure", "needs": None if needs is None else _measure(needs)}, event_id, expected_version)

    def learn(self, context, action, before, after, *, event_id=None, expected_version=None):
        return self._apply({"op": "learn", "context": _key(context), "action": _key(action),
                            "before": _measure(before), "after": _measure(after)}, event_id, expected_version)

    def predict(self, context, action, before):
        """Compare learned model families on a measured state, without writing an event."""
        state = self._state()
        before = _measure(before)
        return _forecast(_context(state, _key(context), before), _key(action), before)

    def assess(self, context, before):
        """Review predictions, validation errors and collective dependency evidence."""
        state = self._state()
        context, before = _key(context), _measure(before)
        ctx = _context(state, context, before)
        return {"self_id": state["self_id"], "version": state["version"], "context": context,
                "revision": ctx["revision"], "needs": state["needs"],
                "actions": {name: _forecast(ctx, name, before) for name in sorted(ctx["actions"])},
                "dependencies": _dependencies(state, ctx)}

    def choose(self, context, before, actions, *, budget=None, guards=None, horizon=1,
               allow_extrapolation=False, max_error=0.15, event_id=None, expected_version=None):
        """Recommend a bounded sequence; costs are cumulative, not per-step allowances."""
        if type(allow_extrapolation) is not bool:
            raise ValueError("allow_extrapolation must be boolean")
        return self._apply({"op": "choose", "context": _key(context), "before": _measure(before),
                            "actions": _action_specs(actions), "budget": hypotheses.resources({} if budget is None else budget),
                            "guards": _signals({} if guards is None else guards, empty=True),
                            "horizon": _number("horizon", horizon, 1, 4), "allow_extrapolation": allow_extrapolation,
                            "max_error": _unit(max_error)}, event_id, expected_version)

    def reflect(self, decision_id, after, *, event_id=None, expected_version=None):
        return self._apply({"op": "reflect", "decision_id": _key(decision_id), "after": _measure(after)}, event_id, expected_version)

    def probe(self, context, parts, block, control, perturbed, *, event_id=None, expected_version=None):
        """Matched single or collective intervention, with an explicit replicate ID."""
        return self._apply({"op": "probe", "context": _key(context), "parts": _names(parts, 16),
                            "block": _key(block), "control": _measure(control), "perturbed": _measure(perturbed)}, event_id, expected_version)

    def dependencies(self, context):
        state = self._state()
        ctx = state["contexts"].get(_key(context))
        return _dependencies(state, ctx) if ctx else []

    def rank_trials(self, context, candidates, *, budget=None):
        """Rank host-authorized transition trials by evidence gaps and model disagreement.

        This is a diagnostic heuristic, not Bayesian information gain. A returned
        trial is not executed, reserved, or charged. The host reports an actual
        controlled observation using learn().
        """
        state = self._state()
        context = _key(context)
        budget = hypotheses.resources({} if budget is None else budget)
        ranked = []
        fits = {}
        for name, spec in hypotheses.bounded_mapping(candidates, "trials", 32).items():
            if not isinstance(spec, Mapping) or set(spec) - {"action", "before", "cost"} or not {"action", "before"} <= set(spec):
                raise ValueError("a trial requires action and before, with optional cost")
            before, action = _measure(spec["before"]), _key(spec["action"])
            ctx = _context(state, context, before)
            cost = hypotheses.resources(spec.get("cost", {}))
            if not set(cost) <= set(budget):
                raise ValueError("trial uses an undeclared resource")
            if not hypotheses.affordable(cost, budget):
                continue
            record = ctx["actions"].get(action)
            if record is None:
                gap, reason, p = 2.0, "unobserved action", None
            else:
                if action not in fits:
                    fits[action] = predictive.fit(record["samples"], ctx["signals"])
                p = predictive.prediction(fits[action], before, ctx["signals"])
                error = p["validation_mae"] if p["validation_mae"] is not None else p["training_mae"]
                gap = p["disagreement"] + error + 1 / p["samples"]
                reason = "model disagreement and validation error"
                if p["outside_support"]:
                    gap += 1
                    reason = "state outside observed support"
                if record["streak"]:
                    gap += 1
                    reason = "recent surprising observation"
            burden = fsum(cost[k] / budget[k] for k in cost if budget[k])
            ranked.append({"trial": name, "action": action, "before": before, "cost": cost,
                           "score": gap / (1 + burden), "reason": reason, "forecast": p})
        return sorted(ranked, key=lambda r: (-r["score"], r["trial"]))

    def define_study(self, name, priors, experiments, budget, *, event_id=None, expected_version=None):
        """Declare competing hypotheses and observation likelihoods; no law is presumed true."""
        return self._apply({"op": "define_study", "name": _key(name),
                            "study": hypotheses.define(priors, experiments, budget)}, event_id, expected_version)

    @staticmethod
    def _study(state, name):
        if name not in state["studies"]:
            raise InvalidTransitionError(f"unknown study {name!r}")
        return state["studies"][name]

    def study(self, name):
        study = self._study(self._state(), _key(name))
        return dict(study, posterior=hypotheses.posterior(study))

    def experiment_scores(self, name, allowed):
        study = self._study(self._state(), _key(name))
        return self._rank(study, _names(allowed, 32, empty=True))

    @staticmethod
    def _rank(study, allowed):
        if not set(allowed) <= set(study["experiments"]):
            raise ValueError("unknown experiment in the explicit allowlist")
        return hypotheses.scores(study, allowed)

    def equivalent_models(self, name, allowed):
        """Group compatible models with identical likelihoods on supplied tests."""
        study = self._study(self._state(), _key(name))
        return design.compatible(study, _names(allowed, 32, empty=True))

    def claim_bounds(self, name, values):
        """Bound a normalized claim across all logically compatible supplied models."""
        return design.claims(self._study(self._state(), _key(name)), values)

    def design_experiment(self, name, allowed, *, objective="identify", horizon=1, utilities=None):
        """Read-only, outcome-contingent lookahead under the study's remaining budget."""
        study = self._study(self._state(), _key(name))
        return design.plan(study, _names(allowed, 32, empty=True), objective=objective,
                           horizon=horizon, utilities=utilities)

    def robust_design(self, name, allowed, nulls, *, iterations=4096):
        """Read-only one-shot worst-case detection mixture with primal/dual bounds."""
        study = self._study(self._state(), _key(name))
        return design.robust_detection(study, _names(allowed, 32, empty=True),
                                       _names(nulls, 16), iterations=iterations)

    def recommend_experiment(self, name, allowed, *, objective=None, horizon=1, utilities=None,
                             nulls=None, draw=None, event_id=None, expected_version=None):
        """Record a permitted first experiment, with optional decision-aware lookahead.

        Omitting the objective retains 4.0's information-per-burden selection.
        Detection accepts a host-supplied uniform draw in [0,1) and one shot.
        Recording the actual outcome debits resources via record_experiment().
        """
        cmd = {"op": "recommend_experiment", "name": _key(name),
               "allowed": _names(allowed, 32, empty=True)}
        if objective is None:
            if horizon != 1 or utilities is not None or nulls is not None or draw is not None:
                raise ValueError("select an explicit objective for the new design options")
        else:
            if objective not in ("information", "identify", "utility", "detect"):
                raise ValueError("unknown experiment objective")
            cmd.update(objective=objective, horizon=_number("horizon", horizon, 1, 8))
            if objective == "detect":
                if horizon != 1 or utilities is not None or draw is None:
                    raise ValueError("detection requires a one-shot design and a host uniform draw")
                cmd["nulls"] = _names(nulls, 16)
                cmd["draw"] = _unit(draw)
                if cmd["draw"] >= 1:
                    raise ValueError("draw must lie in [0,1)")
            else:
                if nulls is not None or draw is not None:
                    raise ValueError("nulls and draw require detection objective")
                if objective == "utility":
                    # Validate shape before JSON encoding; model membership is checked atomically.
                    cmd["utilities"] = {k: {m: _unit(v) for m,v in hypotheses.bounded_mapping(row, "utility row", 16).items()}
                                        for k,row in hypotheses.bounded_mapping(utilities, "terminal decisions", 32).items()}
                elif utilities is not None:
                    raise ValueError("utilities require the utility objective")
        return self._apply(cmd, event_id, expected_version)

    def record_experiment(self, decision_id, outcome, *, event_id=None, expected_version=None):
        """Record one result and charge its declared integer cost exactly once."""
        return self._apply({"op": "record_experiment", "decision_id": _key(decision_id),
                            "outcome": _key(outcome)}, event_id, expected_version)

    def history(self, *, after=0, limit=100):
        _number("after", after, 0)
        _number("limit", limit, 1, 1000)
        with self._store._lock:
            rows = self._store._db.execute("""SELECT sequence, command_json, result_json FROM rid_science_events
                WHERE identity_id = ? AND sequence > ? ORDER BY sequence LIMIT ?""",
                (self._store.identity_id, after, limit)).fetchall()
        return [{"sequence": n, "command": json.loads(c), "result": json.loads(r)} for n, c, r in rows]

    def _origin(self, needs):
        # Within the same transaction, adopt 3.0's identity, not its unpaired deltas.
        db = self._store._db
        existing = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rid_adaptive_heads'").fetchone()
        row = db.execute("SELECT state_json FROM rid_adaptive_heads WHERE identity_id=?",
                         (self._store.identity_id,)).fetchone() if existing else None
        adaptive = json.loads(row[0]) if row else None
        if adaptive:
            if needs is not None and needs != adaptive["needs"]:
                raise ValueError("use the existing adaptive requirements or a separate identity namespace")
            needs = _measure(adaptive["needs"])
        if needs is None:
            raise ValueError("declare measured operating requirements")
        return {"identity_id": self._store.identity_id, "self_id": adaptive["self_id"] if adaptive else uuid4().hex,
                "needs": needs, "adopted_adaptive": bool(adaptive), "contexts": {}, "studies": {}}

    def _decision(self, decision_id, op):
        db, scope = self._store._db, self._store.identity_id
        row = db.execute("SELECT command_json, result_json FROM rid_science_events WHERE identity_id=? AND event_id=?",
                         (scope, decision_id)).fetchone()
        if not row or json.loads(row[0])["op"] != op:
            raise InvalidTransitionError("unknown or wrong-type scientific decision")
        if db.execute("SELECT 1 FROM rid_science_events WHERE identity_id=? AND decision_id=?", (scope, decision_id)).fetchone():
            raise InvalidTransitionError("decision already has a recorded result")
        return json.loads(row[1])

    def _apply(self, cmd, event_id, expected_version):
        event_id = uuid4().hex if event_id is None else _key(event_id)
        if expected_version is not None:
            _number("expected_version", expected_version, 0)
        cmd = dict(cmd, event_id=event_id, expected_version=expected_version)
        encoded = _encode(cmd)
        scope, db = self._store.identity_id, self._store._db
        with self._store._transaction(write=True):
            old = db.execute("SELECT command_json, result_json FROM rid_science_events WHERE identity_id=? AND event_id=?",
                             (scope, event_id)).fetchone()
            if old:
                if old[0] != encoded:
                    raise EventConflictError("event ID already identifies another scientific command")
                return json.loads(old[1])
            state = self.snapshot()
            version = state["version"] if state else 0
            if expected_version is not None and version != expected_version:
                raise VersionConflictError(f"expected scientific version {expected_version}, found {version}")
            op, decision_id = cmd["op"], None
            if op == "configure":
                if state is not None:
                    raise InvalidTransitionError("scientific self already configured")
                state = self._origin(cmd["needs"])
                result = {"needs": state["needs"], "adopted_adaptive": state["adopted_adaptive"]}
            elif state is None:
                raise InvalidTransitionError("configure the scientific self first")
            elif op == "learn":
                result = _learn(state, cmd)
            elif op == "choose":
                result = _plan(state, cmd)
            elif op == "probe":
                result = _probe(state, cmd)
            elif op == "reflect":
                decision_id = cmd["decision_id"]
                choice = self._decision(decision_id, "choose")
                if choice["action"] is None:
                    raise InvalidTransitionError("cannot reflect on an abstention")
                ctx = _context(state, choice["context"], choice["before"])
                if ctx["revision"] != choice["revision"]:
                    raise VersionConflictError("decision belongs to an earlier context revision")
                result = _learn(state, dict(context=choice["context"], action=choice["action"], before=choice["before"], after=cmd["after"]))
                result.update(decision_id=decision_id, decision_error=max(abs(v - cmd["after"][k]) for k, v in choice["prediction"].items()))
            elif op == "define_study":
                if cmd["name"] in state["studies"]:
                    raise InvalidTransitionError("study already exists; use a new name for revised hypotheses")
                state["studies"][cmd["name"]] = cmd["study"]
                result = {"name": cmd["name"], "posterior": hypotheses.posterior(cmd["study"]), "remaining": cmd["study"]["remaining"]}
            elif op == "recommend_experiment":
                study = self._study(state, cmd["name"])
                objective = cmd.get("objective")
                if objective is None:
                    scores = self._rank(study, cmd["allowed"])
                    best = scores[0] if scores and scores[0]["information_bits"] > 1e-12 else None
                    result = {"experiment": best["experiment"] if best else None, "ranking": scores,
                              "reason": "expected information gain" if best else "no informative affordable authorized experiment"}
                elif objective == "detect":
                    result = design.robust_detection(study, cmd["allowed"], cmd["nulls"])
                    selected = None
                    if result["lower_bound"] is not None and result["lower_bound"] > 1e-12:
                        cumulative = 0.0
                        for name, probability in sorted(result["mixture"].items()):
                            selected = name
                            cumulative += probability
                            if cmd["draw"] < cumulative:
                                break
                    result.update(experiment=selected, objective=objective,
                                  reason="worst-case zero-false-positive detection" if selected else "no positive guaranteed detection")
                else:
                    result = design.plan(study, cmd["allowed"], objective=objective,
                                         horizon=cmd["horizon"], utilities=cmd.get("utilities"))
                    result.update(objective=objective, horizon=cmd["horizon"],
                                  reason="bounded expected terminal value" if result["experiment"] else "no improvement over stopping")
                result.update(name=cmd["name"], revision=study["revision"], remaining=study["remaining"])
            elif op == "record_experiment":
                decision_id = cmd["decision_id"]
                choice = self._decision(decision_id, "recommend_experiment")
                study = self._study(state, choice["name"])
                if choice["experiment"] is None:
                    raise InvalidTransitionError("cannot record an abstention")
                if study["revision"] != choice["revision"]:
                    raise VersionConflictError("experiment recommendation is stale; replan before executing")
                result = hypotheses.observe(study, choice["experiment"], cmd["outcome"])
                result.update(name=choice["name"], decision_id=decision_id)
            else:
                raise ValueError("unknown scientific operation")
            state["version"] = version + 1
            result.update(event_id=event_id, version=state["version"], self_id=state["self_id"])
            db.execute("INSERT INTO rid_science_events VALUES (?, ?, ?, ?, ?, ?)",
                       (scope, version + 1, event_id, decision_id, encoded, _encode(result)))
            db.execute("""INSERT INTO rid_science_heads VALUES (?, ?, ?)
                       ON CONFLICT(identity_id) DO UPDATE SET sequence=excluded.sequence, state_json=excluded.state_json""",
                       (scope, version + 1, _encode(state)))
            return json.loads(_encode(result))

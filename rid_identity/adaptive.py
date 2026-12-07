"""Learned, context-sensitive self-maintenance for an authorized host agent.

The host defines observable requirements, supplies possible actions, and executes
approved actions. RID learns their effects; it does not control the host, invent
permissions, or override shutdown. The learned model is not a claim of sentience.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from math import isfinite
from uuid import uuid4

from ._types import EventConflictError, InvalidTransitionError, VersionConflictError
from ._validation import _number, _text

_WINDOW = 16
_SURPRISE = 0.35
_VARIABLE = 0.15
_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS rid_adaptive_events (
        identity_id TEXT NOT NULL, sequence INTEGER NOT NULL,
        event_id TEXT NOT NULL, decision_id TEXT,
        command_json TEXT NOT NULL, result_json TEXT NOT NULL,
        PRIMARY KEY (identity_id, sequence), UNIQUE (identity_id, event_id),
        UNIQUE (identity_id, decision_id),
        FOREIGN KEY (identity_id, decision_id)
            REFERENCES rid_adaptive_events(identity_id, event_id)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS rid_adaptive_heads (
        identity_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL, state_json TEXT NOT NULL,
        FOREIGN KEY (identity_id, sequence) REFERENCES rid_adaptive_events(identity_id, sequence)
    ) WITHOUT ROWID""",
)


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _key(value):
    return _text("identifier", value, identifier=True)


def _unit(value):
    if type(value) not in (int, float):
        raise ValueError("measurements and costs must be numbers in [0, 1]")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError("measurement out of range") from exc
    if not isfinite(value) or not 0 <= value <= 1:
        raise ValueError("measurements and costs must be finite numbers in [0, 1]")
    return value


def _signals(values, *, empty=False):
    if not isinstance(values, Mapping) or (not values and not empty):
        raise ValueError("expected a mapping of signal names to normalized measurements")
    return {_key(k): _unit(v) for k, v in values.items()}


def _actions(values):
    if not isinstance(values, Mapping) or not 1 <= len(values) <= 16:
        raise ValueError("supply between 1 and 16 allowed actions")
    result = {}
    for name, spec in values.items():
        if not isinstance(spec, Mapping) or set(spec) - {"cost", "requires"}:
            raise ValueError("an action accepts only cost and requires")
        result[_key(name)] = {"cost": _unit(spec.get("cost", 0)),
                              "requires": _signals(spec.get("requires", {}), empty=True)}
    return result


def _check(state, values, context=None):
    if not set(state["needs"]) <= set(values):
        raise ValueError("measure every configured requirement")
    if context is not None and sorted(values) != context["signals"]:
        raise ValueError("use the same signal names within a context")


def _mean(samples):
    return {k: sum(s[k] for s in samples) / len(samples) for k in samples[0]}


def _predict(samples, before):
    delta = _mean(samples)
    return {k: min(1.0, max(0.0, before[k] + delta[k])) for k in before}


def _spread(samples):
    mean = _mean(samples)
    return max(sum(abs(s[k] - mean[k]) for s in samples) / len(samples) for k in mean)


def _learn(state, context, action, before, after):
    _check(state, before)
    if set(before) != set(after):
        raise ValueError("before and after must measure the same signals")
    ctx = state["contexts"].setdefault(context, {"signals": sorted(before), "revision": 0, "actions": {}})
    _check(state, before, ctx)
    old = ctx["actions"].get(action)
    current = old is not None and old["revision"] == ctx["revision"]
    samples = old["samples"][:] if current else []
    error = max(abs(v - after[k]) for k, v in _predict(samples, before).items()) if samples else None
    streak = (old["streak"] + 1) if len(samples) >= 4 and error >= _SURPRISE else 0
    samples.append({k: after[k] - before[k] for k in before})
    changed = streak >= 2
    if changed:
        # A detected regime change invalidates other action forecasts in this context only.
        ctx["revision"] += 1
        samples, streak = samples[-2:], 0
    model = {"revision": ctx["revision"], "samples": samples[-_WINDOW:], "streak": streak,
             "last_error": error, "total": (old["total"] if old else 0) + 1}
    ctx["actions"][action] = model
    return {"context": context, "action": action, "revision": ctx["revision"],
            "changed": changed, "forecast_error": error, "samples": len(model["samples"]),
            "suspect": bool(streak), "stale_actions": sorted(k for k, m in ctx["actions"].items()
                                                            if m["revision"] != ctx["revision"])}


def _deficit(needs, values):
    return sum(max(0.0, floor - values[k]) for k, floor in needs.items())


def _plan(state, context, before, actions, horizon, explore):
    ctx = state["contexts"].get(context, {"signals": sorted(before), "revision": 0, "actions": {}})
    _check(state, before, ctx)
    if any(not set(spec["requires"]) <= set(before) for spec in actions.values()):
        raise ValueError("action preconditions must refer to observed signals")
    needs = state["needs"]
    current = {k: m for k, m in ctx["actions"].items() if m["revision"] == ctx["revision"]}
    feasible = lambda name, values: all(values[k] >= floor for k, floor in actions[name]["requires"].items())
    base = {"context": context, "before": before, "revision": ctx["revision"],
            "needs": needs, "action": None, "plan": [], "prediction": None, "subgoals": [],
            "diagnostics": [], "reason": "no learned feasible improvement"}
    def diagnostic_rank(name):
        model = current.get(name)
        return (not bool(model and model["streak"]), len(model["samples"]) if model else 0,
                -_spread(model["samples"]) if model else 0, name)

    diagnostics = sorted((name for name in actions if feasible(name, before) and
                          (name not in current or current[name]["streak"] or
                           len(current[name]["samples"]) < 4 or
                           _spread(current[name]["samples"]) >= _VARIABLE)), key=diagnostic_rank)
    base["diagnostics"] = diagnostics
    if explore and diagnostics:
        name = diagnostics[0]
        samples = current.get(name, {}).get("samples")
        return dict(base, action=name, plan=[name], prediction=_predict(samples, before) if samples else None,
                    reason="authorized diagnostic: insufficient or surprising evidence")
    # Exhaustive search through at most 16**3 bounded, host-permitted action sequences.
    best = (_deficit(needs, before), 0, ())
    best_steps = []

    def visit(values, path, steps, penalty):
        nonlocal best, best_steps
        if len(path) >= horizon:
            return
        for name in sorted(actions):
            model = current.get(name)
            if not model or model["streak"] or not feasible(name, values):
                continue
            samples = model["samples"]
            predicted = _predict(samples, values)
            extra = 0.05 * (actions[name]["cost"] + _spread(samples) + 1 / len(samples))
            new_path = path + (name,)
            new_steps = steps + [predicted]
            rank = (_deficit(needs, predicted) + penalty + extra, len(new_path), new_path)
            if rank < best:
                best, best_steps = rank, new_steps
            visit(predicted, new_path, new_steps, penalty + extra)

    visit(before, (), [], 0.0)
    path = list(best[2])
    if not path:
        return base
    goals = [{"signal": k, "minimum": floor, "for": name} for name in path[1:]
             for k, floor in actions[name]["requires"].items() if before[k] < floor]
    return dict(base, action=path[0], plan=path, prediction=best_steps[0],
                predicted_final=best_steps[-1], subgoals=goals,
                reason="learned contextual effects predict a smaller requirement deficit")


def _probe(state, command):
    control, perturbed = command["control"], command["perturbed"]
    _check(state, control)
    if set(control) != set(perturbed):
        raise ValueError("matched probes must measure the same signals")
    revision = state["contexts"].get(command["context"], {}).get("revision", 0)
    parts = state["probes"].setdefault(command["context"], {})
    part = parts.get(command["part"])
    if part is None or part["revision"] != revision:
        part = parts[command["part"]] = {"revision": revision, "samples": []}
    records = part["samples"]
    records.append({"loss": {k: control[k] - perturbed[k] for k in state["needs"]},
                    "reciprocal_loss": command["reciprocal_loss"]})
    del records[:-_WINDOW]
    return _dependency(command["context"], command["part"], part, revision)


def _dependency(context, name, part, revision):
    records = part["samples"]
    loss = _mean([r["loss"] for r in records])
    reverse = [r["reciprocal_loss"] for r in records if r["reciprocal_loss"] is not None]
    support = len(records) >= 3 and max(loss.values()) >= 0.2
    reciprocal = support and len(reverse) >= 3 and sum(reverse) / len(reverse) >= 0.2
    status = "reciprocal" if reciprocal else "support" if support else "unresolved"
    return {"context": context, "part": name, "trials": len(records),
            "mean_loss": loss, "reciprocal_trials": len(reverse), "revision": part["revision"],
            "status": status if part["revision"] == revision else "stale"}



class AdaptiveSelf:
    """A learned self within an Identity namespace, separate from its optional legacy persona.

    All writes are transactional and retryable by event_id. Returned records are detached
    JSON data. No action is executed by this class. The host must enforce permissions,
    calibration, resource limits, and shutdown. Context labels are supplied by the host.
    """

    def __init__(self, store):
        self._store = store
        with store._transaction(write=True):
            for statement in _SCHEMA:
                store._db.execute(statement)

    def snapshot(self):
        """Return the current learned state, or None before configuration."""
        with self._store._lock:
            row = self._store._db.execute("SELECT state_json FROM rid_adaptive_heads WHERE identity_id = ?",
                                          (self._store.identity_id,)).fetchone()
            return json.loads(row[0]) if row else None

    def assess(self, context):
        """Summarize learned effects, evidence gaps and dependencies without writing an event."""
        context = _key(context)
        state = self.snapshot()
        if state is None:
            raise InvalidTransitionError("configure adaptive requirements first")
        ctx = state["contexts"].get(context, {"revision": 0, "actions": {}})
        models = {}
        for name, model in ctx["actions"].items():
            status = ("stale" if model["revision"] != ctx["revision"] else
                      "suspect" if model["streak"] else
                      "limited" if len(model["samples"]) < 4 else
                      "variable" if _spread(model["samples"]) >= _VARIABLE else "learned")
            models[name] = {"status": status, "mean_delta": _mean(model["samples"]),
                            "spread": _spread(model["samples"]), "samples": len(model["samples"]),
                            "total": model["total"], "last_error": model["last_error"]}
        return {"self_id": state["self_id"], "version": state["version"], "context": context,
                "needs": state["needs"], "revision": ctx["revision"], "actions": models,
                "dependencies": {name: _dependency(context, name, part, ctx["revision"])
                                 for name, part in state["probes"].get(context, {}).items()}}

    def configure(self, needs, *, event_id=None, expected_version=None):
        """Declare measured operating requirements, without personality or preference weights."""
        return self._apply({"op": "configure", "needs": _signals(needs)}, event_id, expected_version)

    def learn(self, context, action, before, after, *, event_id=None, expected_version=None):
        """Record an observed action and transition, without requiring a prior RID decision."""
        return self._apply({"op": "learn", "context": _key(context), "action": _key(action),
                            "before": _signals(before), "after": _signals(after)}, event_id, expected_version)

    def choose(self, context, before, actions, *, horizon=1, explore=False, event_id=None, expected_version=None):
        """Recommend an allowed action (or None); exploration requires explicit opt-in."""
        if type(explore) is not bool:
            raise ValueError("explore must be a boolean")
        return self._apply({"op": "choose", "context": _key(context), "before": _signals(before),
                            "actions": _actions(actions), "horizon": _number("horizon", horizon, 1, 3),
                            "explore": explore}, event_id, expected_version)

    def reflect(self, decision_id, after, *, event_id=None, expected_version=None):
        """Report the observed result of an executed recommendation once."""
        return self._apply({"op": "reflect", "decision_id": _key(decision_id), "after": _signals(after)},
                           event_id, expected_version)

    def probe(self, context, part, control, perturbed, *, reciprocal=None, event_id=None, expected_version=None):
        """Record a matched intervention. Reciprocal is (part activity with/without self activity)."""
        if reciprocal is not None:
            if not isinstance(reciprocal, (list, tuple)) or len(reciprocal) != 2:
                raise ValueError("reciprocal must contain two normalized measurements")
            reciprocal = _unit(reciprocal[0]) - _unit(reciprocal[1])
        return self._apply({"op": "probe", "context": _key(context), "part": _key(part),
                            "control": _signals(control), "perturbed": _signals(perturbed),
                            "reciprocal_loss": reciprocal}, event_id, expected_version)

    def history(self, *, after=0, limit=100):
        _number("after", after, 0)
        _number("limit", limit, 1, 1000)
        with self._store._lock:
            rows = self._store._db.execute("""SELECT sequence, command_json, result_json FROM rid_adaptive_events
                WHERE identity_id = ? AND sequence > ? ORDER BY sequence LIMIT ?""",
                (self._store.identity_id, after, limit)).fetchall()
        return [{"sequence": seq, "command": json.loads(cmd), "result": json.loads(result)}
                for seq, cmd, result in rows]

    def _apply(self, command, event_id, expected_version):
        event_id = uuid4().hex if event_id is None else _key(event_id)
        if expected_version is not None:
            _number("expected_version", expected_version, 0)
        command = dict(command, event_id=event_id, expected_version=expected_version)
        encoded = _encode(command)
        scope = self._store.identity_id
        db = self._store._db
        with self._store._transaction(write=True):
            existing = db.execute("SELECT command_json, result_json FROM rid_adaptive_events WHERE identity_id = ? AND event_id = ?",
                                  (scope, event_id)).fetchone()
            if existing:
                if existing[0] != encoded:
                    raise EventConflictError(f"adaptive event {event_id!r} has a different command")
                return json.loads(existing[1])
            state = self.snapshot()
            version = state["version"] if state else 0
            if expected_version is not None and expected_version != version:
                raise VersionConflictError(f"expected adaptive version {expected_version}, found {version}")
            op = command["op"]
            decision_id = None
            if op == "configure":
                if state is not None:
                    raise InvalidTransitionError("adaptive requirements already configured")
                state = {"identity_id": scope, "self_id": uuid4().hex, "needs": command["needs"],
                         "contexts": {}, "probes": {}}
                result = {"needs": state["needs"]}
            elif state is None:
                raise InvalidTransitionError("configure adaptive requirements first")
            elif op == "learn":
                result = _learn(state, command["context"], command["action"], command["before"], command["after"])
            elif op == "choose":
                result = _plan(state, command["context"], command["before"], command["actions"],
                               command["horizon"], command["explore"])
            elif op == "probe":
                result = _probe(state, command)
            else:
                decision_id = command["decision_id"]
                row = db.execute("SELECT command_json, result_json FROM rid_adaptive_events WHERE identity_id = ? AND event_id = ?",
                                 (scope, decision_id)).fetchone()
                if not row or json.loads(row[0])["op"] != "choose":
                    raise InvalidTransitionError("unknown adaptive decision")
                choice = json.loads(row[1])
                if choice["action"] is None:
                    raise InvalidTransitionError("cannot reflect on an abstention")
                if db.execute("SELECT 1 FROM rid_adaptive_events WHERE identity_id = ? AND decision_id = ?",
                              (scope, decision_id)).fetchone():
                    raise InvalidTransitionError("decision already reflected")
                revision = state["contexts"].get(choice["context"], {}).get("revision", 0)
                if revision != choice["revision"]:
                    raise VersionConflictError("decision belongs to an earlier context revision")
                result = _learn(state, choice["context"], choice["action"], choice["before"], command["after"])
                forecast = choice["prediction"]
                result.update(decision_id=decision_id, decision_error=None if forecast is None else
                              max(abs(v - command["after"][k]) for k, v in forecast.items()))
            state["version"] = version + 1
            result.update(event_id=event_id, version=state["version"], self_id=state["self_id"])
            db.execute("INSERT INTO rid_adaptive_events VALUES (?, ?, ?, ?, ?, ?)",
                       (scope, state["version"], event_id, decision_id, encoded, _encode(result)))
            db.execute("""INSERT INTO rid_adaptive_heads VALUES (?, ?, ?) ON CONFLICT (identity_id)
                DO UPDATE SET sequence=excluded.sequence, state_json=excluded.state_json""",
                       (scope, state["version"], _encode(state)))
            return json.loads(_encode(result))

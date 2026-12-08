"""Substrate-neutral, finite relational experiments; no persona or self axiom."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from itertools import permutations, product
import json
import math
import sqlite3
from uuid import uuid4


def _label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("labels must be nonempty strings")
    return value


def _mapping(value):
    if not isinstance(value, Mapping) or not value:
        raise ValueError("expected a nonempty mapping of string labels")
    return {_label(k): _label(v) for k, v in value.items()}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


class Engine:
    """Persistent experimental ledger. A namespace is storage scope, not a self.

    The host supplies actual measurements and admissible interventions. Reads never
    create evidence. All analysis is conditional on the supplied representation.
    """

    def __init__(self, path=":memory:", namespace="default"):
        self.namespace = _label(namespace)
        self._db = sqlite3.connect(path, timeout=10)
        try:
            with self._db:
                self._db.execute("""CREATE TABLE IF NOT EXISTS rid_relational_events (
                    sequence INTEGER PRIMARY KEY, namespace TEXT NOT NULL,
                    event_id TEXT NOT NULL, payload TEXT NOT NULL,
                    UNIQUE(namespace, event_id))""")
        except BaseException:
            self._db.close()
            raise

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _append(self, payload, event_id):
        event_id = uuid4().hex if event_id is None else _label(event_id)
        encoded = _json(payload)
        with self._db:
            self._db.execute("""INSERT INTO rid_relational_events(namespace,event_id,payload)
                VALUES(?,?,?) ON CONFLICT(namespace,event_id) DO NOTHING""",
                (self.namespace, event_id, encoded))
            seq, previous = self._db.execute("""SELECT sequence,payload FROM rid_relational_events
                WHERE namespace=? AND event_id=?""", (self.namespace, event_id)).fetchone()
            if previous != encoded:
                raise ValueError("event_id already used for different evidence")
        return {"sequence": seq, "event_id": event_id, **json.loads(previous)}

    def history(self):
        """Detached records, ordered by insertion; sequence numbers may have gaps."""
        rows = self._db.execute("""SELECT sequence,event_id,payload FROM rid_relational_events
            WHERE namespace=? ORDER BY sequence""", (self.namespace,)).fetchall()
        return [{"sequence": seq, "event_id": eid, **json.loads(p)} for seq, eid, p in rows]

    def observe(self, query, outcome, *, event_id=None):
        """Record an observed symbolic operation, including contradictory evidence."""
        return self._append({"kind": "observation", "query": _label(query),
                             "outcome": _label(outcome)}, event_id)

    def probe(self, context, target, before, intervened, control_after, perturbed_after,
              *, event_id=None):
        """Record matched single-variable interventions, not mere correlations.

        All four state maps must use the same coordinates. The caller is responsible
        for matching trials, actual intervention execution and measurement validity.
        """
        states = [_mapping(s) for s in (before, intervened, control_after, perturbed_after)]
        target = _label(target)
        if any(s.keys() != states[0].keys() for s in states):
            raise ValueError("all state maps must contain the same variables")
        if target not in states[0] or {k for k in states[0] if states[0][k] != states[1][k]} != {target}:
            raise ValueError("the intervention must change exactly the declared target")
        return self._append(dict(kind="probe", context=_label(context), target=target,
            before=states[0], intervened=states[1], control_after=states[2],
            perturbed_after=states[3]), event_id)

    def audit(self, models):
        """Check competing finite deterministic interpretations against evidence.

        Missing predictions are unknown, never false. Models and query names are
        supplied by the caller; consistency does not prove a model is true.
        """
        if not isinstance(models, Mapping) or not models:
            raise ValueError("supply a nonempty model family")
        models = {_label(name): _mapping(table) for name, table in models.items()}
        observations = [e for e in self.history() if e["kind"] == "observation"]
        rejected, live, missing = {}, [], {}
        for name, table in sorted(models.items()):
            failures = [e["event_id"] for e in observations
                        if e["query"] in table and table[e["query"]] != e["outcome"]]
            if failures:
                rejected[name] = failures
            else:
                live.append(name)
                missing[name] = sorted({e["query"] for e in observations if e["query"] not in table})
        observed = {}
        for e in observations:
            observed.setdefault(e["query"], set()).add(e["outcome"])
        queries = sorted(set().union(*(table.keys() for table in models.values())))
        predictions, diagnostics = {}, []
        for q in queries:
            buckets = {}
            for name in live:
                if q in models[name]:
                    buckets.setdefault(models[name][q], []).append(name)
            unknown = [name for name in live if q not in models[name]]
            predictions[q] = {"outcomes": dict(sorted(buckets.items())), "unknown": unknown,
                              "agreed": next(iter(buckets)) if not unknown and len(buckets) == 1 else None}
            if q not in observed and not unknown and len(buckets) > 1:
                diagnostics.append((max(map(len, buckets.values())), q))
        best = min((n for n, _ in diagnostics), default=None)
        return {"compatible": live, "rejected": rejected, "uncovered_evidence": missing,
                "inconsistent_queries": sorted(q for q, values in observed.items() if len(values) > 1),
                "predictions": predictions,
                "diagnostics": sorted(q for n, q in diagnostics if n == best)}

    def causal_report(self, context, *, min_trials=2, min_fraction=1.0):
        """Find candidate reciprocal groups in the measured response graph.

        Thresholds are descriptive, not statistical tests. Missing evidence remains
        unknown. A strongly connected group is NOT a demonstrated individual.
        """
        context = _label(context)
        if type(min_trials) is not int or min_trials < 1:
            raise ValueError("min_trials must be a positive integer")
        if (type(min_fraction) not in (int, float) or not math.isfinite(min_fraction)
                or not 0 < min_fraction <= 1):
            raise ValueError("min_fraction must lie in (0,1]")
        trials = [e for e in self.history() if e["kind"] == "probe" and e["context"] == context]
        nodes = sorted({k for e in trials for k in e["before"]})
        totals, effects = Counter(), Counter()
        for e in trials:
            for dest in e["control_after"]:
                pair = e["target"], dest
                totals[pair] += 1
                effects[pair] += e["control_after"][dest] != e["perturbed_after"][dest]
        graph = {node: set() for node in nodes}
        coverage = []
        for source, dest in product(nodes, repeat=2):
            n, k = totals[source, dest], effects[source, dest]
            status = "untested" if n == 0 else "insufficient" if n < min_trials else (
                "response" if k / n >= min_fraction else "below_threshold")
            if status == "response":
                graph[source].add(dest)
            coverage.append(dict(source=source, destination=dest, trials=n, changes=k, status=status))
        reach = {}
        for node in nodes:
            seen, stack = {node}, [node]
            while stack:
                for other in graph[stack.pop()] - seen:
                    seen.add(other)
                    stack.append(other)
            reach[node] = seen
        groups, remaining = [], set(nodes)
        while remaining:
            first = min(remaining)
            group = {n for n in reach[first] if first in reach[n]}
            remaining -= group
            if len(group) > 1:
                boundary = [r for r in coverage if (r["source"] in group) != (r["destination"] in group)]
                groups.append({"members": sorted(group), "boundary": boundary})
        return {"variables": nodes, "coverage": coverage, "reciprocal_candidates": groups,
                "identity": "not_determined", "min_trials": min_trials, "min_fraction": min_fraction}


def operation_roles(operation):
    """Exact structural roles in a supplied finite binary operation (up to 7 symbols).

    Automorphism orbits respect all entries, not just labels or frequencies. Unique
    roles are structural distinctions, not a claim about intrinsic semantics.
    """
    if not isinstance(operation, Mapping) or not 1 <= len(operation) <= 7:
        raise ValueError("supply a complete operation with 1 to 7 symbols")
    op = {_label(k): _mapping(row) for k, row in operation.items()}
    symbols = sorted(op)
    universe = set(symbols)
    if any(row.keys() != universe or not set(row.values()) <= universe for row in op.values()):
        raise ValueError("operation must be total and closed on its symbols")
    identities = [x for x in symbols if all(op[x][y] == op[y][x] == y for y in symbols)]
    associative = all(op[op[a][b]][c] == op[a][op[b][c]] for a,b,c in product(symbols, repeat=3))
    orbits = {x: set() for x in symbols}
    automorphisms = 0
    for perm in permutations(symbols):
        p = dict(zip(symbols, perm))
        if all(p[op[a][b]] == op[p[a]][p[b]] for a,b in product(symbols, repeat=2)):
            automorphisms += 1
            for x in symbols:
                orbits[x].add(p[x])
    classes = sorted({tuple(sorted(orbit)) for orbit in orbits.values()})
    return {"associative": associative, "identity_elements": identities,
            "automorphism_count": automorphisms, "orbits": [list(c) for c in classes],
            "unique_roles": [c[0] for c in classes if len(c) == 1]}


def reflexive_predictions(response):
    """Classify point predictions when publication can affect the outcome.

    The host supplies a total deterministic map prediction -> resulting outcome.
    No claim is made about private forecasts, randomisation or consciousness.
    """
    table = _mapping(response)
    if not set(table.values()) <= table.keys():
        raise ValueError("response must be closed on the prediction alphabet")
    fixed = sorted(q for q, result in table.items() if q == result)
    return {"fixed_points": fixed, "status": "impossible" if not fixed else (
        "unique" if len(fixed) == 1 else "ambiguous")}

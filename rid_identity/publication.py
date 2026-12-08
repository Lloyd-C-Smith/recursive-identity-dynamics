"""Interventional audit of predictions that can change their own outcomes."""
from dataclasses import dataclass
from .memory import _labels


@dataclass(frozen=True)
class PublicationRow:
    context: str
    observed: tuple
    certified: tuple
    possible: tuple
    count_bounds: tuple
    status: str
    influence: str


@dataclass(frozen=True)
class PublicationAudit:
    alphabet: tuple
    rows: tuple
    observations: tuple
    spent: int = 0


def audit_publication(contexts, alphabet, observations):
    """Exact partial response-table audit, under stationary deterministic resets.

    Each observation is (context, issued prediction, measured outcome). The host
    must independently control the issued prediction and hold context fixed.
    Unmeasured cells are unrestricted. Contradictions invalidate this model.
    Influence is conditional on the supplied interface, not a self/world boundary.
    """
    contexts, alphabet = _labels(contexts), _labels(alphabet)
    if len(alphabet) < 2:
        raise ValueError('at least two prediction symbols required')
    seen = {}
    for c, q, y in observations:
        if c not in contexts or q not in alphabet or y not in alphabet:
            raise ValueError('observation outside declared context or alphabet')
        if (c, q) in seen and seen[c, q] != y:
            raise ValueError('contradictory response evidence')
        seen[c, q] = y
    rows = []
    for c in contexts:
        observed = tuple((q, seen[c, q]) for q in alphabet if (c, q) in seen)
        table = dict(observed)
        certified = tuple(q for q in alphabet if q in table and table[q] == q)
        possible = tuple(q for q in alphabet if q not in table or table[q] == q)
        lo, hi = len(certified), len(possible)
        status = ('impossible' if hi == 0 else 'unique' if lo == hi == 1 else
                  'multiple' if lo >= 2 else 'undetermined')
        influence = ('present' if len(set(table.values())) > 1 else
                     'absent' if len(table) == len(alphabet) else 'unknown')
        rows.append(PublicationRow(c, observed, certified, possible, (lo, hi), status, influence))
    return PublicationAudit(alphabet, tuple(rows), tuple((c,q,y) for (c,q),y in sorted(seen.items())))


def investigate_publication(contexts, alphabet, measure, *, budget, seed=(), objective='audit'):
    """Issue bounded probes; never guess an unverified fixed point.

    'audit' fills the response table; 'publish' stops probing each context when
    one correct public point prediction is certified or none is possible.
    Each call counts as one experiment. The callback enforces permission and
    reproducible context resets. This function does not execute final forecasts.
    """
    if type(budget) is not int or budget < 0 or not callable(measure):
        raise ValueError('invalid budget or measurement callback')
    if objective not in ('audit', 'publish'):
        raise ValueError('unknown objective')
    report = audit_publication(contexts, alphabet, seed)
    contexts = tuple(row.context for row in report.rows)
    alphabet = report.alphabet
    observations = list(report.observations)
    spent = 0
    for _ in range(budget):
        choice = None
        for row in report.rows:
            if objective == 'publish' and (row.certified or not row.possible):
                continue
            tested = dict(row.observed)
            missing = [q for q in alphabet if q not in tested]
            if missing:
                choice = (row.context, missing[0])
                break
        if choice is None:
            break
        c, q = choice
        observations.append((c,q,measure(c,q)))
        spent += 1
        report = audit_publication(contexts, alphabet, observations)
    return PublicationAudit(report.alphabet, report.rows, report.observations, spent)

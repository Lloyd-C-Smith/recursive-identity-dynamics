"""Bounded active model revision; no persona, self-token or consciousness verdict."""
from dataclasses import dataclass
from itertools import product

from .memory import MemoryLimit, discover_memory, _labels, _word


@dataclass(frozen=True)
class RevisionStep:
    word: tuple
    reason: str
    possible_before: tuple
    observed: str
    contradicted: bool
    states_before: int
    states_after: int | None
    models_after: int


@dataclass(frozen=True)
class RevisionRun:
    model: object
    observations: tuple
    steps: tuple
    status: str
    spent: int


def learn_reset(actions, outputs, measure, *, budget, max_depth=6, max_queries=4096,
                max_states=4, max_tables=200000, max_models=4096,
                seed=(), policy='active'):
    """Actively learn from reset queries, then challenge even unanimous models.

    Budget counts callback invocations, including reset. Seed evidence is free;
    search bounds are per fit. Callback must implement an authorized experiment.
    Query depth bounds the experiment menu, not the inferred machine's behavior.
    No claim of convergence beyond the finite menu or minimum-model family.
    """
    actions, outputs = _labels(actions), _labels(outputs)
    if type(budget) is not int or budget < 0:
        raise ValueError('budget must be a nonnegative integer')
    if (type(max_depth) is not int or not 0 <= max_depth <= 64
            or type(max_queries) is not int or max_queries < 1
            or sum(len(actions)**i for i in range(max_depth+1)) > max_queries):
        raise MemoryLimit('query menu exceeds budget')
    if any(type(v) is not int or v < 1 for v in (max_states, max_tables, max_models)):
        raise ValueError('positive integer model limits required')
    if max_states > 6 or len(actions) > 5 or len(outputs) > 8:
        raise MemoryLimit('at most six states, five actions and eight outputs')
    if policy not in ('active', 'coverage') or not callable(measure):
        raise ValueError('invalid policy or measurement callback')
    menu = tuple(w for n in range(max_depth+1) for w in product(actions, repeat=n))
    seen = {}
    for word, output in seed:
        word = _word(word, actions)
        if output not in outputs or (word in seen and seen[word] != output):
            raise ValueError('invalid or contradictory seed evidence')
        seen[word] = output
    opts = dict(max_states=max_states, max_tables=max_tables, max_models=max_models)
    def fit():
        return discover_memory(actions, outputs, seen.items(), **opts) if seen else None
    steps = []
    try:
        model = fit()
    except MemoryLimit:
        return RevisionRun(None, tuple(seen.items()), (), 'search_limit', 0)
    except ValueError:
        return RevisionRun(None, tuple(seen.items()), (), 'model_rejected', 0)
    for _ in range(budget):
        untested = [w for w in menu if w not in seen]
        if not untested:
            break
        choice, reason = untested[0], 'coverage'
        if policy == 'active' and model is not None and max_depth:
            diagnostic = model.diagnostic(max_depth=max_depth, max_queries=max_queries)
            if diagnostic is not None:
                choice, reason = diagnostic['word'], 'discriminate'
        before = model.possible_outputs(choice) if model else outputs
        prior_states = model.minimum_states if model else 0
        value = measure(choice)
        if value not in outputs:
            raise ValueError('measurement outside output alphabet')
        seen[choice] = value
        status = None
        try:
            model = fit()
        except MemoryLimit:
            model, status = None, 'search_limit'
        except ValueError:
            model, status = None, 'model_rejected'
        steps.append(RevisionStep(choice, reason, before, value, value not in before,
                                  prior_states, model.minimum_states if model else None,
                                  len(model.models) if model else 0))
        if status:
            return RevisionRun(model, tuple(seen.items()), tuple(steps), status, len(steps))
    status = 'menu_exhausted' if all(w in seen for w in menu) else 'budget_exhausted'
    return RevisionRun(model, tuple(seen.items()), tuple(steps), status, len(steps))


@dataclass(frozen=True)
class Diagnosis:
    compatible: tuple
    observations: tuple
    status: str


def diagnose(models, queries, measure, *, budget):
    """Exact active discrimination of supplied total deterministic response tables.

    Hypothesis names have no special role. Only the declared queries may be
    issued. Equal response signatures remain indistinguishable. Measurement
    calls have unit cost; the callback implements the permitted experiment.
    """
    if type(budget) is not int or budget < 0 or not callable(measure):
        raise ValueError('invalid budget or measurement callback')
    queries = _labels(queries)
    if not isinstance(models, dict) or not models:
        raise ValueError('nonempty model family required')
    names = _labels(models)
    if any(not isinstance(models[n], dict) or any(q not in models[n] for q in queries)
           or any(not isinstance(models[n][q], str) or not models[n][q].strip() for q in queries)
           for n in names):
        raise ValueError('models must predict every allowed query')
    live, remaining, observed = names, set(queries), []
    for _ in range(budget):
        choices = []
        for q in remaining:
            counts = {}
            for n in live:
                value = models[n][q]
                counts[value] = counts.get(value, 0) + 1
            if len(counts) > 1:
                choices.append((max(counts.values()), q))
        if not choices:
            break
        _, q = min(choices)
        result = measure(q)
        if not isinstance(result, str) or not result.strip():
            raise ValueError('invalid measurement')
        observed.append((q, result))
        remaining.remove(q)
        live = tuple(n for n in live if models[n][q] == result)
        if not live:
            break
    if not live:
        status = 'rejected'
    elif len(live) == 1:
        status = 'unique_in_family'
    elif all(len({models[n][q] for n in live}) <= 1 for q in remaining):
        status = 'indistinguishable_in_menu'
    else:
        status = 'budget_exhausted'
    return Diagnosis(tuple(live), tuple(observed), status)

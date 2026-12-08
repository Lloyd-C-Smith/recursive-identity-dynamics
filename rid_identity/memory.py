"""Bounded inference of latent predictive states from reset histories."""
from dataclasses import dataclass
from itertools import product


class MemoryLimit(ValueError):
    """A declared exact-search budget was exhausted."""


def _labels(values):
    if isinstance(values, str):
        raise ValueError('supply a collection of labels')
    values = tuple(values)
    if not values or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError('nonempty string labels required')
    if len(set(values)) != len(values):
        raise ValueError('duplicate labels')
    return tuple(sorted(values))


def _word(word, actions):
    if isinstance(word, str):
        raise ValueError('word must be a sequence of action labels')
    word = tuple(word)
    if any(a not in actions for a in word):
        raise ValueError('unknown action')
    return word


def _canonical(flat, n, k):
    # Reachable machines, numbered in breadth-first order from reset state 0.
    reached = 1
    for s in range(n):
        if s >= reached:
            return False
        for t in flat[s*k:(s+1)*k]:
            if t > reached:
                return False
            if t == reached:
                reached += 1
    return reached == n


def _end(flat, k, word):
    s = 0
    for a in word:
        s = flat[s*k+a]
    return s


def _witness(observed):
    # Same reported output; same continuation; different resulting outputs.
    seen = {}
    for end in sorted(observed, key=lambda w: (len(w), w)):
        for i in range(len(end)):
            prefix, suffix = end[:i], end[i:]
            if prefix not in observed:
                continue
            key = observed[prefix], suffix
            if key in seen:
                other, output = seen[key]
                if output != observed[end]:
                    return other, prefix, suffix
            else:
                seen[key] = prefix, observed[end]
    return None


@dataclass(frozen=True)
class PredictiveMachine:
    transitions: tuple
    outputs: tuple


@dataclass(frozen=True)
class MemoryDiscovery:
    actions: tuple
    output_alphabet: tuple
    minimum_states: int
    models: tuple
    observed: tuple
    witness: tuple | None
    tables_examined: int

    def possible_outputs(self, word):
        word = tuple(self.actions.index(a) for a in _word(word, self.actions))
        return tuple(sorted({m.outputs[_end(m.transitions, len(self.actions), word)]
                             for m in self.models}))

    def validate(self, observations):
        exact = ambiguous = 0
        failures = []
        for word, output in observations:
            word = _word(word, self.actions)
            if output not in self.output_alphabet:
                raise ValueError('unknown output')
            possible = self.possible_outputs(word)
            if output not in possible:
                failures.append((word, output, possible))
            elif len(possible) == 1:
                exact += 1
            else:
                ambiguous += 1
        return dict(exact=exact, ambiguous=ambiguous, failures=tuple(failures))

    def grammar(self, *, max_classes=1024):
        """Derive a grammar over the unique minimum-size predictive model, if any."""
        if len(self.models) != 1:
            raise ValueError('cannot select a grammar from ambiguous predictive models')
        from .grammar import discover_grammar
        model = self.models[0]
        states = tuple(str(i) for i in range(self.minimum_states))
        k = len(self.actions)
        evidence = [(s, (a,), states[model.transitions[i*k+j]])
                    for i,s in enumerate(states) for j,a in enumerate(self.actions)]
        return discover_grammar(states, self.actions, evidence, max_classes=max_classes)

    def diagnostic(self, *, max_depth=6, max_queries=4096):
        """Shortest best one-step minimax query among minimum-state models."""
        if any(type(v) is not int or v < 1 for v in (max_depth, max_queries)):
            raise ValueError('positive integer search limits required')
        k = len(self.actions)
        if max_depth > 64 or sum(k**i for i in range(max_depth+1)) > max_queries:
            raise MemoryLimit('diagnostic query budget exceeded')
        seen = dict(self.observed)
        best = None
        for depth in range(max_depth+1):
            for word in product(self.actions, repeat=depth):
                if word in seen:
                    continue
                ids = tuple(self.actions.index(a) for a in word)
                counts = {}
                for m in self.models:
                    value = m.outputs[_end(m.transitions, k, ids)]
                    counts[value] = counts.get(value, 0) + 1
                if len(counts) < 2:
                    continue
                score = (max(counts.values()), depth, word)
                if best is None or score < best[0]:
                    best = (score, dict(word=word, outcomes=tuple(sorted(counts)),
                                        worst_remaining=max(counts.values())))
        return None if best is None else best[1]


def discover_memory(actions, outputs, observations, *, max_states=4,
                    max_tables=200000, max_models=4096):
    """Find all smallest reachable deterministic Moore machines fitting evidence.

    Each observation is (action_word, final_output) from the same reset condition.
    State count, transition tables and output assignments are inferred; the action
    and output alphabets, reset, determinism and stationarity are supplied.
    """
    actions, outputs = _labels(actions), _labels(outputs)
    if any(type(v) is not int or v < 1 for v in (max_states, max_tables, max_models)):
        raise ValueError('positive integer search limits required')
    if max_states > 6 or len(actions) > 5 or len(outputs) > 8:
        raise MemoryLimit('at most six states, five actions and eight outputs')
    observed = {}
    for word, output in observations:
        word = _word(word, actions)
        if output not in outputs:
            raise ValueError('unknown output')
        if word in observed and observed[word] != output:
            raise ValueError('contradictory observations from reset')
        observed[word] = output
    if not observed:
        raise ValueError('at least one observation required')
    k = len(actions)
    evidence = [(tuple(actions.index(a) for a in w), o)
                for w,o in sorted(observed.items(), key=lambda p:(len(p[0]),p[0]))]
    examined = 0
    for n in range(1, max_states+1):
        raw = n**(n*k)
        if examined + raw > max_tables:
            raise MemoryLimit('transition table budget exceeded')
        models = []
        for flat in product(range(n), repeat=n*k):
            examined += 1
            if not _canonical(flat, n, k):
                continue
            assigned = [None]*n
            for word, output in evidence:
                s = _end(flat, k, word)
                if assigned[s] is not None and assigned[s] != output:
                    break
                assigned[s] = output
            else:
                missing = [i for i,o in enumerate(assigned) if o is None]
                if len(models) + len(outputs)**len(missing) > max_models:
                    raise MemoryLimit('compatible model budget exceeded')
                for fill in product(outputs, repeat=len(missing)):
                    out = assigned.copy()
                    for s,o in zip(missing, fill):
                        out[s] = o
                    models.append(PredictiveMachine(flat, tuple(out)))
        if models:
            return MemoryDiscovery(actions, outputs, n, tuple(models),
                                   tuple(sorted(observed.items())), _witness(observed), examined)
    raise ValueError('no deterministic reset machine within state bound')

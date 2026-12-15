"""Bounded discovery of compositional equivalences in finite transition systems."""
from collections import deque
from dataclasses import dataclass
from itertools import product


class GrammarLimit(ValueError):
    """The supplied model or transformation budget would be exceeded."""


def _labels(values):
    values = tuple(values)
    if not values or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError('expected nonempty string labels')
    if len(set(values)) != len(values):
        raise ValueError('duplicate labels')
    return tuple(sorted(values))


def _word(word, actions):
    if isinstance(word, str):
        raise ValueError('word must be a sequence of action labels, not a string')
    word = tuple(word)
    if any(a not in actions for a in word):
        raise ValueError('unknown action')
    return word


def _apply(table, word, start):
    for a in word:
        start = table[a][start]
    return start


@dataclass(frozen=True)
class Grammar:
    """Canonical words in the joint transition monoid of all compatible models."""
    states: tuple
    actions: tuple
    model_count: int
    words: tuple
    transitions: tuple
    outcomes: tuple
    rules: tuple

    def normal_index(self, word):
        i = 0
        for a in _word(word, self.actions):
            i = self.transitions[i][self.actions.index(a)]
        return i

    def normal_form(self, word):
        return self.words[self.normal_index(word)]

    def possible_outcomes(self, start, word):
        return self.outcomes[self.normal_index(word)][self.states.index(start)]

    def validate(self, observations):
        """Independent checks; ambiguous predictions are not counted as correct."""
        exact = ambiguous = 0
        failures = []
        for start, word, end in observations:
            word = _word(word, self.actions)
            if end not in self.states:
                raise ValueError('unknown outcome state')
            possible = self.possible_outcomes(start, word)
            if end not in possible:
                failures.append((start, word, end, possible))
            elif len(possible) == 1:
                exact += 1
            else:
                ambiguous += 1
        return dict(exact=exact, ambiguous=ambiguous, failures=tuple(failures))


def discover_grammar(states, actions, observations, *, max_models=4096, max_classes=1024):
    """Infer word equivalences, conditional on total stationary deterministic actions.

    Observations are (start, tuple_of_actions, end). The state/action alphabet is
    supplied; no rewrite equations or candidate transition tables are supplied.
    All completions of the observed single-step transitions are enumerated and
    filtered by multi-step observations. Limits fail closed, not approximately.
    """
    states, actions = _labels(states), _labels(actions)
    if any(type(v) is not int or v < 1 for v in (max_models, max_classes)):
        raise ValueError('positive integer budgets required')
    n, k = len(states), len(actions)
    if n > 7 or k > 5:
        raise GrammarLimit('at most seven states and five actions')
    evidence, fixed = [], {}
    for start, word, end in observations:
        s, t = states.index(start), states.index(end)
        w = tuple(actions.index(a) for a in _word(word, actions))
        if not w and s != t:
            raise ValueError('inconsistent evidence')
        if len(w) == 1:
            key = (w[0], s)
            if key in fixed and fixed[key] != t:
                raise ValueError('inconsistent evidence')
            fixed[key] = t
        evidence.append((s, w, t))
    missing = [(a, s) for a in range(k) for s in range(n) if (a, s) not in fixed]
    if n ** len(missing) > max_models:
        raise GrammarLimit('transition completion budget exceeded')
    models = []
    for fill in product(range(n), repeat=len(missing)):
        cells = dict(fixed)
        cells.update(zip(missing, fill))
        table = tuple(tuple(cells[a, s] for s in range(n)) for a in range(k))
        if all(_apply(table, w, s) == t for s, w, t in evidence):
            models.append(table)
    if not models:
        raise ValueError('no stationary deterministic model matches evidence')
    # Disjoint union: equality on every start state of every compatible model.
    generators = [tuple(i*n + model[a][s] for i, model in enumerate(models)
                        for s in range(n)) for a in range(k)]
    identity = tuple(range(n * len(models)))
    signatures, words, indices = [identity], [()], {identity: 0}
    rows, rules = [], []
    queue = deque([0])
    while queue:
        i = queue.popleft()
        row = []
        for a, generator in zip(actions, generators):
            signature = tuple(generator[x] for x in signatures[i])
            word = words[i] + (a,)
            if signature not in indices:
                if len(signatures) >= max_classes:
                    raise GrammarLimit('transformation class budget exceeded')
                indices[signature] = len(signatures)
                signatures.append(signature)
                words.append(word)
                queue.append(indices[signature])
            j = indices[signature]
            row.append(j)
            if word != words[j]:
                rules.append((word, words[j]))
        rows.append(tuple(row))
    outcomes = tuple(tuple(tuple(states[t] for t in sorted({sig[i*n+s] % n
                      for i in range(len(models))})) for s in range(n)) for sig in signatures)
    return Grammar(states, actions, len(models), tuple(words), tuple(rows), outcomes, tuple(rules))

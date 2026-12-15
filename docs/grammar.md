# Bounded symbolic grammar discovery

The grammar engine finds sequences of actions with equivalent effects across all compatible transition tables. It assumes finite state and action alphabets, fully observed states and total, stationary, deterministic transitions. The observations constrain which rewrite rules hold.

```python
from rid_identity.grammar import discover_grammar

states = tuple("wxyz")
actions = ("p", "q")
observations = [
    ("w", ("p",), "x"), ("x", ("p",), "w"),
    ("y", ("p",), "z"), ("z", ("p",), "y"),
    ("w", ("q",), "y"), ("x", ("q",), "z"),
    ("y", ("q",), "w"), ("z", ("q",), "x"),
]
g = discover_grammar(states, actions, observations)
assert g.normal_form(("p", "p")) == ()
assert g.normal_form(("q", "p")) == g.normal_form(("p", "q"))
assert g.possible_outcomes("w", ("p", "q")) == ("z",)
```

## Guarantees and limits

All possible transition tables consistent with the supplied evidence are retained within the enumeration budget. Composite observations constrain the possible tables as well as single-step observations. The empty word leaves every state unchanged. Two words are equivalent exactly when they have the same effect on every supplied initial state in every compatible table. This equivalence is a congruence under concatenation. Breadth-first enumeration of the joint transformation monoid gives shortest, lexicographically tie-broken canonical words. The tie-breaking convention is not a semantic distinction. Prefix rewrite rules are obtained by appending one symbol to a canonical word and reducing to its representative. The transition table of the grammar is itself sufficient to normalize arbitrary finite words.

`possible_outcomes` returns all outcomes across the compatible tables. `validate` separates uniquely correct predictions, outcomes consistent with multiple predictions, and contradictions. A contradiction is evidence against this model family. Inconsistent training evidence raises ValueError; exhaustion of a model or transformation budget raises GrammarLimit. Neither case silently asserts a grammar. Limits: seven states, five actions, 4,096 raw transition completions and 1,024 joint transformation classes by default. Enumeration is exponential in missing transitions; callers should choose resource budgets appropriate to their environment.

The caller supplies the state coordinates, action boundaries and measurements. With fully observed deterministic transitions, a simulator can already predict a sequence. Grammar discovery adds equivalence tests and normalization. Latent memory, noise or changing transitions can invalidate the fitted tables.

Run `python -m examples.grammar_lab` for the reproducible comparison: 576 pairs of permutations on four states, 285,696 held-out predictions, incomplete evidence, and a hidden-history adversarial control.

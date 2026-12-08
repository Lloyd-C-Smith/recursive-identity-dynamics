# Bounded symbolic grammar discovery

The grammar engine discovers equivalences between words of supplied primitive actions from observed transitions. It does not assume specific rewrite equations, a persona, survival goals, semantic vocabulary or a privileged identity. It does assume a finite, fully observed state alphabet and a finite action alphabet, with total deterministic stationary transitions on those states.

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

All possible transition tables consistent with the supplied evidence are retained within the enumeration budget. Composite observations constrain the possible tables as well as single-step observations. The empty word denotes the identity transformation (not a personal identity). Two words are equivalent exactly when they have the same effect on every supplied initial state in every compatible table. This equivalence is a congruence under concatenation. Breadth-first enumeration of the joint transformation monoid gives shortest, lexicographically tie-broken canonical words. The tie-breaking convention is not a semantic distinction. Prefix rewrite rules are obtained by appending one symbol to a canonical word and reducing to its representative. The transition table of the grammar is itself sufficient to normalize arbitrary finite words.

`possible_outcomes` returns all outcomes across the compatible tables. `validate` separates uniquely correct predictions, outcomes consistent with multiple predictions, and contradictions. A contradiction is evidence against this model family. Inconsistent training evidence raises ValueError; exhaustion of a model or transformation budget raises GrammarLimit. Neither case silently asserts a grammar. Limits: seven states, five actions, 4,096 raw transition completions and 1,024 joint transformation classes by default. Enumeration is exponential in missing transitions; callers should choose resource budgets appropriate to their environment.

This is finite-state transformation algebra, not natural-language grammar induction, a discovery of intrinsic semantic meaning, or a demonstration of metacognition. The host supplies state coordinates, action segmentation and measurements. Fully observed deterministic transitions already permit sequential prediction; grammar discovery adds equivalence and normalization, not extra predictive power. Latent memory, stochasticity, measurement error and changing mechanisms can invalidate the model family.

Run `python -m examples.grammar_lab` for the reproducible comparison: 576 pairs of permutations on four states, 285,696 held-out predictions, incomplete evidence, and a hidden-history adversarial control.

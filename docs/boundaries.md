# Exact candidate boundary discovery

RID 5.3 searches for two-factor product decompositions of small deterministic transition systems. It assigns no self, spatial geometry or physical system boundary.

```python
from rid_identity import discover_boundaries

states = ("00", "01", "10", "11")
actions = {
    "a": {"00":"10", "01":"11", "10":"00", "11":"01"},
    "b": {"00":"01", "01":"00", "10":"11", "11":"10"},
}
r = discover_boundaries(states, actions)
assert len(r["cuts"]) == 3
assert sum(c["primitive_selective"] for c in r["cuts"]) == 1
assert sum(c["composed_selective"] for c in r["cuts"]) == 3
assert r["identity"] == "not_determined"
```

## Assumptions and guarantees

The host supplies a complete finite deterministic transition table, or supplies a predictive-state discovery result from `discover_memory` to `rid_identity.boundaries.from_memory`. The latter returns a separate report for every retained minimum-size model, not an assumed alignment of their latent states. The supplied state alphabet may itself be only a predictive abstraction, and larger observationally equivalent models may exist.

The search enumerates every nontrivial pair of state partitions whose joint value uniquely identifies the state, realizes the complete Cartesian product, and admits a separate factor transition for every primitive action. It returns these exact decompositions up to interchange of the two factors. It is invariant under relabelling. This is a decomposition of transition dynamics; observation functions are not required to decompose, and a common external action can affect both factors. It does not prove autonomous physical existence. This uses the established theory of invariant state partitions and finite-machine decomposition (J. Hartmanis, 1962, *Loop-free structure of sequential machines*, https://doi.org/10.1016/S0019-9958(62)90193-6).

A cut is primitive-selective when each factor is strongly connected under the subset of primitive transitions that act as the identity on the other factor. Composed-selective uses the closure of all finite action sequences instead. In the latter case identity on the other factor is an **endpoint** guarantee: intermediate steps may perturb it. The comparison is meaningful only if those sequences are feasible and permitted. No control costs, timing, stochastic transitions or intermediate side effects are inferred.

The search is limited to eight states and a default maximum of 4,096 distinct composed transformations. A violated budget raises BoundaryLimit rather than reporting an incomplete result. A zero-cut result excludes only this exact nontrivial two-factor model class. It is not proof of an indivisible entity. No cut is ever identified as the self.

## Reproducible controls

Run `python -m examples.boundary_lab`.

* Two independent binary toggles yield three exact decompositions, one primitive-selective and three composed-selective.
* Three independent binary toggles yield 28 exact two-factor decompositions, three primitive-selective and 28 composed-selective.
* Adding a conditional cross-bit toggle to the two-bit model eliminates all exact two-factor cuts.
* In the two-bit toggle world, a both-on readout yields a four-state minimum predictive model, while a parity-only readout yields a two-state model. Both predict 992 held-out words exactly. The parity readout equals word-length parity for all words, so it cannot discriminate the two-bit implementation from a one-bit implementation. This is an exact observational equivalence, not an estimate of physical individuation.
* The previous flip/read model yields one exact cut but neither primitive nor composed selective control.
* Of 576 pairs of permutations of four states, 560 yield no exact cut, ten yield three cuts with no selective control, and six yield three cuts with one primitive-selective and three composed-selective.

The counts are properties of deliberately finite test systems, not frequencies expected in nature. Neither the inferred state count nor the number of factors is a dimension of spacetime.

# Interventional publication audit

RID 5.5 investigates predictions that become causal inputs to the processes they describe. It does not assume a metaphysical self.

```python
from rid_identity import investigate_publication

# An outcome that always contradicts the publicly issued binary prediction.
r = investigate_publication(
    ("context",), ("0", "1"),
    lambda context, prediction: str(1 - int(prediction)),
    budget=2,
)
assert r.rows[0].status == "impossible"
assert r.rows[0].influence == "present"
```

## Contract

The host supplies a finite context alphabet and a prediction/outcome alphabet of at least two symbols, with a reproducible stationary deterministic reset protocol. Each receipt (context, prediction, outcome) records an independent intervention that holds the context fixed and issues the specified prediction. Correlations under a fixed observational policy do not by themselves justify counterfactual claims. The causal interpretation of receipts depends on the validity of the host's intervention protocol.

`audit_publication` returns all known correct fixed points, all possible fixed points across completions of unmeasured cells, exact lower and upper bounds on their number, and whether none, one, multiple, or an undetermined number exist. An observed outcome different from the issued prediction excludes that fixed point. Each missing cell can independently either be fixed or not under the unconstrained deterministic family. Influence is present when two observed outcomes differ under distinct issued predictions in the same context; absent only when the complete row is constant; otherwise unknown. Contradictory observations for the same pair raise ValueError.

`investigate_publication` queries unmeasured cells in deterministic order under a caller-supplied budget. The audit objective completes the table where possible. The publish objective stops probing a row once a correct fixed point is certified or every possible one excluded. It recommends no uncertified point, performs no final publication, and grants no access or permissions. Every callback invocation costs one experiment. Seed observations are supplied at no charge. The guarantees concern deterministic point predictions, not randomized strategies or private forecasts. A changed context or nonstationary system invalidates the guarantee.

## Reproducible controls

Run `python -m examples.publication_lab`.

- All 256 deterministic binary response functions of an external bit, a private-register bit, and a public forecast: four receipts with publication equal to the private register leave publication influence unknown in all worlds. Four independently overridden publications resolve every case (240 present, 16 absent).
- All 27 ternary response functions: 8 have no fixed point, 12 one, 7 multiple. An ordinary reference-outcome extrapolation correctly predicts 15. A fixed-point audit finds certified predictions in all 19 solvable cases and abstains in 8 impossible cases; both methods have access to the same complete table. The decision-only policy needs 1, 2 or 3 probes in 9, 6 or 12 cases respectively.
- An internal-register interpretation and an external-responder interpretation of the same NOT map produce identical audits. This is observational equivalence under the supplied interface, not empirical evidence for an internal or external implementation.

The solver is ordinary finite fixed-point reasoning; it does not demonstrate an irreducible benefit from recursive self-reference. The publication port, contexts, and independence of interventions are supplied, not discovered. The software establishes conditional causal influence, not ownership, symbolic grounding, first-person structure, or consciousness. Related embedded-inference limitations: D. H. Wolpert (2008), Physical limits of inference, https://doi.org/10.1016/j.physd.2008.03.040.

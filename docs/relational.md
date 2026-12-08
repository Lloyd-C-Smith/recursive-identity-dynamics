# Relational engine

RID 5.0 introduces a separate, substrate-neutral experimental interface. It does not require a configured agent, persona, objective or self-token. The host supplies the mathematical descriptions and evidence; the engine analyses them. It is not a theory of consciousness.

## Ledger and provenance

`Engine(path=":memory:", namespace="default")` uses SQLite to record observations and matched probes. A namespace scopes data, not metaphysical identity. The database creates no initial observations. Event IDs are optional; supplying one permits exact retry of the same payload in the same namespace. A conflicting payload raises ValueError and does not replace the earlier event. Different event IDs retain contradictory observations. History returns detached records in insertion order; sequence numbers may have gaps and are database-wide. Instances use SQLite's default same-thread connection contract. Close instances or use a context manager. Back up persistent databases before upgrades.

The ledger is append-only through the public API, not a tamper-proof archive. It does not authenticate measurements. Hosts control storage, access and retention. History and analyses currently read the full namespace; large-scale experiments need external batching or a future indexed implementation.

## Audit of deterministic interpretations

`observe(query, outcome, event_id=...)` records a measured symbolic outcome. Queries and outcomes are nonblank strings.

`audit(models)` accepts a finite mapping of model names to query/outcome tables. It rejects a model if any covered observation contradicts its prediction. Uncovered observations remain unknown and are reported separately. If repeated observations of the same query disagree, the query is flagged as inconsistent; this may require a richer model or observation context. There is no posterior, no hidden confidence assignment and no automatic claim of completeness.

For each candidate query, the report gives possible outcomes grouped by compatible model, models without predictions, and an agreed outcome only when all remaining models predict it. Diagnostics are unobserved queries on which all compatible models make a prediction and disagree. Among these, the engine recommends all queries minimizing the size of the largest outcome bucket. This is an unweighted, one-step minimax heuristic; it assumes no experiment cost or outcome noise. The host executes and reports observations. Models are supplied per audit, not written into the ledger.

A compatible model is not necessarily true. The host may deliberately supply competing internal self-descriptions, but doing so is not proof of metacognition.

## Matched intervention evidence

`probe(context, target, before, intervened, control_after, perturbed_after)` records a matched intervention that changes exactly one declared input coordinate. All four state maps must have the same keys and string-valued states. Matching, manipulation validity, timing and independence of trials are host responsibilities.

`causal_report(context, min_trials=2, min_fraction=1.0)` reports directional response counts and status for each ordered variable pair. A pair is untested with zero trials, insufficient below the trial threshold, a response when the observed change fraction meets the threshold, and otherwise below_threshold. These categories are descriptive; they are not confidence intervals or proof of causal absence. Different contexts are not pooled.

The candidate groups are maximal strongly connected components of size greater than one in the thresholded response graph. Each report includes boundary evidence in both directions, including missing measurements. These groups can arise from feedback without constituting individuals. The identity verdict is always not_determined: the engine currently has no independently validated criterion of individuation.

## Structural roles

`operation_roles(operation)` accepts a complete closed binary operation on one to seven nonblank string symbols. It checks associativity and identifies any two-sided identity element. It exhaustively enumerates all permutations and retains the automorphisms that preserve every operation-table entry. Automorphism orbits describe which symbols cannot be distinguished by that table alone; singleton orbits identify unique structural roles.

Results are invariant up to relabelling. The algorithm is factorial in the number of symbols; the size bound is intentional. The operation table is not inferred automatically from arbitrary dynamics. Algebraic identity is not personal identity; structural role is not demonstrated subjective meaning.

## Reflexive prediction

`reflexive_predictions(response)` takes a total deterministic map from candidate public predictions to resulting outcomes, closed on the prediction alphabet. It enumerates fixed points q with response[q] == q. Status impossible means no deterministic point prediction is consistent; unique means one; ambiguous means more than one. This does not rule out private predictions, changed intervention protocols, probabilistic predictions or other representations. It also does not establish that the phenomenon is exclusive to self-modelling.

## Scientific contract

- Supplied coordinates, intervention algebra, model class and thresholds are assumptions.
- A finite model can be underdetermined or wrong.
- Internal coherence is not sufficient evidence of truth.
- Structural roles and causal reciprocity are measurable candidates, not definitions of consciousness.
- No biological substrate or external sensory world is required by the API; physical and computational instantiation questions remain open.

The runnable example uses deliberately constructed evidence and the regression tests include symmetry, contradiction, missing-evidence and persistence controls. They are software tests, not empirical validation of a theory of mind.

## Migration

Existing 4.x commitment, adaptive, scientific and viability tools remain available. Legacy profiles now require explicit formation and do not appear on a read or choice. Existing profiles are not erased. The relational ledger and old API histories are separate; neither is automatically translated into the other.

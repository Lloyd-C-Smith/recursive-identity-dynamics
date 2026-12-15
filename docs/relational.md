# Relational engine

The engine records observations, checks competing models and measures responses to matched interventions. The experimenter supplies the variables, evidence and candidate models.

## Ledger and provenance

`Engine(path=":memory:", namespace="default")` uses SQLite to record observations and matched probes. Each namespace isolates a set of records. The database creates no initial observations. Event IDs are optional; supplying one permits exact retry of the same payload in the same namespace. A conflicting payload raises ValueError and does not replace the earlier event. Different event IDs retain contradictory observations. History returns detached records in insertion order; sequence numbers may have gaps and are database-wide. Instances use SQLite's default same-thread connection contract. Close instances or use a context manager. Back up persistent databases before upgrades.

The ledger is append-only through the public API, not a tamper-proof archive. It does not authenticate measurements. Hosts control storage, access and retention. History and analyses currently read the full namespace; large-scale experiments need external batching or a future indexed implementation.

## Audit of deterministic interpretations

`observe(query, outcome, event_id=...)` records a measured symbolic outcome. Queries and outcomes are nonblank strings.

`audit(models)` accepts a finite mapping of model names to query/outcome tables. It rejects a model if any covered observation contradicts its prediction. Uncovered observations remain unknown and are reported separately. If repeated observations of the same query disagree, the query is flagged as inconsistent; this may require a richer model or observation context. There is no posterior, no hidden confidence assignment and no automatic claim of completeness.

For each candidate query, the report gives possible outcomes grouped by compatible model, models without predictions, and an agreed outcome only when all remaining models predict it. Diagnostics are unobserved queries on which all compatible models make a prediction and disagree. Among these, the engine recommends all queries minimizing the size of the largest outcome bucket. This is an unweighted, one-step minimax heuristic; it assumes no experiment cost or outcome noise. The host executes and reports observations. Models are supplied per audit, not written into the ledger.

Several models can fit every observation and disagree on an untested query. A model that survives an audit may still fail on new measurements.

## Matched intervention evidence

`probe(context, target, before, intervened, control_after, perturbed_after)` records a matched intervention that changes exactly one declared input coordinate. All four state maps must have the same keys and string-valued states. Matching, manipulation validity, timing and independence of trials are host responsibilities.

`causal_report(context, min_trials=2, min_fraction=1.0)` reports directional response counts and status for each ordered variable pair. A pair is untested with zero trials, insufficient below the trial threshold, a response when the observed change fraction meets the threshold, and otherwise below_threshold. These categories are descriptive; they are not confidence intervals or proof of causal absence. Different contexts are not pooled.

The candidate groups are maximal strongly connected components of size greater than one in the thresholded response graph. Each report includes boundary evidence in both directions, including missing measurements. These groups can arise from feedback without constituting individuals. The API reports `identity='not_determined'` because a feedback loop alone gives no validated criterion of individuation.

## Structural roles

`operation_roles(operation)` accepts a complete closed binary operation on one to seven nonblank string symbols. It checks associativity and identifies any two-sided identity element. It exhaustively enumerates all permutations and retains the automorphisms that preserve every operation-table entry. Automorphism orbits describe which symbols cannot be distinguished by that table alone; singleton orbits identify unique structural roles.

Relabelling the symbols preserves the roles up to the corresponding permutation. Enumerating every permutation takes factorial time, which motivates the size limit. The caller supplies the operation table. A two-sided identity here is a symbol that leaves each operand unchanged.

## Reflexive prediction

`reflexive_predictions(response)` takes a total deterministic map from candidate public predictions to resulting outcomes, closed on the prediction alphabet. It enumerates fixed points q with response[q] == q. Status impossible means no deterministic point prediction is consistent; unique means one; ambiguous means more than one. This does not rule out private predictions, changed intervention protocols, probabilistic predictions or other representations.

## Reading the results

The evidence available to the ledger depends on the chosen coordinates,
interventions, model family and thresholds. Several models can fit the same
record. The [example](../examples/relational_lab.py) shows how an additional
query separates two such models. The tests include symmetry, contradictory
observations, missing evidence and persistence across sessions.

# The critical observer — RID 4.1

RID separates prediction, evidence, experimental value and identification. A forecast may be wrong because its model is incomplete, the state is unfamiliar, an instrument drifted, or the environment changed. A record can be informative without being useful for a decision. Several compatible explanations can support identical observations. This release makes those distinctions operational within bounded model families, not metaphysical claims.

## Persistent learning and revision

The scientific API now adds a nearest-state absolute-outcome model (`local`) to the constant, affine and quadratic increment models. It is eligible after six distinct initial states. Repeated states are grouped, their outcomes averaged, and the nearest group is selected by squared Euclidean distance over normalized signals. Lexicographic state order breaks ties. All eligible models compete by grouped cross-validation MAE; the simpler polynomial families win numerical ties. This local model can capture abrupt regime boundaries but may fail in sparse or high-dimensional data. Range and affine-span checks are not proof of adequate local support.

Large forecast errors no longer establish a change of context on their own. For an action, at least three previous observations at the *same initial state* must have stable output measurements (maximum deviation from their mean at most 0.10). An outcome differing from that mean by at least 0.25 marks the action suspect; a consecutive matched contradiction at the same initial state within 0.10 of the first new outcome begins a new context revision. The first contradiction is excluded from the reference baseline when evaluating its immediate successor. Other contexts are unaffected. The old active action records and dependency blocks are retained under `contexts[context]["retired"]` in `snapshot()`, and original events remain in `history()`. Active windows remain bounded to 64 observations per action. Archived revisions grow with use. This is a conservative heuristic for repeatable **observed** change, not proof that a physical law changed; systematic sensor errors, latent variables and correlated fluctuations can still fool it. Sparse or continuously varying measurements may never produce exact matched states. Arrange controlled replicates if testing drift matters.

Existing scientific IDs, studies, event receipts and resource balances continue in place. New model families affect future forecasts, not historical receipts. The original 4.0 recommendation semantics remain available when the objective is omitted.

## Decision-directed experiments

`me.design_experiment(name, allowed, objective="identify", horizon=1, utilities=None)` returns a read-only plan summary. The horizon counts at most eight experiments, not resource units. All branches respect the remaining integer resource budget, and stopping is always an option. The host supplies repeatable preparations and likelihood tables; outcomes are conditionally independent given a model. For a posterior `p`, the terminal value is one of:

- `identify`: `max_h p(h)`, the probability of a correct model guess;
- `utility`: `max_a sum_h p(h) u(a,h)`, with caller-supplied terminal decision values in [0,1];
- `information`: negative Shannon entropy, so the improvement over stopping is expected information gain in bits.

At each step, compare stopping with the expected optimal continuation value under every allowed, affordable experiment. This is a finite-horizon Bayesian dynamic program, not a greedy information heuristic. Ties prefer immediate objective value, then information gain, then lower first-step total declared cost and name. Return the recommended first experiment, the terminal value if stopping now, the optimized expected value, and a ranking. `terminal_decision` is the best decision **if stopping now**, not a precommitment for every outcome. Search stops with a `ValueError` rather than returning an unlabelled heuristic if it exceeds 100,000 distinct cached nodes or 500,000 outcome expansions. Reduce the horizon or candidate list in that case. No computational guarantee is claimed for unbounded plans.

To record the same decision in the persistent ledger use:

```python
choice = me.recommend_experiment("study", allowed,
    objective="utility", horizon=3, utilities={
        "repair": {"healthy": .4, "damaged": .95},
        "wait": {"healthy": .99, "damaged": .1}})
# Execute only the approved first experiment, then:
# me.record_experiment(choice["event_id"], observed_outcome)
```

The utility mapping must include every declared hypothesis per terminal action. No external action is executed. Replan after each result. Do not execute stale recommendations. `record_experiment` retains the existing idempotence, revision and resource debit rules. No result means no debit; the host must reserve and enforce actual resources before execution. Explicit objectives use expected terminal value, not the old information-per-resource ratio. The old `recommend_experiment(name, allowed)` is intentionally unchanged.

## Robust tests of proposed constraints

`me.robust_design(name, allowed, nulls, iterations=4096)` optimizes the worst-case **one-shot** probability of observing an outcome impossible under every logically surviving null hypothesis. For each affordable experiment `i` and live alternative `h`, compute the probability `M[i,h]` of a witness outcome. Choose a distribution `w` over experiments to maximize `min_h sum_i w[i] M[i,h]`. A multiplicative-weights adversary yields a feasible primal mixture and a dual upper bound on the optimum. The returned `lower_bound`, `upper_bound`, `gap` and per-alternative detection probabilities make approximation explicit. Bounds are mathematical for the supplied probability matrix, up to floating-point arithmetic. If no live null/alternative or no affordable test exists, return no design. If all tests have zero guaranteed detection, no positive guarantee exists in the returned design. This is not a test with arbitrary significance or a multi-shot minimax optimizer.

Use `me.recommend_experiment(..., objective="detect", nulls=[...], draw=u)` to persist a first experiment drawn from the mixture. The host supplies an independent uniform draw `0 <= u < 1`; it is recorded in the immutable command. The guarantee concerns randomized selection before observing the true hypothesis. It does not apply to an adversarially chosen draw, an individual test in the mixture, or a misspecified null. A null with any nonzero probability of an outcome is not refuted by that outcome in this zero-false-positive model. Detector noise can therefore eliminate all witnesses. Use explicit noise/calibration models and another objective where appropriate.

## Model equivalence and calibrated claims

`equivalent_models(name, allowed)` partitions the logically surviving models by their exact likelihood rows for the specified experiment alphabet (regardless of budget). Equal rows imply indistinguishability for any sequence using those fixed likelihoods; distinct rows do not guarantee identification in finite samples. `claim_bounds(name, values)` bounds a caller-supplied normalized scalar across every logically compatible hypothesis, not only the highest-posterior one. A hypothesis is eliminated only when a recorded outcome has zero likelihood under it; floating-point posterior underflow is not elimination. An empty/contradicted model family never certifies a claim. These operations are conditional on the supplied finite model set; missing hypotheses may invalidate conclusions.

For positive affine instruments, `rid_identity.calibration.normalized(target, low, high)` forms the measured relative position between ordered references. `change_bounds(before, after, reference_error=e, reference_drift=d)` calculates sharp before-minus-after bounds for the bounded-reference model. The lower reference lies in [0,e], upper in [1-e,1], and each may drift by at most d between epochs, with `0 <= d <= e < 1/2`. For a nonnegative normalized decline `Delta`, the range is

    [(1 - 2e + d) Delta - d, (1 - d) Delta + d].

A negative decline swaps epochs and negates the interval. Either reading can be a pair of simultaneous valid lower and upper limits, in which case the endpoint extrema apply by monotonicity. The function does not infer reference reliability or confidence coverage. Additional instrument constraints may narrow the compatible set. A decline is certified only when the lower bound is positive (up to a conservative numerical tolerance); otherwise the result may be undetermined even with exact measurements.

## Regression evidence

- Boundary-formation gate: 49 paired states from the reversible effective reaction model, four original training orders, 576 unseen grid states. The local model is selected in every order; zero false context resets, 553/576 high/low regime predictions, matching the nearest-neighbour control. A task-specific logistic classifier scored 564/576. Fixture: `tests/fixtures/bistable_boundary.json`.
- Observer calibration gate: a one-bit historical tag has no decision value; the noisy calibration check raises modeled survival from 0.914 to 0.947. Utility selection chooses calibration instead of history.
- Nested-observer gate: exact finite-horizon identification values 0.4754, 0.62677864 and 0.7263216372 under budgets of 2, 4 and 6, matching the earlier independently calculated optimal policy. Fixture: `tests/fixtures/nested_observer.json`.
- Hidden-conservation gate: with eight possible integer frequencies and timing candidates j/9, j=1..8, robust design finds a 0.5625 minimum detection probability, matching its upper bound to numerical precision. It does not establish invariance for arbitrary frequencies. The earlier grid j/16 alone is a different, more restricted design problem.
- Calibration gate: the 4% normalized decline is ambiguous with 5% reference error and drift (physical interval -0.012 to 0.088), but definite with stable references (0.036 to 0.040). Corner enumeration independently checks the interval formula.

All examples are mathematical/simulated investigations. The engine does not discover arbitrary hypotheses, infer ground truth from belief alone, certify consciousness, or change physical laws. See [scientific API guide](science.md) for the retained state, action, collective intervention and evidence-ledger interfaces.

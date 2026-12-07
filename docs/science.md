# The scientific self (RID 4.x)

Version 4.1 extends this API with [critical-observer design, identifiability and calibration](critical.md).

## Host contract and continuity

Use `Identity(path, identity_id).science` in a context manager. Each namespace contains an independently versioned scientific model. `configure(needs)` declares normalized minimum acceptable measurements in [0, 1]. There are at most eight measured signals per context, and every observation includes the configured requirements. All observations in a context must use the same signal names. Contexts and action names are host-defined, not inferred from text.

If a 3.0 adaptive self already exists, `configure()` adopts its stable ID and needs. You may also pass exactly those needs. A different set of needs requires a separate namespace. An older adaptive self with more than eight needs cannot be adopted by this implementation. No old averages are automatically converted into paired transitions. If the scientific self is configured first, a later adaptive or legacy persona is independent. Versions and event IDs are scoped to their respective APIs; they do not create a single merged event timeline.

The host authorizes candidate interventions, ensures controlled measurements and safe prerequisites, executes only the first approved action, supplies the result, and replans. It can decline or stop at any point. RID is not an executor and cannot validate real-world safety from normalized measurements. Do not treat a predicted guard as a guarantee.

## State-dependent inference

For each context and action, retain the most recent 64 paired states `(before, after)`. For every output signal the target is `after - before`. Fit three nested increment families and a local absolute-outcome candidate:

1. Constant delta: intercept only.
2. Affine delta: intercept and all measured initial signals.
3. Quadratic delta: the affine features plus squares and pairwise products of initial signals.
4. Local: nearest measured initial state, predicting its mean absolute outcome; eligible with at least six distinct states.

The solver uses reorthogonalized modified Gram-Schmidt and skips numerically dependent columns; it does not invert normal equations or require NumPy. The three increment models predict a next measurement by adding the estimated change to the current value and clipping to [0, 1]. Affine fitting requires at least three distinct initial states and quadratic fitting six; the latter is excluded if a validation-fold fit saturates the number of distinct training states. These are restricted candidate families, not unrestricted equation discovery.

Group all repeated observations at the same initial state into one validation fold. Sort distinct states and distribute them deterministically over up to five folds. Compare mean absolute prediction error on held-out groups, averaged over samples and output signals. On a numerical tie choose the simpler family. Report candidate predictions, model ranks, sample counts, distinct states, validation MAE and training MAE. A single distinct state has no cross-state validation (`None`). Validation is internal model selection, not an independent estimate of the selected model's future performance. The engine does not report statistical confidence intervals.

`predict(context, action, before)` returns `None` for an unseen action; `assess(context, before)` summarizes available actions and group-dependence evidence. Predictions flag both coordinate ranges and the affine span of observed joint state differences, so training only on `x=y` cannot silently support a prediction at `x!=y`. The tests are necessary coverage checks, not proof a point lies in the convex hull or the model generalizes there. `disagreement` is the maximum difference between the chosen family's prediction and any eligible alternative.

At least four samples are required for ordinary planning. In 4.1, forecast error alone no longer triggers a revision. Two consecutive stable-baseline matched contradictions at the same initial state are required; earlier active models and dependency blocks are archived, and original receipts remain intact. This is a heuristic for observed change, not proof that a physical law changed. See the [critical observer guide](critical.md#persistent-learning-and-revision) for thresholds and limitations.

`rank_trials` accepts at most 32 explicitly authorized proposals, each with `action`, measured `before`, and optional integer `cost`. It ranks affordable trials using a heuristic: unknown actions receive a fixed evidence-gap score of 2; otherwise add model disagreement, validation (or training) MAE and inverse sample count, with bonuses for unsupported states and recent surprises. Divide by one plus the fraction of the offered budget used across named resources. This is not a Bayesian information-gain estimate and does not reserve or spend resources. Execute a permitted trial only if appropriate and report its actual paired observation through `learn`.

## Resource-aware plans

Supply up to 12 actions. Each action specification can contain `requires` (minimum measured signal values) and `cost` (nonnegative integer resource amounts). Specify a `budget` mapping. Resource units are host-defined, finite integer counts up to 2^53-1; undeclared resource names are rejected. Fractional costs should be expressed in smaller integer units. No free replenishment is inferred.

`choose` searches action sequences of length one to four; it compares against doing nothing. Only currently learned, nonsuspect actions are eligible. At each forecast step, check prerequisites, cumulative remaining budget, and the supplied `guards` (minimum subsequent predicted values). Extrapolation outside observed support is rejected by default; the host may explicitly enable it. Reject actions with validation MAE (training MAE when no cross-state validation exists) greater than `max_error` (default 0.15). Rank paths by final sum of positive operating deficits plus accumulated error and an inverse-sample penalty, then by resource burden, shorter path, and names. No feasible improvement yields `action: None`. The returned plan reports first-step prediction, final prediction, intermediate prerequisite subgoals and projected remaining budget. These are forecasts: no resources are spent or reserved by action planning. The host must enforce its actual budget and guards, and recompute after each observed step.

`reflect` learns the actual outcome once and reports the maximum absolute difference from the original first-step forecast. It refuses a reflection from an earlier context revision. The host can instead supply a newly validated observation using `learn` if appropriate.

## Collective dependencies

`probe(context, parts, block, control, perturbed)` accepts a list of one to sixteen distinct component names. `block` names a matched replicate: the host holds relevant experimental conditions constant while separately perturbing the individual components and the group. The baseline measurements must be identical within a block. A group has at most one accepted observation per block. Sorting names makes group order immaterial.

For each requirement calculate loss `control - perturbed`. `dependencies` reports mean loss by group. At least three trials and a mean loss of at least 0.2 on any requirement give the heuristic label `support`; otherwise the label is `unresolved`. For blocks containing a group and all its singleton interventions, also calculate

    joint_excess = group_loss - sum(singleton_losses)

and report its mean and matched-block count. Unmatched observations never enter that comparison. A positive residual can reveal joint dependence (for example, either link alone is dispensable while losing both stops a signal). The residual is not a general higher-order interaction decomposition, a statistical test, or proof of causal membership. Comparability and causal interpretation depend on the experiment design. Earlier evidence is preserved in the event log after context invalidation. RID 3.0's reciprocal-probe API remains available separately.

## Competing hypotheses and experiments

A study is a finite set of at least two named hypotheses with positive prior probabilities summing to one, at most sixteen in total. For each of at most 32 experiments, provide an integer resource cost and a distribution over at most 32 common outcome names under **each** hypothesis. Example:

```python
me.define_study("identity", {"preserve": 0.5, "rebuild": 0.5}, {
    "shape": {"cost": {"shots": 1}, "likelihoods": {
        "preserve": {"yes": 1, "no": 0}, "rebuild": {"yes": 1, "no": 0}}},
    "coherence": {"cost": {"shots": 2}, "likelihoods": {
        "preserve": {"yes": 1, "no": 0}, "rebuild": {"yes": 0, "no": 1}}},
}, {"shots": 2})
choice = me.recommend_experiment("identity", ["shape", "coherence"])
assert choice["experiment"] == "coherence"
# The host executes the test and supplies its real observation:
# result = me.record_experiment(choice["event_id"], outcome)
```

The model of an experiment is conditional on the hypothesis. Posterior weights are updated in log space by Bayes' rule; the update assumes the supplied likelihood is appropriate for the next observation conditional on the earlier history (the fixed tables normally mean conditionally independent repeats). `experiment_scores` computes expected information gain in bits:

    I(H; O) = H(p(H)) - sum_o p(o) H(p(H | o))

By default (the 4.0-compatible objective), for each allowed, affordable experiment rank by `I / (1 + sum_r cost_r / initial_budget_r)`, then information gain and experiment name. Zero-cost resources with zero budget contribute no burden. Abstain if all gains are negligible or no test is affordable or allowed. A recommendation does not reserve resources. Execute experiments serially within a study; a recorded result changes its study revision, so another pending recommendation from the old revision becomes stale. The host must enforce actual costs before execution. `record_experiment` debits the declared integer costs once in the same transaction as the posterior update; the balance describes this fixed-cost experimental ledger, not an actual measurement of energy. Repeated identical event delivery is idempotent.

If the observed outcome has zero likelihood under every remaining hypothesis, mark the study contradicted, report `posterior: None`, and stop recommending experiments. Include an explicit `other` outcome if a test may produce an unmodeled result; an undeclared outcome name is rejected. Exact zero likelihood permanently eliminates a hypothesis in the study, so use calibrated nonzero likelihoods when measurements can err. A posterior of 1 is conditional on the supplied model family, not proof of truth. Start a separately named study to revise hypotheses or likelihoods. RID cannot conjure a hypothesis the host never made representable.

The optional 4.1 `objective` selects bounded terminal-value lookahead or one-shot robust detection instead. Read-only `equivalent_models` and `claim_bounds` report identification limits. See [critical observer guide](critical.md).

## Persistence and validation

New scientific tables are created lazily; no earlier table or header is rewritten. Accepted mutations carry an immutable original receipt in a versioned namespace. Stable event IDs permit identical command retries, and conflicting reuse raises `EventConflictError`. `expected_version` protects concurrent writes. Reflections and experiment results reference a prior decision and can be recorded once. These mechanisms give exactly-once **recording**, not exactly-once execution of physical experiments. Current model windows are bounded, but contexts, studies, probe blocks and histories grow with use. Storage, backups and retention are host responsibilities.

The regression fixture in `tests/fixtures/quantum_reservoir.json` contains simulated observations from the finite-resource persistence gate (independent Pauli noise and a finite ancilla reservoir). The source script hashes and simulation parameters accompany the fixture. Training repeats the four states four times; the 99 held-out states never enter training. The selected affine model's held-out health error is below 1e-12 and all 99 repair-versus-idle rankings agree with simulated outcomes. This is a controlled affine case and matches a simple regression baseline. It is not evidence for novel quantum laws or general scientific superiority.

The remaining research problems include generating and testing richer model families, learning latent state and correlated noise, and deriving self-maintaining physical organisation rather than supplying it. The scientific self is an inspectable tool to investigate those questions, not an autonomous scientist or conscious entity.

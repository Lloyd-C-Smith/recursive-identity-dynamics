# Recursive Identity Dynamics (RID)

## 4.0 — The Scientific Self

**A persistent identity should not merely remember experience. It should learn how its world works, test its own explanations, and change its mind when evidence disagrees.**

RID is an embeddable Python identity and inference engine. It connects continuity, learned self-models, prediction, intervention, finite-resource planning and experimental inquiry in one persistent namespace. A host application supplies measurements, permitted interventions, operating requirements and observations. RID learns from those observations, proposes the next action or experiment, and preserves the evidence behind its recommendations across restarts.

Version 4.0 introduces `agent.science`. The earlier `agent.adaptive`, `agent.self_model` and commitment APIs remain available. An existing adaptive self can carry its ID into the scientific engine without treating its old averaged effects as new causal observations.

## What changed in 4.0?

| Capability | What RID now does |
| --- | --- |
| State-dependent prediction | Fits constant-change, affine and eligible quadratic transition models to paired observations. The same action can help in one state and harm in another. |
| Competing learned models | Compares model families with grouped validation, exposes alternatives and flags states outside observed ranges or joint linear support. |
| Experimental inference | Maintains probabilities over host-supplied hypotheses; selects authorized, affordable experiments by expected information gain and resource burden. |
| Evidence-driven revision | Updates hypotheses from reported outcomes, flags an incompatible hypothesis set, and invalidates stale contextual action models after repeated large forecast failures. |
| Collective self-discovery | Records matched individual and group interventions, including dependencies invisible to single-component tests. |
| Resource-aware agency | Searches bounded action sequences under cumulative integer budgets, prerequisites and forecast guard floors. Derives intermediate objectives; can abstain. |
| Continuity and audit | Persists observations, forecasts, studies, experiment costs and original receipts in SQLite. Supports idempotent delivery and optimistic version checks. |

The engine never executes an external action, grants permission, or overrides a host's shutdown decision. These are operational capabilities, not a claim of subjective consciousness or a derivation of fundamental physics.

## Install

Python 3.10 or later. No third-party runtime dependencies for the SDK.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

## Meet the scientific self

```python
from rid_identity import Identity

with Identity(":memory:", "relay") as agent:
    me = agent.science
    me.configure({"health": 0.8})

    # Simulated training observations; substitute measured outcomes in practice.
    for purity in [0.0, 0.25, 0.75, 1.0] * 4:
        before = {"health": 0.4, "purity": purity}
        me.learn("reservoir", "swap", before,
                 {"health": 0.1 + 0.8 * purity, "purity": 0.3})
        me.learn("reservoir", "idle", before,
                 {"health": 0.45, "purity": purity})

    actions = {"swap": {"cost": {"fuel": 1}}, "idle": {}}
    for purity in (0.15, 0.9):
        decision = me.choose("reservoir", {"health": 0.4, "purity": purity},
                             actions, budget={"fuel": 1})
        print(decision["action"])  # idle, then swap
        # Execute only an approved first action. Report its actual result:
        # me.reflect(decision["event_id"], measured_after)
```

Use a file path instead of `:memory:` for persistence. Call `configure` only if `snapshot()` returns `None`. If `agent.adaptive` is already configured in that namespace, `agent.science.configure()` adopts its ID and measured operating floors. Scientific evidence starts empty; the old adaptive model and history remain intact.

Run the complete demonstration from a checkout:

```shell
python -m examples.scientific_self
```

It also discovers a collective dependency and chooses a measurement that distinguishes quantum-memory recovery from a reconstruction that merely looks identical.

## The recursive scientific loop

```text
    observations -> competing models -> predicted consequences
           ^                                  |
           |                                  v
   actual outcomes <- host-approved action / informative experiment
```

| API (`agent.science`) | Function |
| --- | --- |
| `configure(needs=None)` | Start with measured operating floors, or adopt the existing adaptive ID and floors. |
| `learn(context, action, before, after)` | Store paired measurements and monitor predictive failures. |
| `predict(context, action, before)` / `assess(context, before)` | Compare fitted model families, validation error, support and alternatives. |
| `choose(context, before, actions, budget=..., horizon=...)` | Plan an allowed sequence within a hard cumulative resource budget. |
| `reflect(decision_id, after)` | Compare an executed first action with its original forecast. |
| `rank_trials(context, candidates, budget=...)` | Rank proposed transition measurements by evidence gaps and model disagreement. |
| `probe(context, parts, block, control, perturbed)` / `dependencies(context)` | Record matched collective interventions and summarize joint effects. |
| `define_study(name, priors, experiments, budget)` | Define competing hypotheses, outcome likelihoods and a finite resource ledger. |
| `recommend_experiment(name, allowed)` / `record_experiment(decision_id, outcome)` | Propose an informative test, then update probabilities and debit its declared cost once when a result arrives. |
| `study(name)` / `snapshot()` / `history(...)` | Inspect persisted evidence and original decisions. |

[Scientific engine guide, mathematics and limits](docs/science.md) · [Runnable example](examples/scientific_self.py)

## Research meets engineering

The finite-resource quantum-memory study exposed a limitation in RID 3.0: learning average effects missed how ancilla purity changed the value of a repair. A replay fixture contains four distinct training states (each repeated four times) and 99 held-out simulated states from that study. RID 4.0 independently selects an affine model and correctly ranks repair versus idle on all 99 states, matching the ordinary linear-regression control. RID 3.0's earlier pooled and manually binned models scored 65/99 and 83/99. These are predictions ranked against the recorded idle outcome, not quantum-hardware results or proof that the new planner is optimal. See `tests/test_science.py` and `tests/fixtures/quantum_reservoir.json`.

The broader research question is whether persistent organisation can learn the relationships that sustain it, distinguish explanations through intervention, and use that knowledge within physical resource constraints. The original symbolic and predictive-control research code remains in the repository. RID does not yet discover arbitrary laws, generate new hypothesis families without a host-defined search space, infer intrinsic values, or establish subjective experience.

## Compatibility

- [RID 3.0 adaptive self](docs/adaptive.md): contextual average-effect learning, reciprocal dependency evidence and bounded goal formation.
- [Legacy self example](examples/meet_rid.py): name, purpose, priorities and identity continuity.
- [Standing commitments](docs/commitments.md): versioned commitments and their evidence.
- [Research foundations](docs/research.md): the symbolic self attractor and earlier research implementations.

The scientific tables are created lazily in the same database. Older readers cannot use the new API, but the existing tables and records are not rewritten. Back up databases before upgrading. A copied database is a copied record of identity, not a proof of unique physical continuity.

## Develop and test

```shell
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m unittest tests.test_science -v
```

Created by **Lloyd Christopher Smith**. [MIT licence](LICENSE) · [Original software citation on Zenodo](https://doi.org/10.5281/zenodo.21131741)

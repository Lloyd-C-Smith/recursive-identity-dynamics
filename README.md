# Recursive Identity Dynamics (RID)

**A computational engine for persistent identity, adaptive self-modelling and scientific inference.**

RID is an embeddable Python library that enables applications to maintain persistent internal identities, learn from observations, evaluate competing explanations, revise internal models and plan interventions under uncertainty and finite resources.

Lightweight. Persistent. Zero third-party runtime dependencies.

## Capabilities

| Interface | Purpose |
| --- | --- |
| `Identity` | Persistent identity namespaces, standing commitments, evidence, explanations and event history. |
| `Identity.self_model` | Self-profiles, goal-weighted decisions and outcome-driven revision. |
| `Identity.adaptive` | Context-sensitive learning, causal dependencies and bounded action planning. |
| `Identity.science` | State-conditioned prediction, controlled model revision, experimental design, robust inference and identifiability. |
| `rid_identity.calibration` | Change bounds under explicit reference and instrument uncertainty. |
| `rid_identity.viability` | Survival-relevant state abstraction, budgeted planning and independent holdout audits. |

RID stores identities, decisions and evidence in SQLite. Applications can use an in-memory database for temporary sessions or a file-backed database for continuity across restarts.

## Installation

Python 3.10 or later. The current engine is version **4.2.0**.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

The installed distribution contains the `rid_identity` package.

## Quickstart

An observer has two candidate explanations that predict identical routine measurements. A reference experiment can distinguish them. RID exposes this ambiguity and recommends the informative test within the available budget.

```python
from rid_identity import Identity

with Identity(":memory:", "observer") as agent:
    me = agent.science
    me.configure({"health": 0.8})

    me.define_study("world", {"A": .5, "B": .5}, {
        "routine": {"cost": {"shots": 1}, "likelihoods": {
            "A": {"yes": .5, "no": .5},
            "B": {"yes": .5, "no": .5},
        }},
        "reference": {"cost": {"shots": 1}, "likelihoods": {
            "A": {"yes": 1, "no": 0},
            "B": {"yes": 0, "no": 1},
        }},
    }, {"shots": 2})

    print(me.equivalent_models("world", ["routine"]))
    print(me.claim_bounds("world", {"A": 0, "B": 1}))

    choice = me.recommend_experiment(
        "world", ["routine", "reference"],
        objective="identify", horizon=2,
    )
    print(choice["experiment"])  # reference

    # Simulated observation. In production, report the actual result
    # of a host-approved experiment.
    me.record_experiment(choice["event_id"], "yes")
    print(me.claim_bounds("world", {"A": 0, "B": 1}))
```

Use a file-backed database and reuse the identity key to resume a session. Configure the scientific self only when `snapshot()` is `None`. Back up persistent databases before upgrading.

## Scientific inference API

| Method | Purpose |
| --- | --- |
| `learn` / `predict` / `assess` | Learn transitions, compare response models and monitor uncertainty. |
| `choose` / `reflect` | Plan allowed actions and record actual consequences. |
| `probe` / `dependencies` | Record matched individual and collective interventions. |
| `define_study` | Supply hypotheses, likelihoods, candidate experiments and budgets. |
| `design_experiment` / `recommend_experiment` | Compare bounded policies and recommend experiments using information, identification or utility objectives; recorded one-shot detection is also supported. |
| `robust_design` | Compute a one-shot worst-case detection mixture with numerical bounds. |
| `equivalent_models` / `claim_bounds` | Expose observational equivalence and the limits of identification. |
| `record_experiment` | Update a study from a reported observation and debit declared cost once. |
| `snapshot` / `history` / `study` | Inspect state, evidence and original event receipts. |

For survival abstraction, `fit_self_model`, `survival_plan` and `audit_self_model` operate on finite controlled transition counts, explicit failure states and fixed action costs. See the [viability guide](docs/viability.md) for the assumptions and guarantees.

## Integration contract

The host supplies measurements, candidate models, permitted actions, failure criteria and budgets. RID recommends actions; the host approves and executes them and reports observed outcomes. A resource ledger neither reserves nor spends real-world resources.

Inference and planning are conditional on the supplied model classes and evidence. Statistical guarantees require their stated sampling and modelling assumptions. RID does not infer arbitrary hidden mechanisms or guarantee that a candidate hypothesis family is exhaustive.

## Documentation

- [Standing commitments](docs/commitments.md)
- [Adaptive self](docs/adaptive.md)
- [Scientific self API](docs/science.md)
- [Experimental design, robust inference and calibration](docs/critical.md)
- [Survival abstraction and validation](docs/viability.md)
- [Runnable examples](examples/)

## Development

From a local clone:

```shell
python -m pip install .
python -m unittest discover -v
python -m examples.critical_observer
python -m examples.scientific_self
```

The [engine](rid_identity/) contains the complete runtime implementation. The [regression suite](tests/) covers the current APIs, persistent storage, inference, calibration, planning and viability. CI tests Python 3.10 and 3.13.

## Licence

Created by **Lloyd Christopher Smith**. [MIT licence](LICENSE).

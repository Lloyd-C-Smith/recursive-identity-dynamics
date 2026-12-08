# RID 4.2 — Software guide

This guide preserves the technical documentation for the current implementation. For the overarching research programme, see the [project README](../README.md) and [research agenda](../RESEARCH.md).

## 4.2 — The Viable Self

**An observer must learn not only how its world behaves, but also what its evidence cannot establish.**

RID is an embeddable Python engine for persistent identity, adaptive self-models and scientific inference. It connects observation, memory, prediction, intervention and revision in a persistent feedback loop. A host supplies measured states, permitted experiments, candidate explanations and resource constraints. RID compares models, identifies ambiguity, recommends useful experiments and retains the evidence behind its recommendations.

The scientific ambition is operational objectivity: separate what changes under observation or intervention from what remains supported across every admissible description. The implementation makes that ambition testable within explicit, bounded models. It is not a claim that consciousness creates reality, a derivation of new physical laws, or an autonomous scientist.

## What's new in 4.2?

Discover survival-relevant internal states from controlled transition counts, plan under a finite lifetime resource budget, and quantify the limits of the learned abstraction using independent validation data. The new dependency-free `rid_identity.viability` module exposes `fit_self_model`, `survival_plan` and `audit_self_model`. The host still defines failure, supplies measured state labels and actions, and approves execution. The model is finite and Markovian; its statistical guarantees are conditional on independent holdout evidence.

[Viable Self guide](../docs/viability.md) · [Regression examples](../tests/test_viability.py)

## Retained 4.1 capabilities

| Capability | The Critical Observer |
| --- | --- |
| Nonlinear learning | Competes local response models against constant, affine and quadratic dynamics; can retain multiple stable response regimes. |
| Critical revision | Requires controlled, repeated contradictions at a matched state before invalidating a context. Archives earlier evidence rather than treating every surprise as a changed law. |
| Decision-directed inquiry | Values information by the decision it enables, rather than only by entropy reduction. |
| Multistep experimentation | Searches outcome-contingent policies within a bounded horizon and cumulative resource budget. |
| Robust inference | Optimizes a randomized one-shot violation test against the hardest supplied alternative, returning explicit lower and upper bounds. |
| Identifiability | Groups observationally equivalent hypotheses; certifies scalar claims only across the logically compatible supplied models. |
| Instrument uncertainty | Computes sharp change bounds for a positive affine instrument with bounded reference error and drift. |

All previous identity, commitment, adaptive and scientific APIs remain available. The host approves and executes every action and experiment. RID never grants itself permissions, overrides shutdown, or claims its supplied model family is exhaustive.

## Install

Python 3.10 or later; no third-party runtime dependencies.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

## Meet the critical observer

Two explanations predict exactly the same routine measurement. A trusted reference can distinguish them. RID explicitly reports what is and is not identified, then recommends the informative test:

```python
from rid_identity import Identity

with Identity(":memory:", "observer") as agent:
    me = agent.science
    me.configure({"health": 0.8})
    me.define_study("world", {"A": .5, "B": .5}, {
        "routine": {"cost": {"shots": 1}, "likelihoods": {
            "A": {"yes": .5, "no": .5}, "B": {"yes": .5, "no": .5}}},
        "reference": {"cost": {"shots": 1}, "likelihoods": {
            "A": {"yes": 1, "no": 0}, "B": {"yes": 0, "no": 1}}},
    }, {"shots": 2})
    print(me.equivalent_models("world", ["routine"]))
    print(me.claim_bounds("world", {"A": 0, "B": 1}))
    choice = me.recommend_experiment("world", ["routine", "reference"],
                                     objective="identify", horizon=2)
    print(choice["experiment"])  # reference
    # Simulated result; execute approved experiments in your host application.
    me.record_experiment(choice["event_id"], "yes")
    print(me.claim_bounds("world", {"A": 0, "B": 1}))
```

Use a file-backed SQLite database and reuse the same identity key to resume. Configure only once, when `snapshot()` is `None`. A previously configured 4.0 scientific self retains its ID, evidence, studies and resource balances.

## Explore the API

| `agent.science` | Purpose |
| --- | --- |
| `learn` / `predict` / `assess` | Learn state-conditioned transitions, compare models and monitor uncertainty. |
| `choose` / `reflect` | Plan allowed actions under finite budgets and report actual consequences. |
| `probe` / `dependencies` | Record matched individual and collective interventions. |
| `define_study` | Supply competing hypotheses, likelihoods and integer resource budget. |
| `design_experiment` / `recommend_experiment` | Compare bounded policies or record the first authorized recommendation. Objectives: identify, utility, information; recorded one-shot detect is also available. |
| `robust_design` | Find a one-shot worst-case detection mixture and an optimality certificate. |
| `equivalent_models` / `claim_bounds` | Expose identical likelihoods and bounds across compatible models. |
| `record_experiment` | Update the study from a reported result, debit its cost exactly once. |
| `snapshot` / `history` / `study` | Inspect the current model and original event receipts. |

`rid_identity.calibration.change_bounds` separately computes normalized-reading change intervals under explicit reference uncertainty. `recommend_experiment(name, allowed)` without a new objective retains the 4.0 information-gain heuristic. Planning is advisory, conditional on the supplied measurements and likelihoods. A resource ledger does not reserve or execute real-world actions.

[Critical observer guide](../docs/critical.md) · [Scientific self API](../docs/science.md) · [Runnable critical observer](../examples/critical_observer.py)

## Research meets engineering

The research programme has repeatedly exposed concrete failures in earlier versions. These are now regression cases rather than speculative features:

| Simulated benchmark | Earlier RID | RID 4.1 |
| --- | --- | --- |
| Bistable chemical model, 576 held-out states, four training orders | 271–526 correct; 1–4 false context resets | 553 correct in each order; zero false resets |
| Calibration vs irrelevant historical tag | 91.4% expected survival | 94.7% expected survival using task utility |
| Nested observer, 2-unit budget | 36.50% identification | 47.54%, matching bounded optimal policy |
| Nested observer, 6-unit budget | 71.41% identification | 72.63%, matching bounded optimal policy |
| Hidden oscillation, eight possible frequencies | Information objective can select a blind test | 56.25% worst-case detection with appropriate timing candidates; matching numerical bounds |
| Drifting references | No explicit calibrated change interval | 4% normalized decline can remain ambiguous; stable references certify direction |

The nonlinear model ties nearest-neighbour classification and trails the task-specific logistic classifier. The earlier 99-state quantum-reservoir benchmark remains covered. These are controlled mathematical cases, not general superiority over established scientific methods. The new decision planner assumes fixed, conditionally independent likelihoods; robust optimization is one-shot; calibration bounds require stated instrument assumptions. Model generation, latent-state discovery and broader validation remain open research problems.

## Compatibility and development

- [RID 3.0 adaptive self](../docs/adaptive.md)
- [Legacy self example](../examples/meet_rid.py)
- [Standing commitments](../docs/commitments.md)
- [Original symbolic and control research](../docs/research.md)

No destructive database migration is required. Back up existing databases before upgrades. New forecasts may differ from 4.0 because the inference algorithm changed; original decision receipts remain unchanged. Legacy APIs and the original research code are preserved.

```shell
python -m pip install . -r requirements.txt
python -m unittest discover -v
python -m examples.critical_observer
python -m examples.scientific_self
```

Created by **Lloyd Christopher Smith**. [MIT licence](../LICENSE) · [Original software citation on Zenodo](https://doi.org/10.5281/zenodo.21131741)

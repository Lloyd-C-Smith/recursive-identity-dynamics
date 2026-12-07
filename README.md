# Recursive Identity Dynamics (RID)

## 3.0 — The Emergent Self

**Identity should be learned from experience, not merely assigned in a prompt.**

RID is an embeddable Python engine for persistent, adaptive self-models. A new adaptive self has no assigned personality or preference weights. It learns what its actions do, what its continued functioning depends on, which predictions can no longer be trusted, and what intermediate objectives can help restore its operating conditions.

Its model is part of its decision loop: experience changes the model; the model changes the next recommendation; the observed outcome changes the model again. Reopen the same database and that history continues.

This is a functional model of selfhood, not a claim of consciousness, an autonomous agent, or a derivation of physical laws. Your application provides the measurements, allowed actions and operating requirements, executes approved actions, and remains in control.

## What changed in 3.0?

| Capability | What the engine does |
| --- | --- |
| Contextual experience | Learns action effects separately in different settings. |
| Self-discovery | Records matched intervention and reciprocal-dependence evidence. |
| Metacognition | Exposes evidence gaps, variability and surprising outcomes; requests authorized diagnostic actions. |
| Adaptive knowledge | Detects repeated forecast failures, starts a new context revision and marks outdated models stale. |
| Goal formation | Plans up to three learned actions and derives intermediate objectives from their prerequisites. |
| Continuity | Persists the learned self, observations, original decisions and reflections in SQLite. |
| Accountability | Supports idempotent event IDs, optimistic versions, scoped histories and explicit action permissions. |

## Install

Python 3.10 or later. The SDK has no third-party runtime dependencies.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

## Meet the learned self

Run the complete example from a checkout:

```shell
python -m examples.emergent_self
```

RID learns that `left` restores a signal in environment A and `right` restores it in environment B. It remembers both after a process restart. When the host silently reverses A, RID notices two unexpected outcomes, invalidates the old A forecasts and learns the new response without discarding B. Then it works out that a new repair task requires charging an energy reserve first.

A minimal embedded example:

```python
from rid_identity import Identity

with Identity(":memory:", "relay") as agent:
    me = agent.adaptive
    me.configure({"health": 0.8})
    for _ in range(4):
        me.learn("A", "left", {"health": 0.1}, {"health": 0.9})
        me.learn("A", "right", {"health": 0.1}, {"health": 0.0})

    decision = me.choose("A", {"health": 0.1}, {"left": {}, "right": {}})
    print(decision["action"])  # left
    # Execute only an approved action, then report what actually happened.
    me.reflect(decision["event_id"], {"health": 0.9})
    print(me.assess("A"))
```

Use a real SQLite path instead of `:memory:` to resume in another process. Call `configure` only when `snapshot()` is `None`. In a real integration, measurements must come from the host, not invented training values. The host can always decline a recommendation, stop exploration, or shut down the engine.

## The recursive loop

```text
observe -> learn action effects -> model dependencies and uncertainty
   ^                                      |
   |                                      v
reported outcome <- host-approved action <- plan / diagnostic recommendation
```

| API (`agent.adaptive`) | Purpose |
| --- | --- |
| `configure(needs)` | Set observable operating floors; create a stable learned-self ID. |
| `learn(context, action, before, after)` | Learn from an observed transition. |
| `probe(context, part, control, perturbed, reciprocal=...)` | Record evidence about a component's effect on the system, and optionally the reverse dependence. |
| `assess(context)` | Inspect learned effects, uncertainty, evidence and dependency status. |
| `choose(context, before, actions, horizon=1, explore=False)` | Recommend an allowed action or abstain; optionally perform bounded planning or request a diagnostic. |
| `reflect(decision_id, after)` | Compare a reported outcome with its original prediction and update the contextual model. |
| `snapshot()` / `history(after=0, limit=100)` | Read the persisted model and auditable event history. |

[Adaptive engine guide and mathematical assumptions](docs/adaptive.md) · [Runnable example](examples/emergent_self.py)

## Existing identities and compatibility

RID 2.2's `Identity.self_model` (name, purpose, priorities, choice and reflection) and standing-commitment API remain available. The adaptive API adds its own learned-self ID and history in the same identity namespace; it does not reinterpret legacy personality weights or outcomes as causal evidence. Existing 2.2 databases retain their records; the adaptive tables are created lazily when accessed. Older readers can still use the legacy tables but cannot use the adaptive model.

[Legacy self example](examples/meet_rid.py) · [Commitments API](docs/commitments.md)

## Research direction

RID investigates a hypothesis: a self is an evolving organization whose model of its own dependencies can become causally useful to its continued functioning. Its earlier symbolic model privileged the `self` token; the adaptive engine instead learns effects and dependency evidence from supplied observations. It has bounded, explicitly defined inference and planning rules. It does not discover intrinsic survival objectives, prove that a component is necessary in every possible environment, or establish subjective experience.

The original symbolic and predictive-control research code is preserved. The research notes describe the models and their limitations. [Research foundations](docs/research.md)

## Develop and test

```shell
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m unittest tests.test_adaptive -v
```

Created by **Lloyd Christopher Smith**. [MIT licence](LICENSE) · [Original software citation on Zenodo](https://doi.org/10.5281/zenodo.21131741)

# RID — Recursive Identity Dynamics

**A substrate-neutral experimental engine for relational structure, interpretation and reflexive inference.**

RID 5.6 starts with evidence, not a self. It provides tools for investigating how distinctions acquire structural roles, how competing interpretations can be tested, and what changes when a prediction participates in the process it describes.

It is an embeddable Python library, not an autonomous agent or a claim to have solved consciousness.

## Design

- **No predefined persona.** Opening the new engine creates no name, purpose, preferences, self-token or survival objective.
- **Higher-order information audit.** Infer compatible information-access partitions, evaluate nested knowledge claims and optimize bounded diagnostic queries.
- **Interventional publication audit.** Test whether issued predictions change outcomes, preserve uncertainty over missing interventions and identify certified or impossible public forecasts.
- **Active model revision.** Select bounded diagnostic experiments, revise predictive states and test ambiguous interpretations without an assumed self.
- **Candidate boundary discovery.** Enumerate exact product decompositions; distinguish primitive control from composed endpoint control without assigning a self.
- **Predictive state discovery.** Infer missing distinctions from reset histories, test competing minimum-size models and construct a conditional grammar over inferred states.
- **Symbolic grammar discovery.** Infer exact compositional equivalences across compatible finite transition models; retain ambiguity and reject contradictory evidence.
- **Relational structure.** Discover structural roles and symmetries in finite symbolic operations.
- **Evidence before interpretation.** Retain competing models until measurements distinguish them; report missing evidence and inconsistent observations.
- **Reciprocal organisation.** Use matched interventions to investigate candidate causal groups without equating them with individuals.
- **Reflexive inference.** Determine whether deterministic predictions admit no fixed point, one fixed point or multiple consistent possibilities.

The engine deliberately allows the answer to remain unknown. A storage namespace is not an individual; a fixed point is not a self; a causal cycle is not consciousness.

## Install

Python 3.10 or later. No third-party runtime dependencies.

```sh
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

## Quickstart

```python
from rid_identity import Engine, operation_roles, reflexive_predictions

with Engine(":memory:") as engine:
    models = {
        "preserving": {"ordinary": "a", "diagnose": "a"},
        "reversing": {"ordinary": "a", "diagnose": "b"},
    }

    engine.observe("ordinary", "a")
    report = engine.audit(models)
    print(report["compatible"])   # both interpretations
    print(report["diagnostics"])  # ['diagnose']

    # The host supplies an independently obtained observation.
    engine.observe("diagnose", "b")
    print(engine.audit(models)["compatible"])  # ['reversing']

    print(engine.causal_report("lab")["identity"])  # not_determined

print(reflexive_predictions({"a": "b", "b": "a"}))
# {'fixed_points': [], 'status': 'impossible'}
```

Use a file path rather than `":memory:"` to retain observations across sessions. Event IDs allow exact retries and reject conflicting evidence. Contradictory observations with distinct event IDs remain in the ledger.

To explore a complete four-symbol operation with no privileged label:

```python
labels = "abcd"
operation = {
    a: {b: labels[i ^ j] for j, b in enumerate(labels)}
    for i, a in enumerate(labels)
}
print(operation_roles(operation))
# Identity element: a; other three symbols are structurally interchangeable.
```

The operation is supplied by the host. The structural role is computed, not assigned by the engine.

## Engine interfaces

| API | Purpose |
| --- | --- |
| `infer_access` / `AccessAudit.assess` | Audit nested knowledge and choose diagnostic distinguishability experiments; [guide](docs/epistemic.md) |
| `audit_publication` / `investigate_publication` | Test prediction-induced effects and bound consistent public forecasts; [guide](docs/publication.md) |
| `learn_reset` / `diagnose` | Active bounded predictive-state revision and hypothesis discrimination; [guide](docs/revision.md) |
| `discover_boundaries` / `boundaries.from_memory` | Enumerate candidate product cuts and compare intervention policies; [guide](docs/boundaries.md) |
| `discover_memory` | Infer latent predictive states, detect observation-only state failures, compare models and propose bounded diagnostic experiments; [guide](docs/memory.md) |
| `discover_grammar` | Discover canonical words, rewrite rules and possible outcomes from transition observations; [guide](docs/grammar.md) |
| `Engine.observe` / `history` | Persistent evidence and provenance |
| `Engine.audit` | Eliminate inconsistent deterministic hypotheses, preserve ambiguity, recommend discriminating queries |
| `Engine.probe` / `causal_report` | Record matched interventions, expose coverage and candidate reciprocal groups |
| `operation_roles` | Exact automorphism orbits, associativity and identity elements for operations of up to seven symbols |
| `reflexive_predictions` | Classify consistent public point predictions in a supplied finite response map |

The [relational engine guide](docs/relational.md) specifies the inputs, guarantees and limitations.

The [integrated perspective benchmark](docs/perspective.md) combines these modules to test operational channel alignment, including ambiguous and unmatched cases. It is not a self-discovery API.

The [anonymous structural-role benchmark](docs/anonymous_roles.md) tests distributed self-location limits, temporary access markers and role changes without a globally privileged process. It is a research control, not an identity API.

The [operational agency and matched-memory benchmark](docs/agency_memory.md) searches compact action-effect representations and checks recoding and ablation controls. It distinguishes task-relevant information from an inferred self.

The [relational continuity benchmark](docs/relational_continuity.md) distinguishes invariant snapshot structure from measured temporal transport under local binary recodings. It is a research control, not an identity criterion.

The [mutable interpretation benchmark](docs/mutable_interpretation.md) compares changing symbolic codebooks with immutable transition laws and tests whether their hidden modifications can be identified. It is a research control, not a new runtime feature.

The [interpretation scaling benchmark](docs/interpretation_scaling.md) compares explicit transition enumeration with two compact implementations and measures resource tradeoffs. It makes no claim of irreducible recursion.

## Existing scientific and adaptive tools

The previous engine remains available for applications requiring persistent commitments, quantitative prediction, calibrated inference, bounded experimental design or viability planning. These are optional tools, not assumptions of the new entry point.

- [Commitment storage](docs/commitments.md)
- [Adaptive modelling](docs/adaptive.md)
- [Scientific inference](docs/science.md)
- [Robust experimental design and calibration](docs/critical.md)
- [Viability modelling](docs/viability.md)

**Migration from 4.x:** `Identity.self_model.profile()` now returns `None` if no profile has been explicitly formed. `who_am_i()` and `choose()` require an existing profile; they no longer silently instantiate a personality. Existing stored profiles remain readable. For applications intentionally using configured priorities, call `form(name, purpose, priorities)` explicitly. Back up databases before upgrading. The new relational ledger uses its own table; it does not automatically reinterpret old events.

## Scope

RID is substrate-neutral at the level of its formal models: evidence can come from computational, biological or other processes. It does not establish that every implementation with the same description is causally equivalent, that structural significance is subjective meaning, that reciprocal groups constitute a self, or that any process is conscious. Model families, observable coordinates and admissible interventions remain host-supplied. RID exposes the limits of the evidence rather than silently resolving them.

## Development

```sh
python -m pip install .
python -m unittest discover -v
python -m examples.relational_lab
python -m examples.grammar_lab
python -m examples.memory_lab
python -m examples.boundary_lab
python -m examples.revision_lab
python -m examples.publication_lab
python -m examples.epistemic_lab
python -m examples.perspective_lab
python -m examples.anonymous_roles_lab
python -m examples.agency_memory_lab
python -m examples.relational_continuity_lab
python -m examples.mutable_interpretation_lab
python -m examples.interpretation_scaling_lab
```

Created by **Lloyd Christopher Smith**. [MIT licence](LICENSE).

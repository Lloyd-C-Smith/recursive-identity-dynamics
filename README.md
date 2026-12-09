# RID — Recursive Identity Dynamics

**A substrate-neutral computational research engine for the emergence of relational structure and observer-like organisation.**

RID investigates what can be derived about a system from its interactions, evidence and constraints, without assuming a privileged self, identity token, persona or intrinsic objective. It is an embeddable Python library and reproducible experimental testbed, not an autonomous observer or a theory of consciousness.

The research question is whether observer-like organisation and the relational structures it encounters can arise from a common causal substrate. The current package provides finite inference tools and controlled benchmarks; it does not yet implement a unified causal dynamics runtime or establish the proposed derivation.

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
    print(engine.audit(models)["diagnostics"])  # ['diagnose']

    # Independently obtained evidence supplied by the host.
    engine.observe("diagnose", "b")
    print(engine.audit(models)["compatible"])  # ['reversing']
    print(engine.causal_report("lab")["identity"])  # not_determined

print(reflexive_predictions({"a": "b", "b": "a"}))
# {'fixed_points': [], 'status': 'impossible'}
```

Use a file path instead of `":memory:"` to retain evidence across sessions. A storage namespace is not an individual. A fixed point is not a self. A causal cycle is not consciousness.

## Computational tools

| Module | Purpose |
| --- | --- |
| [Relational evidence](docs/relational.md) | Record observations and matched interventions, test supplied interpretations, compute exact symbolic roles and reflexive consistency |
| [Grammar](docs/grammar.md) | Infer compositional equivalences across compatible finite transition models |
| [Predictive memory](docs/memory.md) | Discover latent predictive states, retain ambiguity, choose diagnostic experiments |
| [Candidate boundaries](docs/boundaries.md) | Enumerate product decompositions and compare intervention policies |
| [Active revision](docs/revision.md) | Revise predictive states through bounded diagnostic experiments |
| [Publication](docs/publication.md) | Audit predictions that participate in the processes they describe |
| [Epistemic access](docs/epistemic.md) | Infer compatible information-access partitions and evaluate nested knowledge claims |

## Reproducible experiments

The standalone examples test specific hypotheses and include negative results and ordinary-computation controls. They are not additional runtime APIs.

| Benchmark | Question |
| --- | --- |
| [Perspective](docs/perspective.md) | Can local operational channels be aligned with external observations? |
| [Anonymous roles](docs/anonymous_roles.md) | What structural distinctions are locally accessible without a privileged node? |
| [Agency and memory](docs/agency_memory.md) | What action-relevant information is necessary under matched memory constraints? |
| [Relational continuity](docs/relational_continuity.md) | What survives local recoding and changing relations? |
| [Mutable interpretation](docs/mutable_interpretation.md) | Can changing symbolic mappings be distinguished from a fixed transition law? |
| [Interpretation scaling](docs/interpretation_scaling.md) | How do matched explicit and compact implementations compare in resource use? |

## Research contract

The current inference engine receives host-supplied evidence, model families and admissible interventions. It exposes ambiguity, missing evidence and contradictions rather than silently selecting an interpretation. Structural roles, reciprocity, persistent registers and predictive states do not establish a self. A changing interpreter may be behaviourally equivalent to an ordinary fixed-law machine. Software regression tests do not validate a physical or philosophical theory.

The next research direction is a shared causal runtime with explicit locality and finite resources, endogenous organisation and information channels, changing observation-to-action relations, and intervention-based comparisons against capacity-matched ordinary controllers. Candidate observer properties should be measured, not assigned. This is a research objective, not an implemented capability or demonstrated necessity.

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

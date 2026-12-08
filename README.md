# Recursive Identity Dynamics (RID)

### Identity, observerhood and the emergence of invariance

**What persists through change, what makes that persistence causally significant, and how can an observer establish the difference?**

Recursive Identity Dynamics (RID) is an interdisciplinary computational and theoretical research programme investigating the emergence, maintenance and limits of invariance within dynamical systems.

Its organising hypothesis is that identity can be understood as the persistence of causally significant organisation through transformation, rather than the preservation of a fixed object, representation or label. The research asks when a system's representation of itself becomes part of the dynamics that sustain it, and how observers within a system can distinguish genuine invariants from contingent stability.

This motivates a broader investigation into observerhood, objectivity, causal geometry and physical symmetry. A shared research question does not imply a shared mechanism: the connections between these domains must be established, not assumed.

[Research agenda](RESEARCH.md) · [Software guide](docs/software-4.2.md) · [Research reproducibility](research/README.md) · [Manuscript roadmap](papers/README.md) · [Changelog](CHANGELOG.md)

## Foundational questions

- What distinguishes a persistent individual from a temporary arrangement?
- When does a representation of self become causally relevant to the system's own persistence?
- What distinguishes genuine invariance from stable behaviour under a limited set of interventions?
- What can an observer establish from inside the dynamics it observes, and what remains unidentifiable?
- Can relational dynamics generate effective distance and geometric structure without presupposing spatial coordinates?
- Under what conditions can relativistic behaviour and universal physical symmetries emerge and remain stable?

## Research programme

| Strand | Central problem |
| --- | --- |
| **Identity and organisational persistence** | Identify the structures and processes that maintain functional continuity through changes of state, representation and environment. |
| **Endogenous observerhood** | Understand self-modelling, prediction, intervention and revision by systems participating in their own environment. |
| **Objectivity and identifiability** | Separate what evidence establishes from what merely fits an observer's model; quantify the consequences of incomplete access and instrument uncertainty. |
| **Emergent causal geometry** | Investigate which relational and signalling processes can support operational distance, propagation laws and effective geometry. |
| **Invariance and physical symmetry** | Determine the conditions under which effective symmetries arise, withstand perturbations and interactions, and apply across sectors. |

These strands constitute a research agenda, not a derivation of one domain from another.

## Computational implementation

**Current implementation: RID 4.2 — The Viable Self.**

The embeddable Python engine provides a concrete research instrument for persistent identity, adaptive self-models and bounded scientific inference.

It connects observation, memory, prediction, intervention and revision in a persistent feedback loop. A host supplies measured states, candidate explanations, permitted experiments and resource constraints. The engine compares models, exposes ambiguity, recommends experiments and retains the evidence behind its recommendations.

Implemented capabilities include:

- Persistent identities, commitments and auditable evidence histories.
- Adaptive self-models and state-conditioned learning and prediction.
- Matched causal interventions and dependency analysis.
- Controlled model revision and competing nonlinear response models.
- Resource-constrained, decision-directed experimental planning.
- Observational equivalence, identifiability and robust inference.
- Calibration bounds under specified instrument uncertainty.
- Survival-relevant state abstraction, finite-horizon planning and independent holdout audits.

The implementation is advisory. The host defines failure, available actions and measurements, and approves and executes every action. The model families and statistical guarantees are explicitly bounded. The software neither grants itself permissions nor overrides shutdown.

## Install and run

Python 3.10 or later; the SDK has no third-party runtime dependencies.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

Start with the [critical observer example](examples/critical_observer.py), which demonstrates why routine observations may fail to distinguish competing explanations and how an informative reference experiment can resolve a bounded ambiguity.

From a local clone:

```shell
python -m pip install . -r requirements.txt
python -m unittest discover -v
python -m examples.critical_observer
python -m examples.scientific_self
```

Use the [software guide](docs/software-4.2.md) for a runnable quickstart, API reference, benchmark comparisons, assumptions and compatibility notes.

## Scientific methodology

RID distinguishes philosophical hypotheses, mathematical results under explicit assumptions, controlled computational findings and empirically validated claims about physical reality.

The programme prioritises reproducibility, controlled comparisons, independent validation, explicit falsification criteria, competing explanations and the preservation of negative results. Internal coherence, agreement and predictive success in a restricted model are not sufficient by themselves to establish a physical law.

In particular, reproducing a target symmetry is not equivalent to explaining its origin or demonstrating its stability under all relevant interactions.

## Current research status

The software and its regression cases are present in this repository. The parallel theoretical investigations into causal geometry and physical symmetry remain a developing research track. Candidate results from exploratory work require their own assumptions, derivations, code, tests and independent checks before being treated as repository-verified findings.

RID does not presently claim to establish consciousness, derive spacetime from first principles, select three spatial dimensions, recover universal interacting Lorentz symmetry, or explain the physical value of the speed of light. It does not claim that belief alone changes external physical laws.

The objective is to determine which mechanisms are sufficient, which are necessary, and where proposed explanations fail.

## Documentation and source

| Resource | Purpose |
| --- | --- |
| [Research agenda](RESEARCH.md) | Research questions, candidate mechanisms, limitations and falsification criteria. |
| [Software guide](docs/software-4.2.md) | Complete technical overview of RID 4.2, including its inherited 4.1 capabilities. |
| [Viable self](docs/viability.md) | Finite Markov abstraction, survival planning and statistical guarantees. |
| [Critical observer](docs/critical.md) | Robust inference, identifiability and experimental design. |
| [Scientific self](docs/science.md) and [adaptive self](docs/adaptive.md) | Scientific and adaptive APIs. |
| [Standing commitments](docs/commitments.md) | Commitment and persistence semantics. |
| [Original research foundations](docs/research.md) | Symbolic and control experiments, including the deliberately privileged self-token. |
| [Research workspace](research/README.md) and [paper roadmap](papers/README.md) | Reproducibility standards and prospective manuscripts. |
| [Source](rid_identity/) · [Tests](tests/) · [Examples](examples/) | Implementation and regression evidence. |

## Authorship and citation

Created by **Lloyd Christopher Smith**.

[MIT licence](LICENSE) · [Original software citation on Zenodo](https://doi.org/10.5281/zenodo.21131741)

The original software citation should not be interpreted as a publication or independent validation of the subsequent theoretical research.

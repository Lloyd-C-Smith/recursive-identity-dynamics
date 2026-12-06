# MIRROR

### Recursive Identity and Observer Dynamics

**Identity as an attractor. Observation as participation. Reality as a problem of recursive organisation.**

What if identity is not a thing that survives change, but the organisation of change around an invariant? What if an observer is not fundamentally outside the world it describes, but a process within that world whose representations participate in its subsequent evolution?

MIRROR is an ambitious research programme investigating these questions through philosophy, dynamical systems and computational experimentation. Its existing implementation, **Recursive Identity Dynamics (RID)**, is a laboratory for symbolic persistence under memory, reinforcement, competition, decay and constraint.

## The radical thesis

MIRROR proposes that identity is better understood as a dynamically maintained organisation than as an immutable substance. A system can change its constituent states while preserving a pattern that structures its future transitions.

The deeper conjecture is that recursive self-representation can become an organising force: a system's representation of itself may help determine what that system subsequently becomes.

This opens a research programme extending from symbolic identity to endogenous observerhood, reciprocal modelling and the relationship between representation and reality. These are hypotheses to investigate, not discoveries already established by the software.

## MIRROR and RID

**MIRROR** — Meta-Interpreter for Recursive Representation and Observer Re-binding — names the broader theoretical programme. Observer re-binding refers to updating the correspondence between a system's self-representation and its changing state.

**RID** is the existing computational model. The original source directory, class names and repository address are retained.

## The self as a privileged attractor

RID deliberately privileges the symbol `self`. This is an architectural choice, not an accidental defect. Symmetry breaking, initial conditions and inductive biases are legitimate ingredients of dynamical systems.

The experiment is not intended to demonstrate that a system invents the concept of self from nothing. It investigates how a designated candidate acquires strength, contextual breadth, dominance and persistent commitment through repeated updates.

A privileged candidate and a dynamically maintained attractor are conceptually distinct. The former specifies a bias; the latter concerns the resulting dynamics. Privileging a candidate does not by itself demonstrate an attractor, nor does it preclude one.

The ambitious question is whether recursive reinforcement can produce a regime in which identity becomes an organising constraint on subsequent interpretation, rather than merely a surviving label.

## A dynamical research framework

As a proposed abstraction, let the internal state be x, the incoming stimulus be u, and the self-representation be s. A coupled system can be expressed as:

```text
x(t+1) = F(x(t), s(t), u(t))
s(t+1) = G(s(t), x(t), u(t))
```

The important possibility is a feedback relation: the system updates its representation of itself, and that representation influences the system's future organisation.

An identity attractor, in the stronger dynamical sense, would be an invariant or recurrent set with a basin of attraction and measurable recovery after perturbation. In a stochastic or time-dependent system, the appropriate notion of stability must be specified accordingly. A dominant token or a commitment event alone is not proof of such an attractor.

This abstraction describes the research target, not a claim that the current implementation realises every component of it.

## Beyond identity: the observer within reality

MIRROR explores a progression of increasingly ambitious questions:

- **Identity:** Can continuity of organisation persist despite changes in constituent states?
- **Recursive self-modelling:** Can a representation of the system become causally important to its own persistence?
- **Endogenous observation:** Can an information-registering process model its environment while accounting for its own participation in that environment?
- **Reciprocal modelling:** Can interacting observers jointly generate stable relational structures through mutual representation and action?
- **Ontology:** To what extent are the structures available to an observer shaped by the interplay between external constraints and recursive interpretation?

The last question motivates a speculative view of reality as an interplay between constraint and interpretation. It does not imply that belief alone changes external physical laws. Internal coherence and external accuracy remain distinct; the environment constrains which interpretations succeed.

The programme also asks whether recursive organisation could illuminate the functional prerequisites of consciousness. It does not equate symbolic stability with subjective experience.

## The computational model

RID makes recursive symbolic stabilisation inspectable. On each iteration, the existing model:

1. Tokenises an incoming stimulus and stores a symbolic memory trace.
2. Updates a directed, typed graph of symbol relations.
3. Tracks token frequency, context, reinforcement, competition and decay.
4. Infers simple rule-based goals and applies recent-memory pressure to interpretation.
5. Computes operational coherence and integrity scores and checks graph-based contradictions.
6. Evaluates whether the designated candidate meets the conditions for stable commitment.

In the current implementation, `self` is the sole eligible invariant. Its commitment gate requires a minimum number of turns, leadership over configured competitors, sufficient strength and margin, contextual diversity, integrity, an allowed stabilisation mode and persistence across consecutive evaluations.

The architecture uses hand-designed vocabulary, rules, scoring functions and thresholds. Stimulus distributions change over a run, and additional late-phase pressure favours `self`. Meanings are stored or templated descriptions rather than learned semantic representations. Coherence, integrity, binding and contradiction are operational metrics.

A successful lock establishes that the configured commitment criteria were met. Whether the resulting dynamics exhibit robust attraction, functional self-modelling or causal organisational persistence remains an empirical question.

## The experimental frontier

The next stage is not necessarily to remove the self bias. It is to understand what the biased architecture actually does.

| Research question | Proposed test |
| --- | --- |
| Does identity recover after disruption? | Perturb symbolic strengths and memory; measure recovery and failure rates. |
| Is dominance robust or externally sustained? | Vary reinforcement and late-phase pressure; compare persistence after pressure is withdrawn. |
| Does recursion contribute beyond bias? | Compare matched systems with and without recursive feedback while retaining the same initial privilege. |
| Is identity organisational rather than lexical? | Relabel the designated candidate and test preservation of functional relations. |
| Does self-representation make a causal difference? | Intervene on its informational content and feedback pathways; measure specified organisational outcomes. |
| Can observers co-organise? | Extend the architecture to interacting systems with reciprocal models and controlled coupling. |

These are proposed experiments, not reported results. They should be evaluated across controlled seeds, matched input histories and explicit stability metrics.

The goal is to distinguish imposed persistence, dynamically maintained identity and functional self-representation — and to discover where one becomes another.

## Run the existing model

From the repository root, with Python 3 available:

```bash
python -m pip install PyYAML
python recursive_identity_dynamics/recursive_identity_dynamics.py
```

The default driver performs **5,000 updates**, prints periodic state information and writes (or replaces) `summary.json` in the current working directory. When launched from the repository root as above, that output is separate from the historical summary stored inside `recursive_identity_dynamics/`.

The driver reads an optional `config.yaml` from the current working directory and falls back to an empty configuration when the file is absent. Inputs are stochastic, so results can differ between runs unless randomness is controlled.

## Implementation map

All modules below are in [`recursive_identity_dynamics/`](recursive_identity_dynamics/).

| Module | Responsibility |
| --- | --- |
| `recursive_identity_dynamics.py` | Update loop, stimulus generation, integration and summary export |
| `tokenizer.py` | Lowercase tokenisation and filtering |
| `interpreter.py` | Token biasing, fixed symbolic definitions, relation extraction and rule-based goals |
| `memory.py` | Event traces and recent symbolic pressure |
| `meaning_store.py` | Frequency, context, reinforcement, decay, dominance and invariant storage |
| `symbol_graph.py` | Typed directed graph, implication closure and cycle detection |
| `contradiction_engine.py` | Graph-based contradiction checks |
| `goal_loop.py` | Goal tracking and coherence scoring |
| `self_model.py` | Stabilisation state, binding strength and commitment gate |
| `integrity.py` | Bounded operational integrity score |
| `integrity_filter.py` | Rule-based intervention checks |
| `observer.py` | Event recording and locked-invariant notifications |

## Authorship and citation

Created by **Lloyd Christopher Smith**.

The existing software citation is retained under the original RID title:

> Lloyd Christopher Smith. (2026). *Recursive Identity Dynamics* (Version v1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.21131741

The MIRROR project identity does not change the title of that historical software citation.

## Licence

See [LICENSE](LICENSE).

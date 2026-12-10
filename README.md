# RID — Recursive Identity Dynamics

**What is an observer, if the observer is not a primitive?**

RID is a computational research programme investigating the emergence, transformation and continuity of observational organisation from causal interactions. It starts with interacting processes, finite information and transformation laws rather than a privileged self or a prescribed observer boundary.

The central question is whether an observer can be characterised independently of its particular physical implementation, through the historically conditioned relationships that determine its capacity to encounter, distinguish and interpret reality. RID investigates not merely how history changes a system, but how its interpretation of history changes the conditions of subsequent observation.

**Experimental alpha 8.0.0a1.** The runtime and exact finite inference tools investigate operational capacity, recursive interpretation, resource-bounded grounding, self-constitution, causal inheritance, perspective, reciprocal integration and causal abstraction. They preserve ambiguity and counterexamples instead of declaring a unique observer. No result identifies phenomenal consciousness or establishes a unique subject boundary.

## The problem

Most descriptions begin by making a distinction: there is a system, an observer, an environment, an observable, a frame of reference. But what makes a collection of changing processes an individual? What makes a distinction available to that individual? What allows information to retain its operational significance when the organisation through which it is interpreted changes?

A name, a persistent identifier or a privileged token is already an answer to a question we want to investigate. RID begins earlier.

The working hypothesis is that identity is not necessarily an invariant object but may be a continuity of causal organisation across transformations. An operational observer would then be a candidate organisation in which access to information, interpretation and the maintenance or revision of that organisation are causally interdependent. This is a research hypothesis, not a definition imposed on the substrate.

A parallel question concerns the observed: what relational structure is accessible through finite local interactions? Can effective distance, causal order and invariants be recovered from interactions rather than assigned as geometric coordinates? RID investigates these questions together, using common models and explicit intervention controls.

## Mathematical starting point

Let a finite set of local processes carry states $x_i \in S$ and interact along a potential relation $E$. Each state determines an emission $e(x_i)$ and an offer $g(x_i)$. A potential relation becomes active when the two nonzero offers agree. A process receives only an unordered histogram $H_i$ of messages from its active neighbours.

The current runtime implements the common local law

$$x_i(t+1)=F(x_i(t),H_i(x(t)))$$

for selected processes, with unselected states unchanged. The schedule, interaction support, alphabets and law are supplied. Vertex indices and the simulator's step counter are bookkeeping rather than information available to the processes. The active relation changes with the state.

For maximum potential degree $D$, message alphabet size $Q$ and local state alphabet size $N$, the possible inboxes number

$$|\mathcal H|=\binom{D+Q}{Q},\qquad |S|=N.$$

Fixed-length local-state and inbox indices therefore require $\lceil\log_2 N\rceil$ and $\lceil\log_2 |\mathcal H|\rceil$ bits respectively. These bounds make information constraints explicit rather than attributing an unlimited memory or world model to a process.

Two properties follow directly: the dynamics are equivariant under consistent relabelling of vertices, and a matched initial intervention cannot propagate farther than one potential edge per snapshot update. These are properties of the model, not assumptions about the geometry of the physical world.

To examine candidate organisation, RID perturbs one local state while holding the law and activation schedule fixed. If $x$ and $x'$ are the resulting trajectories, it measures

$$\tau_{ij}=\min\{t:x_j(t)\ne x'_j(t)\}$$

for an intervention at $i$, where absence of a detected difference within the horizon remains unknown. Repeated interventions define a context-specific directed response relation. Reciprocal groups, transport, latency, recovery and the information necessary for a response are measurable quantities; whether they yield a sufficient criterion of individuation is an open research question.

The decisive distinction is between an organisation that can be described by an external investigator and an organisation whose access to and interpretation of information participates in its own dynamics.

## Run RID

Python 3.10 or later; no third-party runtime dependencies.

~~~sh
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
~~~

~~~python
from rid_identity import LocalLaw, World, matched_probe, response_graph

law = LocalLaw.compile(
    states=2, messages=2, max_degree=2,
    emit=lambda s: s,
    offer=lambda s: 1,
    update=lambda s, inbox: int(bool(s or inbox[1])),
)

world = World(law, 4, ((0, 1), (1, 2), (2, 3)))
probe = matched_probe(world, (0, 0, 0, 0), {0: 1}, 3)

print(probe.first_difference)   # (0, 1, 2, 3)
print(response_graph(world, (0, 0, 0, 0), 3)["reciprocal_groups"])
# ((0, 1, 2, 3),)
~~~

This is a calibrated signal-spread model. The same runtime can execute finite laws with changing active links, changing local decoding state, or asynchronous activation schedules. It provides immutable traces, matched counterfactual probes, explicit capacity bounds and exhaustive finite response analysis.

From a repository checkout, run the integrated constructed experiments:

~~~sh
python -m examples.causal_lab
~~~

| Experiment | What it isolates |
| --- | --- |
| Gated repair | Link regeneration, recovery dependent on correct information, isolated and wrong-message controls |
| Prospective interpretation | Retaining a cue about a future change in decoding; final-token-only and same-alphabet cue-blind controls |
| Operational distance | Supplied support, active connectivity and measured intervention latency under different schedules |
| Exhaustive local-law family | Search all 256 binary two-process laws and gate assignments for coupling-dependent repair |

These are intentionally small calibration cases. The roles, laws and potential graph are supplied; the question of spontaneous organisation under a broader independently justified law family remains to be tested.

[Runtime specification, proofs, experiments and limits](docs/dynamics.md)

## Scientific instrumentation

RID also provides finite inference tools that operate on observations and matched interventions, without assuming a privileged identity. The causal runtime and these tools are complementary.

| Module | Function |
| --- | --- |
| [Relational evidence](docs/relational.md) | Evidence ledger, intervention reports, exact symbolic symmetries, reflexive consistency |
| [Grammar](docs/grammar.md) | Compositional equivalence across finite transition models |
| [Predictive memory](docs/memory.md) | Hidden-state discovery and observational ambiguity |
| [Candidate boundaries](docs/boundaries.md) | Product decompositions and intervention policies |
| [Active revision](docs/revision.md) | Bounded model discrimination and revision |
| [Publication](docs/publication.md) | Predictions that participate in the dynamics they describe |
| [Epistemic access](docs/epistemic.md) | Compatible access partitions and nested knowledge |

The accompanying reproducible [perspective](docs/perspective.md), [anonymous-role](docs/anonymous_roles.md), [agency-memory](docs/agency_memory.md), [continuity](docs/relational_continuity.md), [mutable-interpretation](docs/mutable_interpretation.md) and [scaling](docs/interpretation_scaling.md) benchmarks preserve both successful constructions and counterexamples. In particular, finite mutable symbolic rules can be represented by fixed transition laws on joint state. A stronger claim must survive equivalent ordinary implementations, matched capacity and appropriate interventions.

## Observer research: historically conditioned capacity

The observation interface and admissible interventions define what a finite system can distinguish. RID now separates present capacity from the all-word profile of its possible future capacity transformations.

| Module | Computational instrument |
| --- | --- |
| `capacity` | Compare deterministic channels; minimise prospective capacity profiles |
| `interpretation` | Bind historical actions to outcomes, infer affine laws and provenance, compare sensors, diagnose under resource constraints |
| `constitution` | Search four-bit history-feedback roles, test recurrent exercise, analyse neutral repair and survival |
| `inheritance` | Test profile-preserving compression, recoverable historical subspaces, minimum supports and communication |
| `perspective` | Compare compensated sensorimotor bindings, compatible local roles, temporal access and history retention |
| `abstraction` | Construct exact intervention-preserving quotients, retain all minimal stable abstractions, connect them to `World` |

For example, two equally informative deterministic sensors can expose incomparable distinctions. A complete reciprocal transformation can erase every initial selector distinction; a different external contrast can preserve two.

~~~python
from rid_identity import compare_channels, historical_transport, minimal_abstractions

assert compare_channels((0, 0, 1, 1), (0, 1, 0, 1)) == "incomparable"
assert historical_transport((2, 5, 2), (7, 7, 7)) == (3, 2, 1, 0)
maps = tuple(tuple(x ^ a for x in range(4)) for a in (1, 2, 3))
assert len(minimal_abstractions(4, maps)) == 3
~~~

[Mathematical specification, API examples, and research limits](docs/observer_organisation.md)

## Grounded historical routing

The [Gate 14 benchmark](docs/grounded_routing.md) connects physical action/outcome records to future channel selection. A fixed dual-rail circuit records eight interactions, retains every compatible affine routing law, and uses the resulting hypothesis bank to operate a switch in four held-out contexts. The target and nuisance paths each expose one bit; their observation partitions are incomparable.

~~~sh
python -m examples.grounded_routing_lab
~~~

Matched controls scramble and restore historical pairings, perturb records after learning, clamp or transplant the learned state, and test ambiguous histories and a changed environment. The circuit accounts for initialized data and scratch cells, retained garbage and one execution token per scheduled event. `RailGate`, `RailCircuit` and `RailRun` provide the reusable execution layer.

This is a constructed ordinary adaptive controller with supplied wiring, clock, hypothesis family and maintenance rule. Occupation conservation is not a thermodynamic energy model. The channel comparison concerns the first readout, before maintenance feedback; it does not establish a new all-word capacity or select an observer.

## Revision and repair

The [Gate 15 experiment](docs/adaptive_access.md) connects ongoing operation to the availability of its own diagnostic records. A hidden change alters a useful coupling; feedback consists of recorded changes in the apparatus's reserve. A depleted or disconnected recorder cannot supply a fresh record. Repair consumes a reserve permit and a spare component, and all source packets and record cells are allocated for one finite lifetime.

~~~sh
python -m examples.adaptive_access_lab
~~~

The six matched policies include frozen behaviour, open-loop alternation, revision and different repair strategies. Counterexamples separate survival from learning, show when repair harms operation, and retain uncertainty about physical causes even after successful recovery. `RailExchange` provides native conservative transfers, preserving ready-permit inventories at each event. The result is relative to the supplied plant, record timing and policy family; it does not establish an optimal controller or derive an observer.

## Constructive observation and prospective recovery

RID 8 adds a reusable, dependency-free reversible observation engine. It computes constructive binary readout spaces, synthesises partial or complete target functions, compiles shared-prefix reversible recording programs, constructs prospective reference conflict graphs, and searches support-separating adaptive diagnostic trees.

~~~sh
python -m examples.reversible_observation_lab
python -m examples.reversible_observation_lab --full-audit
~~~

The benchmark rebuilds the mathematical manuscript v0.3 results without a stored decision-tree certificate. In the supplied seven-site conservative ring, 258 completed transformations have 720 distinct prospective profiles under known positional reorderings. The projected constructive rank is 1,041; each known schedule supports all 64 signed functions of the six labelled preparations, but only 16 functions are uniformly constructible without knowing the schedule. The 26 prospective conflicts form a two-colour graph. One additional binary diagnostic resolves each of the 80 specified ambiguous recovery contexts.

The reconstructed trees identify the 720 schedules in at most ten terminal binary observations and their 258 labelled observational profiles in at most nine; both worst-case bounds are optimal by leaf counting. The shared-prefix compiler reduces mean counted complete-identification cost from 64,487.86 to 18,841.70 operations (70.78%). These are exact finite-model results, not universal hardware efficiency or a derivation of observerhood. The model family, readout, preparation semantics, reconfiguration and rollback are supplied. Resource costs and independent recorder noise are kept separate from binary-depth optimality.

[API, mathematical assumptions, reconstruction algorithms and reproduction instructions](docs/reversible_observation.md)

## Research direction

The objective is not to add an observer abstraction to a simulator. It is to investigate whether operational observer-like organisation can be selected by constraints of the dynamics themselves.

Locality, finite resources and maintenance dynamics remain candidates for independently constraining the intervention families and capacity signatures used by these abstractions. Gates 14 and 15 connect records to channel selection and resource-dependent maintenance of diagnostic access. Their task, hypothesis family and interface architecture remain supplied; ordinary adaptive control reproduces their behaviour. The remaining question is how organisations revise the hypothesis family or recording interface itself, and what distinct intervention predictions RID contributes. Exactness, survival and successful learning alone do not select a unique observer. Connections to effective geometry and phenomenology remain to be established.

## Development

~~~sh
python -m pip install .
python -m unittest discover -v
python -m examples.causal_lab
~~~

The CI workflow also executes the individual inference and research benchmarks. See the linked specifications for exact assumptions, scope and experimental procedures.

Created by **Lloyd Christopher Smith**. [MIT licence](LICENSE).

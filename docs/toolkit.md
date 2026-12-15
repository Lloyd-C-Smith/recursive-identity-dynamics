# Graph dynamics and inference tools

Start with the [research map](research.md) for the questions and [particle replays](access.md) to trace individual collisions. This guide covers the graph simulator, finite inference tools and reversible circuits. The models have different rules and observation interfaces. Run the examples from the repository root.

## The graph runtime

Let a finite set of local processes carry states $x_i \in S$ and interact along a potential relation $E$. Each state determines an emission $e(x_i)$ and an offer $g(x_i)$. A potential relation becomes active when the two nonzero offers agree. A process receives only an unordered histogram $H_i$ of messages from its active neighbours.

The graph runtime implements the common local law

$$x_i(t+1)=F(x_i(t),H_i(x(t)))$$

for selected processes, with unselected states unchanged. The schedule, interaction support, alphabets and law are supplied. Only the simulator sees vertex indices and the step counter. The active relation changes with the state.

For maximum potential degree $D$, message alphabet size $Q$ and local state alphabet size $N$, the possible inboxes number

$$|\mathcal H|=\binom{D+Q}{Q},\qquad |S|=N.$$

Fixed-length local-state and inbox indices therefore require $\lceil\log_2 N\rceil$ and $\lceil\log_2 |\mathcal H|\rceil$ bits respectively. These bounds specify the memory available for each update.

Renaming vertices consistently preserves the dynamics. A matched initial intervention travels at most one potential edge per snapshot update. This bound applies to the graph model.

To examine candidate organisation, RID perturbs one local state while holding the law and activation schedule fixed. If $x$ and $x'$ are the resulting trajectories, it measures

$$\tau_{ij}=\min\{t:x_j(t)\ne x'_j(t)\}$$

for an intervention at $i$, where absence of a detected difference within the horizon remains unknown. Repeated interventions define a context-specific directed response relation. Reciprocal groups, transport, latency, recovery and the information necessary for a response are measurable quantities. Whether they yield a sufficient criterion of individuation remains open.

The investigator can compare complete trajectories. A process can use only signals that reach it through the local update rule.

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

Run the following example from a checkout to compare four cases.

~~~sh
python -m examples.causal_lab
~~~

| Experiment | What it isolates |
| --- | --- |
| Gated repair | Link regeneration, recovery dependent on correct information, isolated and wrong-message controls |
| Prospective interpretation | Retaining a cue about a future change in decoding, with controls that ignore the cue |
| Operational distance | Supplied support, active connectivity and measured intervention latency under different schedules |
| Exhaustive local-law family | Search all 256 binary two-process laws and gate assignments for coupling-dependent repair |

These are intentionally small calibration cases. The roles, laws and potential graph come from the experimenter. Whether similar behaviour arises spontaneously under a wider family of laws remains open.

[Runtime specification, proofs, experiments and limits](dynamics.md)

## Scientific instrumentation

The inference tools use observed transitions and matched interventions. They can analyse data from the graph runtime or from an independent experiment.

| Module | Function |
| --- | --- |
| [Relational evidence](relational.md) | Evidence ledger, intervention reports, exact symbolic symmetries, reflexive consistency |
| [Grammar](grammar.md) | Compositional equivalence across finite transition models |
| [Predictive memory](memory.md) | Hidden-state discovery and observational ambiguity |
| [Candidate boundaries](boundaries.md) | Product decompositions and intervention policies |
| [Active revision](revision.md) | Bounded model discrimination and revision |
| [Publication](publication.md) | Predictions that participate in the dynamics they describe |
| [Epistemic access](epistemic.md) | Compatible access partitions and nested knowledge |

The [pairwise channel](perspective.md), [anonymous-role](anonymous_roles.md), [command memory](agency_memory.md), [continuity](relational_continuity.md), [mutable-interpretation](mutable_interpretation.md) and [scaling](interpretation_scaling.md) benchmarks preserve both successful constructions and counterexamples. In particular, finite mutable symbolic rules can be represented by fixed transition laws on joint state. A stronger claim must survive equivalent ordinary implementations, matched capacity and appropriate interventions.

## How history changes observational capacity

The observation interface and admissible interventions define what a finite system can distinguish. RID compares present capacity with the capacity after each possible sequence of inputs.

| Module | Computational instrument |
| --- | --- |
| `capacity` | Compare deterministic channels and minimise prospective capacity profiles |
| `interpretation` | Bind historical actions to outcomes, infer affine laws and provenance, compare sensors, diagnose under resource constraints |
| `constitution` | Search four-bit history-feedback roles, test recurrent exercise, analyse neutral repair and survival |
| `inheritance` | Test profile-preserving compression, recoverable historical subspaces, minimum supports and communication |
| `perspective` | Compare compensated sensorimotor bindings, compatible local roles, temporal access and history retention |
| `abstraction` | Construct exact intervention-preserving quotients, retain all minimal stable abstractions, connect them to `World` |

For example, two equally informative deterministic sensors can expose incomparable distinctions. A complete reciprocal transformation can erase every initial selector distinction. A different external contrast can preserve two.

~~~python
from rid_identity import compare_channels, historical_transport, minimal_abstractions

assert compare_channels((0, 0, 1, 1), (0, 1, 0, 1)) == "incomparable"
assert historical_transport((2, 5, 2), (7, 7, 7)) == (3, 2, 1, 0)
maps = tuple(tuple(x ^ a for x in range(4)) for a in (1, 2, 3))
assert len(minimal_abstractions(4, maps)) == 3
~~~

[Mathematical specification, API examples, and research limits](observer_organisation.md)

## Grounded historical routing

The [Gate 14 benchmark](grounded_routing.md) connects physical action/outcome records to future channel selection. A fixed dual-rail circuit records eight interactions, retains every compatible affine routing law, and uses the resulting hypothesis bank to operate a switch in four held-out contexts. The target and nuisance paths each expose one bit. Their observation partitions are incomparable.

~~~sh
python -m examples.grounded_routing_lab
~~~

Matched controls scramble and restore historical pairings, perturb records after learning, clamp or transplant the learned state, and test ambiguous histories and a changed environment. The circuit accounts for initialized data and scratch cells, retained garbage and one execution token per scheduled event. `RailGate`, `RailCircuit` and `RailRun` provide the reusable execution layer.

This is a constructed ordinary adaptive controller with supplied wiring, clock, hypothesis family and maintenance rule. The model tracks particle counts and leaves energy costs unspecified. The channel comparison concerns the first readout, before maintenance feedback. Later observations can change the accessible information.

## Revision and repair

The [Gate 15 experiment](adaptive_access.md) connects ongoing operation to the availability of its own diagnostic records. When a hidden coupling changes, the apparatus receives feedback through changes in its reserve. A depleted or disconnected recorder cannot supply a fresh record. Repair consumes a reserve permit and a spare component, and all source packets and record cells are allocated for one finite lifetime.

~~~sh
python -m examples.adaptive_access_lab
~~~

The six matched policies include frozen behaviour, open-loop alternation, revision and different repair strategies. Counterexamples separate survival from learning, show when repair harms operation, and retain uncertainty about physical causes even after successful recovery. `RailExchange` provides native conservative transfers, preserving ready-permit inventories at each event. The comparison is limited to the supplied plant, record timing and policy family.

## Constructive observation and prospective recovery

The reversible observation engine computes constructive binary readout spaces, synthesises partial or complete target functions, compiles shared-prefix reversible recording programs, constructs prospective reference conflict graphs, and searches support-separating adaptive diagnostic trees.

~~~sh
python -m examples.reversible_observation_lab
python -m examples.reversible_observation_lab --full-audit
~~~

The benchmark computes the results for the seven-site ring without a stored decision-tree certificate. In the supplied seven-site conservative ring, 258 completed transformations have 720 distinct prospective profiles under known positional reorderings. The projected constructive rank is 1,041. Each known schedule supports all 64 signed functions of the six labelled preparations, but only 16 functions are uniformly constructible without knowing the schedule. The 26 prospective conflicts form a two-colour graph. One additional binary diagnostic resolves each of the 80 specified ambiguous recovery contexts.

The reconstructed trees identify the 720 schedules in at most ten terminal binary observations and their 258 labelled observational profiles in at most nine. Both worst-case bounds are optimal by leaf counting. The shared-prefix compiler reduces mean counted complete-identification cost from 64,487.86 to 18,841.70 operations (70.78%). The savings apply to the operations counted in this finite model. The model family, readout, preparation semantics, reconfiguration and rollback are supplied. Resource costs and independent recorder noise are kept separate from binary-depth optimality.

[API, mathematical assumptions, reconstruction algorithms and reproduction instructions](reversible_observation.md)

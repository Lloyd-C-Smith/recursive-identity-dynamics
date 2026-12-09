# Causal runtime

## Research objective

RID separates a causal process from a description of that process. The experimental question is whether operational boundaries, continuity, selective information and interpretive dependence can be recovered from a common substrate, rather than supplied as properties of an agent.

The runtime starts with finite local processes, not subjects. Its instrumentation has access to the full simulated state; the processes do not. This distinction is essential.

## Formal model

A world consists of a finite undirected potential interaction graph G=(V,E), a finite state alphabet S, a finite message alphabet M, and a common deterministic local law. Each vertex has a state x_i in S. Integer vertex indices are bookkeeping; they are not inputs to the local law.

Each state has an emission e:S -> M and a channel offer g:S -> nonnegative integers. An edge {i,j} is active exactly when g(x_i)=g(x_j)>0. The equality gate is a supplied interaction law; the time-varying active graph follows from the evolving states. No edge outside E can form.

Let H_i be the multiset of messages received across the currently active incident edges, encoded as a histogram indexed by M. The local law is a total function F:S x H -> S, where H contains all nonnegative integer histograms of total count at most D, the maximum potential degree. There are binomial(D+|M|, |M|) such histograms.

For an activation set A_t, the update is

    x_i(t+1) = F(x_i(t), H_i(x(t)))   if i in A_t
             = x_i(t)                 otherwise.

All selected vertices use the same pre-update snapshot. A single selected vertex gives a local event; a full activation set gives parallel updates. The schedule is supplied and can be replayed. The step counter is a simulator coordinate, not a derived physical clock. The law is compiled to an immutable table; no runtime callbacks can access global state or accumulate unaccounted memory.

### Capacity

- A local state alphabet of size N requires ceil(log2 N) bits for a fixed-length index.
- A message alphabet of size Q requires ceil(log2 Q) bits per fixed-length message index.
- An inbox has at most binomial(D+Q,Q) distinct histograms; its index requires ceil(log2 binomial(D+Q,Q)) bits.
- Empty inboxes and multiplicities are observable. Channel gating can transmit information through the presence or absence of a message; the nominal message alphabet alone is not a bound on total information.
- These are representation bounds, not CPU, thermodynamic, total program storage or physical bandwidth measurements. The compiled table, simulator state and trace are external resources. A compiled law is capped at one million transition entries.

### Two exact structural properties

**Relabelling equivariance.** Under any bijection of vertex labels, transport the potential graph, initial states and activation schedule by the same bijection. Since incident message histograms and the common local law are unchanged under relabelling, each successor state is transported by that bijection. Induction establishes the property for every finite schedule. This does not identify an individual across changes in causal organisation.

**Finite propagation.** If two initial states differ only on a set U, their state differences after t snapshot updates are contained within graph distance t of U in the supplied potential graph. For the inductive step, a vertex outside that neighbourhood and all its neighbours have identical previous states in both runs. Its offer, inbox and update therefore agree, including under a shared partial activation schedule. A nonresponse may arise from gating, cancellation, scheduling or the selected intervention and does not imply an absence of causal paths.

## Interface

~~~python
from rid_identity import LocalLaw, World, matched_probe, response_graph

law = LocalLaw.compile(
    states=2, messages=2, max_degree=2,
    emit=lambda s: s, offer=lambda s: 1,
    update=lambda s, h: int(bool(s or h[1])),
)
world = World(law, 4, ((0, 1), (1, 2), (2, 3)))
p = matched_probe(world, (0, 0, 0, 0), {0: 1}, 3)
assert p.first_difference == (0, 1, 2, 3)
assert p.recovery_step is None
assert response_graph(world, (0, 0, 0, 0), 3)["reciprocal_groups"] == ((0, 1, 2, 3),)
~~~

World.run records states, active edges and activations in an immutable trace. Trace.link_events reports the active edges appearing and disappearing between stored frames. World.intervene substitutes selected states at a frame boundary. Matched probes alter only the initial state and replay exactly the same schedule and law. They report the first difference at each vertex, the affected sets and the first full state reconvergence. A first-difference latency is a context-specific operational measurement.

response_graph enumerates every one-vertex alternative initial state, subject to an explicit probe budget. A directed edge means that at least one such intervention produced a detected state difference within the horizon. Maximal nontrivial strongly connected components are candidate reciprocal organisations for that context. Membership is not a persistence or individuation criterion. The exhaustive analysis can become expensive as world size and state alphabet increase.

## Constructed experiments

Run: python -m examples.causal_lab

### Gated repair

Six states encode a three-phase protocol and a bit. A closed process becomes listening; a listener with an unambiguous incoming bit becomes active and retains that bit. A three-vertex path starts with active endpoints carrying the same bit, then its centre is reset to a closed state.

For either bit, both links disappear immediately after reset and reappear at the next update. The centre recovers its original active state after two updates. With the potential links removed it remains listening; with both source bits reversed it enters the wrong active state. The two reset states are identical, so recovery of the original bit across both cases requires discriminating information. This is a deliberately constructed copy-and-repair protocol. Initial phase roles, graph and local update family are supplied.

### Prospective interpretation

Twelve states encode a receiver waiting for a cue, a retained cue, an output bit, or the stages of a source. The source first transmits a flip bit f, then a coded token b XOR f. The receiver retains f and applies the corresponding decoding rule to the later token. All four (b,f) pairs are tested. Correct decoding is 4/4; the cue-blind controller uses the same state alphabet but ignores the cue and obtains 2/4. Exhausting the four binary maps of the final token alone gives a maximum of 2/4. An ordinary fixed transition law implements the successful controller. The result is information necessity in this supplied task and interface, not necessity of a special interpreter architecture.

### Operational distance

A two-state signal-spread law on an open path and ring provides a calibration where shortest potential-path distance equals the earliest detectable response under parallel updates. With a closed intermediate process, a potential path can exist but the same signal is not transmitted; a changed activation schedule can also delay response. These benchmarks separate supplied adjacency, active connectivity and measured causal latency. They do not derive a spacetime metric.

### Exhaustive local-law family

A binary local state, binary emitted message and degree bound one give three possible inbox histograms and six binary transition entries. Enumerate all 64 transition tables and all four binary offer assignments, for 256 configurations with identity emissions. For each, consider all four two-process initial states, retain fixed points, and test both single-bit disturbances at a horizon of three parallel updates. Count repairable cases and those for which neither disturbance can be repaired on the same two disconnected processes under the same local law. The counts are exact for this supplied family and horizon, not frequencies for arbitrary dynamics.

No deterministic law can repair both consensus fixed points from every single-bit disturbance: the disturbed initial state (0,1) is shared between the two target cases and has one deterministic trajectory, which cannot reach two distinct fixed points. The search checks this obstruction as well as producing concrete coupling-dependent repair witnesses. The fixed graph, alphabet, emission map, perturbations, gate family and fixed-point recovery criterion are all supplied.

## Next research gates

Replace supplied repair and decoding protocols with a family of independently justified dynamics. Test whether the relevant organisation forms from initial conditions without selecting its roles or interfaces in advance. Compare matched ordinary controllers, vary topology, activation and capacity, test transport across component replacement and recoding, and investigate operational geometry under those same constraints. Quantify failures and ambiguity rather than introducing a privileged observer class.

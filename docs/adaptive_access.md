# Gate 15: revision and repair under operational constraints

10 December 2026. Constructed exact finite-model experiment; not peer reviewed.

## Question and scope

Gate 14 connected recorded actions and outcomes to later physical channel
selection. The parallel constructive-access analysis also showed that successful
active calibration can leave physical causes unidentifiable. Both leave a
question about the continued availability of the diagnostic interface itself.

Here a controller learns from changes in its own reserve, encounters a change in
its coupling to the environment, and may have to repair the recorder through
which those changes become available. There is no externally delivered target
label. The controller must act before it necessarily knows why its observations
have changed or disappeared.

The experiment distinguishes three properties: continued operation, successful
adaptation, and identification of a physical cause. None is a definition of an
observer. The apparatus, coupling law, resource semantics, repair mechanism and
controller family remain supplied.

## Physical model

An environmental polarity `e` and an apparatus polarity `b` determine the useful
command `k = e XOR b`. An operation requires at least one ready reserve permit.
Command `a` consumes one permit. If the coupling matches, `a = k`, up to two
permits can be transferred from that round's finite source packet into the
reserve. With reserve capacity `C` and current reserve `r > 0`,

\[
r' = \begin{cases}
\min(C,r+1), & a=e\oplus b,\\
r-1, & a\ne e\oplus b.
\end{cases}
\]

Zero reserve prevents later operations and replenishment. An operation beginning
with one permit may spend it and then refill as part of that already initiated
transaction; intermediate zero is not premature death. A wrong final-permit
operation ends at zero and cannot subsequently record its own failure.

The recorder begins connected. Each record has an explicit validity bit, command
and before/after reserve fields. It is written only when the recorder is connected
and the post-operation reserve is nonzero. Missing records are erasures, not
observed failures. The controller's revision stage reads these archived fields,
not the raw hidden polarities, actual coupling flag or unrecorded reserve.

For a valid record, a decrease in reserve means the command failed; otherwise it
matched. The inferred useful command is the recorded command XOR that loss bit.
This inference is performed by circuit gates on the recorded reserve fields.
The controller does not receive a Python-computed answer.

Records arrive after operations. Repair does not additionally deliver a free
immediate reserve reading before the next command. Adding such an interface
would change the decision problem. The six policies are explicit comparisons,
not an exhaustive search for an optimal controller over all possible programs.

A successful warm-up under `e = b = 0` generates the first valid record and
changes an initially incorrect guess of one to zero. The same physical warm-up
occurs for every policy. The environmental polarity, apparatus polarity and
recorder connection may then change once. Eight subsequent operation slots form
the default finite horizon; no further hidden changes occur within that horizon.

## Repair and complete resource accounting

Repair consumes one reserve permit and one spare component. It can reconnect the
recorder, but paying the final reserve permit leaves no power to operate. A
zero-reserve repair attempt cannot resurrect the apparatus. The old component,
spent permits and unused source permits are retained in explicit cells.

One `RailCircuit` contains the complete lifetime. Every source packet, prospective
record, scratch cell, repair slot and execution token is allocated initially.
There is no repeated preparation of fresh resources between rounds. Ready permits
move between reserve, source and spent stores; clipping at capacity leaves excess
permits in their source packet. The circuit also preserves total dual-rail
occupation. Component inventory is audited separately from operating permits.

`RailExchange` swaps two complete dual-rail cells, optionally controlled by one
other cell. Transfers therefore preserve both ready-permit and component counts
at each primitive event. This matters: decomposing a logical swap into three
conditional flips preserves its endpoint but can temporarily duplicate a decoded
ready bit. The native exchange makes the intended inventory invariant explicit.
It retains the supplied bound of three data cells per computational event.

At capacity three and eight post-change rounds, the circuit contains 699 data
cells and 927 execution-token cells: 1,626 dual-rail cells, or 3,252 rails. Its
operating inventory begins with 21 permits, comprising three reserve permits and
two for each of nine operations including the warm-up. It has one connected
recorder component and one spare. These counts include unused and retained stores.

Comparisons at a fixed capacity and horizon use one compiled program with the
same storage and scheduled computational events. Prepared policy bits select
behaviour. The execution-token cost of unused branches is still paid; actual
operational permit expenditure on repair is an intended policy difference.
Comparisons between capacities deliberately change the resource configuration
and are not claims of equal memory across different capacities.

The computational clock allowance and the operating reserve are distinct. This
is an abstract resource model, not thermodynamic energy accounting or an
energetically closed organism. Supplied bounded-support gates do not derive a
spatial metric, the wiring, or the physical significance of continued operation.

## Policies

| Policy | Behaviour after the change |
| --- | --- |
| Frozen | Retains the route learned in the warm-up; ignores later records. |
| Alternating | Issues commands zero and one in alternation, independently of outcomes. |
| Revision | Updates the route from each valid action/reserve record. |
| Preemptive repair | Pays for repair before the first post-change operation, then revises. |
| Repair and repeat | After the first missing record, attempts repair once and retains the current route until a valid record permits revision. |
| Repair and switch | Uses the same repair trigger, but tries the opposite route immediately after that one repair request. |

Reactive repair is based on the previous record's validity and the controller's
own attempt history. The policy is not told whether the cause of missing feedback
is damage or depletion. The plant enforces reserve and spare availability without
exposing a hidden-state-dependent menu of enabled actions.

## Results and counterexamples

The following counts concern eight post-change operation slots and exclude the
successful warm-up. `k = 0` means the old command remains useful; `k = 1` means
the useful command changed. Survival means positive reserve after the finite
horizon, not infinite operation on finite source packets.

With an intact recorder and capacity two, revision survives either key and
achieves eight or seven successful couplings. Alternation also survives both,
with four successful couplings each. It never needs a diagnostic record.
Continued operation alone therefore does not establish learning or identification.

With a damaged recorder the policy differences are sharper:

| Capacity | Policy | Successful couplings for k=0 / k=1 | Survives k=0 / k=1 |
| ---: | --- | --- | --- |
| 2 | Alternating | 4 / 4 | yes / yes |
| 2 | Revision without repair | 8 / 0 | yes / no |
| 2 | Preemptive repair | 8 / 0 | yes / no |
| 2 | Repair and switch | 1 / 0 | no / no |
| 3 | Preemptive repair | 8 / 7 | yes / yes |
| 3 | Repair and repeat | 8 / 0 | yes / no |
| 3 | Repair and switch | 7 / 7 | yes / yes |
| 4 | Repair and repeat | 8 / 6 | yes / yes |

Repair is not automatically beneficial. At capacity two, repairing after a missing
record and then switching kills both effective-key cases; alternation survives
both without repairing. The controller cannot spend a permit on diagnostics and
assume it still has enough reserve to learn from a subsequent error.

At capacity three with a changed useful command, repair-and-repeat gives
`3 -> 2 -> 1 -> 0`: an unsuccessful operation, repair, then the same unsuccessful
operation. Repair-and-switch instead gives `3 -> 2 -> 1 -> 2`, after which valid
records support correct operation. If the useful command did not change, the
switch is initially wrong but one permit remains, allowing a valid record to
correct it. The action following repair and the repair's resource cost must be
considered together.

At capacity one, a wrong first operation depletes reserve before its failure can
be recorded. The two effective-key worlds have identical accessible histories
before that choice and require opposite commands. No first command can guarantee
continued operation under both. This is a conditional architectural limit, not
a theorem that all learning systems require a particular energy budget.

## Paid sham repair and causal attribution

The sham control consumes the same reserve permit and spare as genuine repair,
but fails to restore the recorder. Old and spare components remain physically
accounted for. It separates a benefit from restored feedback from a benefit
produced merely by changing the command.

For capacity three, a damaged recorder and repair-and-switch:

| Effective key | Genuine repair | Paid sham repair |
| --- | --- | --- |
| 0 | Seven successful couplings; survives | One successful coupling; depletes |
| 1 | Seven successful couplings; survives | Seven successful couplings; survives |

The changed-key case alone would misleadingly suggest that successful recovery
proved the recorder was repaired. The blind switch already chooses the useful
route in that case. The unchanged-key case exposes the actual contribution of
restored feedback: it provides the valid record needed to undo the wrong switch.

## Operation does not identify the physical cause

Every available coupling depends on the two hidden polarities through their XOR.
Pair `(e,b)` with `(e XOR 1,b XOR 1)`, keeping recorder damage, accessible initial
state and policy random choices fixed. Before any action the accessible histories
agree. If they agree at one step, the next action and repair request agree, their
physical coupling has the same effective key, and the reserve changes and newly
available records agree. Induction gives identical available transcripts.

The apparatus can therefore recover useful operation while being unable to tell
whether the environment or its own polarity changed. Under the stated uniform
four-cause prior, exact cause identification is bounded above by one half, even
with a fully informative operational history. This limit is relative to the
specified interfaces. A new intervention that independently accesses one hidden
polarity can break the symmetry and is not included in this gate.

## Reproduction and interpretation

```sh
python -m examples.adaptive_access_lab
python -m unittest discover -v
```

The replay checks 384 complete circuit lifetimes against a separately expressed
ordinary reserve-and-feedback recurrence. Its finite grid covers capacities one to four,
all four polarity-change pairs, connected and damaged recorders, six policies,
and genuine and sham repair. Regression tests audit full transcripts, resource
transfers, erased records, causal controls and conservation. The independent
ordinary recurrence predicts the same behaviour; there is no claimed computational
or empirical advantage over ordinary adaptive control.

The result strengthens a specific operational relationship: local consequences
can update a controller, those updates depend on an available recorder, and
maintaining that recorder itself consumes the resources required for future
operation. It also gives explicit counterexamples to equating survival with
learning, repair with benefit, or successful recovery with causal identification.

The task and hypothesis family remain fixed, and the one-bit routing estimate is
revised within that family. This experiment does not invent a new hypothesis
language or derive its own learning objective. Replacing an external target label
with a local reserve consequence does not derive semantic meaning or phenomenology.
Further work must distinguish genuine model revision from a new programmed
response, and test any proposed RID-specific prediction against a resource-matched
ordinary implementation.

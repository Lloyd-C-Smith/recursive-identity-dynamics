# Recovery and the value of access · C57–C84

Run `python -m examples.access_lab` from a checkout or import `rid_identity.access`. The [comparison example](../examples/compare_histories.py) reproduces the six C72 decision scores with `Experiment.decide`.

For the later studies run `python -m examples.observer_lab`. The [evidence guide](evidence.md) explains the longer particle runs, probability models and how to interpret a miss.

## What a replay checks

For each entry we compare 96 consecutive ordinary updates with a reference run of the C48 engine. The library replays those updates, verifies the labelled inverse at every tick and checks every reaction and the final occupancy digest. These are selected regression cases. The full checkpoint searches, viewers and statistical studies remain separate. A collision count includes reverse reactions and repeated contacts.

### C57–C72

| Study | Research question | Original experiment | Reactions |
|---|---|---|---:|
| C57 | Closing the loop | `torus/factorial.py` | 114 |
| C58 | The physics of a miss | `field/audit.py` | 33 |
| C59 | When reception changes its own conditions | `field/tests.py` | 24 |
| C60 | How history changes the use of history | `field/audit.py` | 36 |
| C61 | Which history counts? | `field/audit.py` | 36 |
| C62 | What has to come back? | `field/chain.py` | 21 |
| C63 | When the trace becomes necessary | `field/controls.py` | 36 |
| C64 | What history buys | `field/check.py` | 39 |
| C65 | When a miss changes the next signal | `field/gas.py` | 11 |
| C66 | When to revise | `bounds/audit.py` | 13 |
| C67 | When to spend | `field/cuts.py` | 18 |
| C68 | Who gets the next reserve? | `field/direct.py` | 25 |
| C69 | When a miss changes meaning | `field/check.py` | 7 |
| C70 | When to trust a miss | `field/checks.py` | 7 |
| C71 | What restores access? | `periodic/direct.py` | 102 |
| C72 | Can an organisation learn to keep observing? | `core/witness.py` | 60 |

The compressed JSON contains only data. Each seed is the occupied state immediately before a captured forward stream, reconstructed by applying the involutive collision to its post-collision state. Tick zero is local to that cut. A null shape denotes the plane. Event rows give tick, x, y and reaction. SHA-256 covers the encoded Python representation of the sorted final slots. No external scripts run on import.

### C73–C84

The [launch data](../rid_identity/checkpoints_73_84.json) give the initial state and a start tick. The table identifies the source of each selection in the corresponding research archive. Each row tests ordinary evolution in a periodic field. A replay of one window checks the implementation of the law. Claims about interventions, populations and decisions require separate tests.

| Study | Source selection | Size | Start tick | Reactions |
|---|---|---:|---:|---:|
| C73 · When to trust a return | `core/literal.txt`, selected sign field | 7 × 11 | 0 | 90 |
| C74 · Remembering while disregarding | `relay/witness.py`, original launch | 7 × 9 | 0 | 66 |
| C75 · What gets remembered? | `core/probe.py`, trial 16090, inert reserve 42 | 5 × 9 | 0 | 49 |
| C76 · When to reconsider | `relay/triad.json`, ordinary trajectory | 7 × 9 | 0 | 59 |
| C77 · When to test again | `proof/winding.py`, k = 3, r = 0 | 5 × 27 | 0 | 15 |
| C78 · The physical cost of curiosity | `proof/cycles.py`, P with two positive challenge signs | 3 × 5 | 120 | 25 |
| C79 · Learning from a mistake | `proof/field.py`, S1 with four positive challenges | 3 × 11 | 1,100 | 14 |
| C80 · When to trust a return | `relay/trio.py`, follow | 5 × 13 | 0 | 64 |
| C81 · Which memories to keep | `relay/paired.py`, first history | 5 × 13 | 0 | 60 |
| C82 · What a miss means | `relay/viewer.json`, first history | 5 × 17 | 64 | 41 |
| C83 · The price of finding out | `relay/histories.json`, first entry for 3587 | 5 × 13 | 320 | 31 |
| C84 · Another chance | `relay/permanent.json`, positive D0 and D7 | 3 × 3 | 0 | 84 |

Addresses use `x * height + y`. In a filled field `pair` gives the initial A and B signs at the origin, `positive` specifies positive D addresses and `inert` substitutes I for K. Sparse fields list the occupied addresses by track. The engine advances the declared number of ticks before recording. Event times returned by `replay` are relative to the window. SHA-256 covers the ASCII Python representation of the list of sorted event tuples and, separately, the sorted final occupied slots.

```python
from rid_identity.access import replay, spares

events = replay(78)
assert [120 + t for t, x, y, kind in events if kind == "two"] == [125, 173]
assert dict(spares(78).first_reads)[9] == 173
assert 9 not in dict(spares(78, omit=True).first_reads)
```

The [spare-particle comparisons](evidence.md#the-cost-of-a-contact) run from launch to labelled recurrence, as does the [C84 retry](evidence.md#another-chance). The C82–C84 reader calculations use [different setups](evidence.md#revising-a-preference) from the short periodic replays.

## C71 · A missed contact

The three-by-three example uses placement 64, word 256 and disabled slot 1. At tick two A moves from site 6 to 4 in exchange for U. The result maps fresh input addresses to their first read ticks after that challenge. Suppressing one encounter at tick seven delays recovery by twelve ticks. Suppressing either recruitment at tick five leaves only address 4 accessible. The stopping rule checks recurrence of physical tracks and the signal phase after edits. Tracer names cannot affect the dynamics.

## C72 · The cost of missing a trace

The seven-by-nine example allows a single change of outgoing front direction after contact eleven. Stop at the first reverse reaction, three additional fresh contacts or tick 252, whichever comes first. Both histories have identical local tracks and tracer origins at the turn. The two examples were chosen for opposing outcomes.

The separate table in `interventions.csv.gz` projects the C72 core sweep at width 7, height 9, K present and depth 11. Each of 3,744 eligible prefixes has a local state code, an eleven-bit sign history, a bit mask of L positions and two histograms. Each histogram counts eight equally weighted future completions by zero to three admissions. Group by the information allowed, sum each action's score within the group, then take the larger sum. Taking maxima first would give the reader extra knowledge.

| Allowed information | Mean further reads, numerator over 29,952 |
|---|---:|
| Native response or best local rule | 57,320 |
| Local and bit 11 of the trace mask | 61,320 |
| Local and the full trace mask | 64,456 |
| Sign history | 64,472 |

These bounds condition on reaching the turn. Counting unsuccessful preparations as zero additional reads gives a denominator of 589,824 per initial launch. The comparison grants the hypothetical reader access to the specified data. The physical cost of obtaining and acting on those data remains open.

Use `access_bounds("any")` for at least one additional read or `access_bounds("three")` for all three. The means and probabilities use the original sweep counts, so the installed package can recompute the decision comparisons without repeating the enumeration.

## Interpretation across checkpoints

C57–C60 distinguish a returned carrier from a useful update. An encounter may occur too late to influence construction. C61 corrects the auxiliary six-packet calculation from C60. The corrected aligned and reversed rates are 69.11621% and 68.38379%. C61–C64 distinguish replacement and repair from a net advantage. A fixed placement can avoid a problem the current creates. C65–C70 separate changing a direction from spending on that direction. Identical predictions can justify different expenditures. A strong fixed alternative remains essential. C71–C72 test whether the process can itself use the opportunity identified by a diagnostic.


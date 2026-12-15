# Historical access on a line or ring

Run `python -m examples.historical_access_lab` from a checkout. The lab asks two
questions. Can a reciprocal recording role vanish while the incoming distinctions
remain recoverable nearby? Can identical receiver histories conceal different
physical dependencies?

## Model

Each cell has binary slots S, L and R. A rule string encodes the permutation
of $S+2L+4R$ at each cell. After collision S stays, L moves one cell left and
R moves one cell right. The 36 permitted permutations preserve occupation of
each triple during collision. Inverse evolution undoes streaming before
inverting the local permutation. This is a different substrate from the
[two-dimensional countercurrent gas](countercurrent.md).

```python
from rid_identity.transport import Transport

world = Transport("02164357", period=61)
initial = world.state([(0, "S"), (0, "R"), (-1, "L")])
after = world.step(initial)
assert world.cell(after, 0) == (1, 0, 0)
assert world.inverse(after) == initial
```

Omit `period` to use finite support on the integer line. Use `state` to
prepare canonical slot addresses. Ring indices wrap and duplicate occupied
slots raise an error. Each `trace(state, ticks)` includes the initial frame.
An `exchange` swaps two slot values. On a ring, `balanced_flip` finds an
opposite value strictly farther from the receiver than the remaining ticks.
A difference can travel at most one cell per step, so that compensating
change cannot reach the receiver by the stated deadline. Availability of
the compensating slot is checked per preparation.

## C38 · Two records can fall silent together

The test chooses adjacent cells $i,j=i+1$ and asks whether $R_i,L_j$ are
copied into $R_j,L_i$ for every incoming pair, with the stationary bits
unchanged. Each old record must control the partner's ability to vary.
`reciprocal_contexts()` enumerates all 16 possible contexts
$(S_i,L_i,S_j,R_j)$ against the collision table. These local conditions
recover the C38 occurrence patterns on the two selected laws. This focused
replay uses the bond criterion discovered in the exploratory C38 study.
The original stronger search over all regions failed its destructive-cut
criterion. A bond satisfying this test alone need not acquire a second
fresh raw pair.

| Rule | Context | Appearances | Losses | Retentions | States with multiple bonds |
| --- | --- | ---: | ---: | ---: | ---: |
| `02164537` | (0, 0, 1, 1) | 192 | 192 | 64 | 32 |
| `04231657` | (1, 1, 0, 0) | 192 | 192 | 64 | 32 |

Each row enumerates all 4,096 four-cell states. Transition counts are for
one bond. The last column scans all bonds simultaneously. For example, the
first rule on state 325 (bits ordered S, L, R starting at cell zero,
least significant first) has two qualifying bonds exchanged by a half-turn
that fixes the complete state. A deterministic rotation-equivariant rule
cannot select just one of these bonds.

In every retention, swapping the two incoming values changes just the two
records at the next tick and destroys the role. Subsequently varying the
next inputs over all four settings gives **one** joint record response and
**four** distinct patterns across the six streamed collision outputs.
The swap conserves occupation. The four diagnostic inputs can differ in
occupation. Joint recoverability gives an analyst an inverse, with no claim
that the dynamics executes that decoder.

## C42 · Equal histories can hide different dependencies

On the 61-cell ring under `02164357`, each of the 32 words $(H,A,B,C,D)$
specifies 21 occupied slots. The lab preloads five raw bits, their distant
complements and a common background at tick −1. The stationary slot at zero
acquires $H$ at tick 0, $Q=HA+(1-H)B$ at 10, and $QC+(1-Q)D$ at 26.
The lab crosses all four choices of reversing the first and second stored
values immediately after their acquisition. Predictions use the edited
records. The simulator uses the local permutation throughout.

At tick 20 a matched copy exchanges $S_2$ with $R_1$. Every receiver bit
at every tick from −1 to 26 agrees across the original and exchanged
copies in all 128 comparisons. When $Q=0$, admission of $D$ nonetheless
depends on a particular vacancy upstream. The vulnerable slot is $L_2$
for $H=0$ and $R_2$ for $H=1$. After the exchange it is always $L_2$.
Separately reversing each of these slots distinguishes the final
stationary readings in 16 of 128 comparisons per challenge. These are
analyst interventions. The unperturbed run needs no external routing.

## C43 · When a difference becomes visible

The bypass actually moves occupation in eight nominal settings. On the
ring, their receiver traces first differ at ticks 87–97, after the
original observation deadline. On the integer line, with the complementary
bits moved to the far left, a supplied local exchange of $S_0,L_0$ at 21
retains $D$ at 26 and gives $D$ versus zero at 28. This separates four of
eight cases. The diagnostic precedes the arrival of $D$ at tick 25.
The two geometries and intervention schedules must be distinguished.
The comparison depends on the chosen intervention and the observation deadline.

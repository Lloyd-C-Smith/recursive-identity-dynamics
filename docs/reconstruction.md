# C56 · Can a received sign affect the next reconstruction?

Run the [coupled experiment](../examples/recursive_reconstruction_lab.py) from a checkout.

```sh
python -m examples.recursive_reconstruction_lab
python -m examples.recursive_reconstruction_lab --full-audit
python -m unittest tests.test_reconstruction -v
```

The ordinary run includes matched physical interventions and exact ensemble calculations. The full audit adds a 32-exposure, eight-probe physical trajectory and compares all 65,536 stationary deterministic four-state update tables with a binary cue. A single simulated trajectory checks the mechanics. Population probabilities come from a separate distribution over the prepared inputs.

## The intervention

The [field preparation](../rid_identity/reconstruction.py) uses the same [countercurrent collision law](countercurrent.md) for all phases. Earlier encounters put a descending residue at one of four positions. That position affects whether an older or a newer record recruits a particle. Sometimes a fresh sign admitted via that route sends a moving front into the next supply. In this case, changing the sign can change which record participates next.

```python
from rid_identity.reconstruction import prepare_field, run_field

a = [(1, -1)] * 4
b = [(1, 1)] * 3 + a[-1:]
probes = [(-1, 1, 1, -1, -1)] * 3
changed = [(-1, 1, 1, -1, 1)] + probes[1:]

# Each pair reports (uses newer record, spatial response to fresh sign).
assert run_field(1, a, probes) == ((True, True),) * 3
assert run_field(1, b, probes) == ((False, False),) * 3
assert run_field(1, b, probes, donor=a) == run_field(1, a, probes)
assert run_field(1, a, changed) == ((True, True), (False, False), (False, False))

# In the failed preparation the material becomes available too early.
assert run_field(1, a, probes, mirror=False) == ((False, False),) * 3
```

The starting position, final exposure pair and later inputs agree across the two histories. The donor intervention runs the other field to the handoff and moves the recipient's acquired residue to the address measured there. It preserves the track inventory and changes the position of one particle. Reversing the first fresh sign keeps its own reception intact and removes the next two in this selected case. All nominal runs continue through misses.

## Preparation and readout

`prepare_field(index, pairs, probes)` returns a sparse initial state for the integer plane. Supply an index from 0 to 3, at least one pair of signs and at least one probe packet. The signs are $-1$ and $+1$. A packet consists of the older and newer signs, the later challenge, the disturbance, and the fresh offer. The first disturbance points away ($-1$). Every particle is supplied at time zero, including distant compensators for the different sign assignments.

The policy argument controls the exposure layout and first release. The default `retain` preserves the position across exposures. The `reflex` preparation directs either lane to index 2 before applying each update. The `invert` preparation reverses the output polarity. The `older` and `newer` settings force only the first age. Later events still follow the same physical law. At a given starting index the policies preserve initial particle counts at each site and total inventory of each track. The separate `mirror=False` pilot changes the charge convention.

To check the layout, label descending and rising layers by $u=(t+y)/2$ and $v=(t-y)/2$. On $u=0$, at $v_j=1+44j$, the residue is at column $-18-24(T-j)+2i_j$ for $T$ exposures. Each stage has two lanes. The first sign selects a lane. The second sets the compatible release sites in each lane. A residue released a distance $d$ layers before the next neutral stock travels $d$ columns right. The prepared distances therefore implement

$$
i_{j+1}=\min(3,\max(0,i_j+q_j r_j)).
$$

At $P=1+44T+100$ the release from positions 0 or 1 spends the first neutral U. The older record passes without recruiting it. A compatible residue later converts A back into U for the newer record. In the failed pilot an earlier residue already restores U in time for the older record. The working sign convention was chosen after this failure.

For probe $j$ starting at zero, set $u=20+14j$ and $v=P+6j$. The older and newer records seek U at column zero on layer $v$, nine and six ticks respectively before $u+v$. The observed back collision identifies the age that recruits it. When the fresh offer arrives, the simulator makes a copy and exchanges all four offered signs at columns $-9,-6,6,9$ with their opposite distant partners. The response is a difference in whole-field spatial counts after one step. Only the original trajectory continues. No result of this diagnostic is sent to the gas.

The budget is $14+72T+39m$ particles for $m$ probe packets. At $T=32,m=8$ the initial field contains 2,630 particles on 2,579 sites and the final response uses 1,670 streaming steps. The clocks, repeated opportunities, compatible charge convention, source correlations and one-sided feedback are prepared. The counts describe material and timing in this gas. They give no thermodynamic preparation cost.

## What the controls show

The separate [forecast](../rid_identity/futures.py) predicts the active age and reception. If $N_j$ indicates the newer age, then $N_0=[i_T<2]$. Let $Y_j$ mean the chosen sign agrees with the challenge. An inward front from a successful newer route can spend the following supply. In terms of disturbance $f$, fresh sign $z$ and newer sign $r$,

$$
N_{j+1}=[f_{j+1}=+1]\lor (N_jY_j[z_j=-r_j]).
$$

These indicators summarise the reactions. The physical readout above measures them independently. Later probes can change $N$ but never update the original four-position residue. This separation limits the interpretation of a successful run.

The [ensemble analysis](futures.md) derives the exact distribution of later receipts, compares the interventions and shows how a fixed schedule can beat feedback on uninterrupted access.

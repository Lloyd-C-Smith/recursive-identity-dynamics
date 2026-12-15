# C56 · What can history buy over eight opportunities?

The [physical field](reconstruction.md) and the [probability calculation](../rid_identity/futures.py)
have different jobs. The first follows particles and perturbs the incoming sign.
The second integrates over a specified distribution of fields without throwing
out failures. The comparison across preparations is an experimenter's calculation.
No population statistic is available to the evolving particles.

```sh
python -m examples.recursive_reconstruction_lab
python -m examples.recursive_reconstruction_lab --full-audit
```

The default run compares physical histories and their interventions, integrates
the ensemble, checks every precommitted age schedule and scores all three-switch
timings. The extended run additionally compares a 2,630-particle trajectory with
the predicted sequence and examines every deterministic four-state update table.

For the matched donor intervention and the failed coupling, see the [physical experiment](reconstruction.md#the-intervention). The simulated readings come from recruitment events and paired spatial counts. The separate function `forecast(index, pairs, probes)` predicts those readings for the intact field from its inputs.

## Ensemble and exact calculation

Start uniformly over four counter positions $i$ and two regime signs $h$.
Positive favours the older record. The regime changes with probability $s$
after every exposure, including immediately before the first probe, and
between probes. Each exposure is a pair of individually fair signs $q,r$
with $\Pr(qr=h)=3/4$ given the current regime. The standard case uses
32 exposures and $s=1/16$. All offers, compensators and disturbances are
preloaded. Unpredictability is relative to the stated access to that field.

The exposure geometry implements $i'=\min(3,\max(0,i+qr))$. At the handoff,
positions 0 and 1 select newer. For each probe packet $(l,r,d,f,z)$, the
candidate signs $l,r$ and fresh sign $z$ are independent and fair. The
challenge $d$ agrees with the currently favoured candidate with probability
$7/8$. The first disturbance points outwards. Subsequent disturbances
independently point inwards with probability $3/8$.

Write $N_j$ for use of the newer record, $Y_j$ for the measured response.
With zero-based probes the reduction is

$$
\begin{aligned}
N_0 &= [i_T<2],\\
Y_j &= [(1-N_j)l_j+N_j r_j=d_j],\\
N_{j+1} &= [f_{j+1}=+1]\lor(N_j Y_j [z_j=-r_j]).
\end{aligned}
$$

$Y_j$ is a description of what the physical interaction does. No separate
success flag is fed back. In particular, $i_T$ appears only at the initial
handoff. Later probes do not retrain the four-position accumulator.

Track probability mass by (regime, selected age, count). A matching age
gives response probability $7/8$ and the other age $1/2$. On a successful
newer route the next newer probability is $3/8+(5/8)(1/2)=11/16$.
Otherwise it is $3/8$. Each branch carries its own weight forward even
after a miss. The full count distribution and the per-probe marginals
give independent checks on the expected count. Tests also sum the mass
of uninterrupted paths over all 256 regime words.

```python
from fractions import Fraction
from rid_identity import ReconstructionEnsemble, reversal_census

ensemble = ReconstructionEnsemble()
active = ensemble.profile()
fixed = ensemble.precommitted([1] * 8)
assert sum(active.by_count) == 1
assert active.mean > fixed.mean == Fraction(11, 16)
assert active.complete < fixed.complete
assert ensemble.profile("hold").mean > active.mean
assert reversal_census().above_blind_every_visit == 666
```

## Comparisons

| Treatment | First | Mean | All eight |
|---|---:|---:|---:|
| `retain`, then physical feedback | 79.3347% | 71.3552% | 7.2255% |
| `reflex`, latest pair only | 76.9531% | 70.9868% | 6.9498% |
| `shuffle`, within the final pair | 73.6041% | 70.4688% | 6.5622% |
| `scramble`, fair initial age | 68.7500% | 69.7181% | 6.0003% |
| `invert`, reverse initial use | 58.1653% | 68.0810% | 4.7750% |
| `no_feedback`, remove the inward effect | 79.3347% | 70.0731% | 6.1636% |
| Best precommitted schedule for completion | 68.7500% | 68.7500% | 13.3790% |
| `hold`, retain the initial inference | 79.3347% | 75.6977% | 19.6122% |

The shuffle independently combines age and regime within each last cue
product. One member of the pair is independent of that product and the
counter, so conditioning on the complete pair gives the same result.
Independent random mixtures over precommitted schedules cannot beat their
maximum. A protected constant age in the gas requires changing the disturbance
schedule. The analytic `hold` comparison grants persistent access to the
first inference. Its autonomous implementation at the same cost is open.
These diagnostic comparisons have different physical requirements.

## How general is the effect?

At $s=1/4$ the latest cue beats the accumulated position on first response.
At $s=1/2$ the next regime is independent of past evidence. Each policy above
has mean $11/16$ and completion probability $(11/16)^8$. An inverted cue
convention can actively hurt. No update in this experiment learns the
polarity convention itself.

With exactly three switches among 32 boundaries, each timing is scored
by testing a separate copy after each cue against the following regime.
The counter continues through reversals. Of 4,960 timings per starting
phase, 4,960 beat a blind age on the mean and 3,173 beat the latest pair.
Only 666 beat blind in every visit with all four visits measurable.
The first visit has no scored cut in 465 timings. They remain in the totals.

The optional table audit lets every four-state, one-product, time-independent
rule choose its best terminal age for each state. The 24 maximisers among
$4^8$ tables are state relabellings of this counter under the default
distribution and horizon. Different memory, evidence, clock or action
access changes this comparison. The useful counter, charge orientation,
two candidate pathways and asymmetric feedback are prepared mechanisms.
Neither the census nor the physical witness derives a survival objective,
a unique owner of the observations or a general advantage for feedback.

# Historical retention and causal influence

Run the exact comparisons and their regression tests from a checkout.

~~~sh
python -m examples.retention_lab
python -m unittest tests.test_retention
~~~

These experiments use the working signs of **two distinct prepared contact
apparatuses**. The projections apply while fresh material is available and
before exhaust returns. The delay lines, selector laws and correlated inputs
are supplied. These projections omit spent resources and do not simulate the
full reversible rings or the C48 gas.

## The common measurement

Write $X$ for the product of two launched signs and $H$ for the medium sign.
The left outlet receives a fresh fair payload $b$. The right outlet receives
$v=b$ when $X=H$ and an independent fair $d$ otherwise. Passage means that
flipping only $b$ changes $v$. Both outlets individually look fair under either
condition. The returning signs are the launch signs multiplied componentwise
by $(b,v)$. The apparatus uses these signs. Passage is scored externally.

## C51 · What tends to persist?

`matched_retention()` produces a retained pair from an earlier launch and
tests it on an independently prepared current pair. Each arm independently
retains its current sign or takes its stored sign with equal probabilities.
The returned numbers are the chances of keeping the current product,
conditional on whether the current product matches the earlier medium.

| Intervention | Matching | Opposing | Pooled |
|---|---:|---:|---:|
| Keep both signs | 11/16 | 9/16 | 5/8 |
| Invert one | 9/16 | 11/16 | 5/8 |
| Replace both by independent fair signs | 5/8 | 5/8 | 5/8 |
| Scramble one arm with a fair spare | 5/8 | 5/8 | 5/8 |

A different experiment, `delayed_reception()`, follows the launch sequence.
The return of launch $t$ reaches storage after launch $t+1$, so it can first
affect the setting sent at $t+3$. Independent reversals have probability $p$.
Writes use a common enable of probability $w$. Start with independent fair
signs including the pending prehistory. No trajectory is discarded.

Let $C,K,U$ be means of the active product, the average of the two cross-arm
active–stored products, and the stored product, each multiplied by the
current medium. Write $\rho=1-2p$. Each selector pair has probability $1/4$.
On writing, cross terms vanish because each new outlet alone is fair. The
mean returned product conditional on $X,H$ is $(X+H)/2$. Its contribution
travels across two possible reversals. This yields the exact recurrence

$$
\begin{aligned}
D_t &= w\rho^2(C_{t-1}+[t>0])/2,\\
C_{t+1}&=\rho(C_t+2K_t+U_t)/4,\\
K_{t+1}&=\rho(1-w)(K_t+U_t)/2,\\
U_{t+1}&=\rho(1-w)U_t+D_t .
\end{aligned}
$$

All initial moments vanish, including $C_{-1}$. Passage probability is
$(1+C_t)/2$. A faster reflex takes both returned signs directly on a write,
giving $C_{t+1}=\rho(1-w)C_t+D_t$. This alters coupling and latency. At
$p=1/8$ over 24 launches the reflex with full writes reaches **67.297%**,
ahead of ordinary full writes at **52.971%** and half writes at **53.325%**.

## C52 · Which age of record acts?

For the second apparatus, $H_t$ copies $H_{t-L}$ with probability $1-e$
and reverses it otherwise. The lab uses $e=1/8$ and equal prior on fixed
$L=3,4$. Four prehistory signs are independent and fair. Every consecutive
triple has the same uniform distribution under either fixed lag.

`AgeState` stores four pairs, oldest first, and a routing pair. Its product
$Z=+1$ selects the four-step-old pair, $Z=-1$ the three-step-old pair.
The orientation is absorbed into the routing pair. For outlet product $Y=bv$
the newly stored product is $XY$ and the next routing product is $ZY$.
Admission gives $Y=+1$. Otherwise $Y$ is fair. The lag is absent from the
selector.

`lag_profile(lag, contacts, error=...)` propagates exact integer weights for
all 512 states of the four medium signs, four record products and routing
product. Both hits and misses advance. Probability arguments use integers or
`fractions.Fraction`. Setting `fixed_age=3` or `4` clamps the age externally.

~~~python
from rid_identity.retention import lag_profile, independent_clock_bound, donor_access

a, b = lag_profile(3), lag_profile(4)
assert (a.mean + b.mean) / 2 > independent_clock_bound()
transfer = donor_access(a.older_after, b.older_after)
~~~

For 32 contacts, reception averages **64.835%** against **63.166%** for
always newer and **62.629%** for always older. The **63.294%** upper bound
applies to any timed schedule independent of all records, noise, lag and
input signs. A stochastic mixture of such schedules is also bounded.

To compute it, follow the selected records backwards from each target $t$.
A return contributes half the preceding launch and half the corresponding
medium in conditional expectation. The medium correlation at distance $d$
is the average over $L=3,4$ of $(1-2e)^{d/L}$ when $L$ divides $d$, and zero
for each nondividing lag. Call this $c(d)$. With $d$ measured backwards from
the target, maximise each ancestry separately.

$$
B_t(d)=\max\left(\{0\}\cup
\{(c(d+r)+B_t(d+r))/2:r\in\{3,4\},\ d+r\le t\}\right).
$$

The mean of $(1+B_t(0))/2$ over targets is an upper bound because different
targets may require incompatible schedules. The bound permits stopping
early. Controllers that consult evolving records lie outside its scope.

For transfer, give a fresh recipient independent returns from two fair launches
at times 0 and 1. At time 4, a return whose age matches the lag agrees with
the current medium with probability $1/2+(1-2e)/4$. The other agrees with
probability $1/2$. If donors choose age four with probabilities $q_3,q_4$
in the respective recipient classes, the pooled rate is
$1/2+(1-2e)(1+q_4-q_3)/8$. Transferring only the route from the same lag
class gives **62.602%**. Shuffling across classes at equal overall route
frequency gives **59.375%**. The opposite class gives **56.148%**.

## C53 · When a stored difference loses its influence

`reception_witness(a, b)` finds a shortest sequence of common contacts that
distinguishes future passage in the C52 apparatus. It searches pairs of the
32 working product states. The returned contacts are triples of medium,
payload and independent impulse. They can be replayed using `AgeState.receive`.
A fixed positive payload suffices in the search because both possible noise
products remain available on every miss. Exhaustion returns `None`. This
equivalence concerns every finite continuation of the clean working law.
Readouts of individual signs or recirculation of spent matter change the task.

Flipping an admitted payload reverses *both* outlet signs. All record
products and the routing product remain unchanged. Induction on a common
future establishes identical age choices and passage. The lab checks all
2,048 admitted contrasts across the working signs and independent impulse.
Every working state changes, yet none can be distinguished by future passage.
A blocked impulse can change one arm alone and alter a later receipt. The
tests also replay an initially silent contrast whose first possible effect on
passage is four contacts later.

Earlier encounters can change the route even when the sign of the admitted
input has no effect on later passage. How a system could learn to set its
own retention time remains open.

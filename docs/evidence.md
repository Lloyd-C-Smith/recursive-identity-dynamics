# When experience changes the next encounter

[Home](../README.md) · [Research map](research.md) · [Particle replay index](access.md)

At a fork, a physical process can be in three different situations. A trace might exist somewhere in its world. That trace might reach the fork and change the turn. Taking the changed turn might improve future access. Each claim needs its own experiment.

```sh
python -m examples.observer_lab
python -m unittest -v tests.test_observers
```

The lab runs particle trajectories for C78, C79 and the C84 retry. It also solves small probability models from C82–C84 using rational arithmetic. The [replay index](access.md) identifies the separate 96-tick samples for every study. Longer searches mentioned below give context for the selected examples.

## From a trace to a response

A **return** is a physical cue arriving after earlier activity. **Following** sends the process in the direction indicated by the cue. **Reversing** sends it the other way. **Disregarding** means that changing the cue leaves the particular response being measured unchanged. The response could be a direction, a time or both.

| Study | What changed | What the comparison revealed |
|---|---|---|
| C73 | Vary the returning sign at a matched receiver. | The return can select between existing deposits. That mechanism can produce all three behaviours. |
| C74 | Transfer a record that makes no difference to today's choices. | A later response changes even with the present actions, locations and times held fixed. A fixed rule using two earlier outcomes also passes a three-way test. |
| C75 | Vary an earlier encounter before a new record forms. | History can determine when and where a sign becomes usable, or which of two signs is recorded. The timing can still cost future contacts. |
| C76 | Test direction and timing separately. | One trajectory follows, disregards and reverses successive returns by direction. The middle turn still reveals the return through its timing. |
| C77 | Compare experience-dependent pauses with schedules fixed at launch. | A record can determine when a signal gets tested again. Counting how many tests occurred misses the effect of their timing. |
| C78 | Allow or prevent a single early admission. | The effect on a later input reverses when two spare particles start in different columns. |
| C79 | Compare the actual sequence with what another turn would have done. | Two runs with 672 identical reactions involving the pair disagree on whether any of four misses could have been avoided. |
| C80 | Rearrange the gaps left when particles were recruited. | A vacancy can change a response to a return even when the history of admitted signs is the same. |
| C81 | Distinguish which opening was missed. | Two failures with equal cost can carry different evidence. Reversing which opening is scarce defeats the prepared preference for one type of evidence. |

**Correction from C82.** In a C81 test, moving a deposit aside for a tick and putting it back could leave two products travelling together indefinitely and immobilise a role. The intervention also changes what happens downstream. The original counts cannot isolate the effect of a single extra admission. A comparison without the forced return retains a benefit in the selected case.

## The cost of a contact

Run `python -m rid_identity spares --html spares.html`. The two C78 layouts contain the same fourteen particles. In a second run, suppress the only collision at tick 2 and stream all the particles normally. Use the same experiment in a 20-particle C79 field.

| Field | Target | First read under ordinary motion | First read after skipping tick 2 |
|---|---|---:|---:|
| C78 P | D9 | 173 | Never |
| C78 Q | D9 | Never | 53 |
| C79 S1 | D12 | Never | 1,217 |
| C79 S0 | D12 | 1,481 | Never |

These are separate launches with a single diagnostic change per row. In each case [the simulation](../rid_identity/access.py) continues to an exact recurrence of the labelled state, beginning after any intervention. All future states then repeat. A short observation window would confuse a delay with a permanent loss.

```python
from rid_identity.access import spares

for alternate in (False, True):
    for omit in (False, True):
        orbit = spares(78, alternate=alternate, omit=omit)
        print(orbit.period, dict(orbit.first_reads).get(9, "never"))
```

## Revising a preference

**C82.** A cue arrives early or late. Exactly one opening is available. A correct turn admits a fresh signal. The arrangement supplies another opportunity even after a miss. We count admissions across three periods of independently chosen lengths 24, 32 or 40. The side carrying more reliable evidence switches twice.

A reader in this experiment is an arrangement with a preference `j` and a second record `b`. Each has five possible positions. The second record changes how strongly the next encounter can move the preference. The reader has to act before it encounters the opening.

| Expected admissions over an average of 96 opportunities | Strong contrast | Moderate contrast |
|---|---:|---:|
| Ordinary accumulation | 60.93359 | **60.93359** |
| Stop updating the second record in the middle period | 60.63227 | 59.69753 |
| Continue updating both records | **62.02567** | 60.00455 |

The update table was selected in a search. Under strong contrast the advantage disappears against a stronger benchmark from that search. The best rule using the five most recent complete cue and opening pairs scored 62.5467. The physical cost of that memory is a separate question.

<details>
<summary>Reproduce the probability model</summary>

Let $R$ be the cue, $G$ the open side, $s$ a hidden sign and $z$ the informative side. Each takes values $-1$ or $+1$. The opening is fair. With $H=RG$ the source obeys

$$
P(H=h\mid s,G=g,z)=\frac{4+hs(2+wzg)}{8}.
$$

The sign $s$ starts fair and flips with probability $1/16$ after a date. The starting side is fair. The contrast $w$ is 2 or 1. The reader turns right at neutrality and otherwise takes the sign of $j$ times $R$. The second record moves by $\mathrm{sign}(j)R$ and is clipped to the interval from −2 to 2. The first record uses the table indexed by the old $b$, opening and agreement, together with the old preference. See [the transition rows and exact weights](../rid_identity/evidence.py).

```python
from rid_identity.evidence import revision_scores

for w in (2, 1):
    for rule in ("ordinary", "freeze_middle", "update"):
        print(w, rule, float(sum(revision_scores(rule, contrast=w))))
```

</details>

## The price of finding out

**C83.** Now both openings can be available or closed. A turn reveals only its own outcome. The right route opens with probability $5/8$, independently of the hidden sign. The left opens with probability $(4+3Rs)/8$. A fresh fair cue arrives before the turn. The hidden sign starts fair and flips with probability $1/16$ between opportunities.

After two misses on the left with cues − and +, the next cue is −. This particular prefix, including the new cue, has probability $65/4096$. The installed five-position reader goes left. It gives up a better immediate chance on the right. What does the evidence from the left buy?

| First choice and later rule | Expected reads after one opportunity | After two | After three |
|---|---:|---:|---:|
| Ordinary left, keep using the reader | 0.56058 | 1.24612 | **1.92221** |
| Force right once, resume the reader | 0.62500 | 1.21400 | 1.84962 |
| Left, suppress just the first update | 0.56058 | 1.14958 | 1.78520 |
| Right, optimise later choices | 0.62500 | 1.25000 | 1.87500 |
| Left, optimise later choices | 0.56058 | 1.24612 | 1.92807 |
| Left, hide its result and optimise later choices | 0.56058 | 1.18558 | 1.81058 |

By the third opportunity the ordinary reader has gained $1571/33280$ expected admissions over the best continuation after right. Suppressing the first update removes the advantage. Even an optimiser falls behind if denied that evidence. The horizon matters. At two opportunities right still wins.

```python
from fractions import Fraction
from rid_identity.evidence import exploration

scores = exploration()
assert scores["ordinary left"][-1] - scores["best after right"][-1] == Fraction(1571, 33280)
```

## A last chance

**C84.** Introduce a cost of failure. After two consecutive misses the process can no longer admit new inputs. One hit restores its margin for another miss.

The original right opening rate of $5/8$ ruled out the particular three-way comparison sought after a common left miss. The best left probability on a repeated cue was $109/176$, below $110/176$ on the right. For the exploratory comparison below the right opening rate was changed to $9/16$. The nine-position reader turns right at neutrality when exposed.

All three histories have the same ten cues, the same ten turns, six hits, identical last two encounters and one remaining chance. Only the order of earlier outcomes differs. A 1 records a hit. Exchange the position of the reader between histories and continue using the same rule for four more opportunities.

| Previous outcomes | Response to late / early cue | Put in follow position | Put in reverse position | Put in disregard position |
|---|---|---:|---:|---:|
| 0111010110 | Left / right | **1.57882** | 1.32868 | 1.51615 |
| 0101111010 | Right / left | 1.31214 | **1.59536** | 1.51615 |
| 0101110110 | Right / right | 1.47959 | 1.42790 | **1.51615** |

The entries are expected new admissions. Each of these histories does best with its own position. The same ordering of the winning positions holds for retaining access. A separate calculation optimises each later choice using the full observed history. The reader's first action agrees with the optimum for both cues under each of three objectives.

```python
from rid_identity.evidence import rescue

for case in rescue():
    print(case.outcomes, case.response, case.best_responses)
    print([float(x) for x in case.intake], [float(x) for x in case.survival])
```

These deliberately selected cases cover **0.000562%** of the launch probability. In the wider study, conditional on reaching this decision exposed, the reader scored 62.7027% immediate recovery against 62.4639% for the best rule using the two most recent encounters. With the original opening rate the order reversed, 65.8965% against 65.9416%. The numbers in this paragraph refer to different populations. The lab checks the three cases and their combined weight.

## Another chance

**A separate C84 experiment.** A closed three-by-three world has 38 particles and no installed nine-position reader. D5 and D7 name individual incoming signals by their initial addresses. These labels are for tracing and never enter the collision rule.

| Tick | What changes in the run with D7 positive |
|---:|---|
| 2 | The two incoming roles have opposite signs. They pass D5 without the required reserve. |
| 7 | They receive D7. |
| 12 and 18 | A physical trace from D7 participates in two releases. |
| 23 | The incoming roles now agree. D5 can enter without the missing reserve. |

One of the two rising carriers at tick 2 also participates at tick 23 under the tracer convention. The other has changed. The [complete turnover result](countercurrent.md) belongs to a different, unwrapped construction.

```python
from rid_identity.retry import retry

original = retry()
assert dict(original.first_reads) == {0: 0, 7: 7, 5: 23}
for tick in (12, 18):
    edited = retry(redirect=tick)
    assert edited.period == 12
    assert 5 not in dict(edited.first_reads)
```

The redirect reverses the heading of D7's deposit before one collision, preserving charge, position and particle count. Each edited world returns to that complete labelled state twelve ticks later. The original world had period 48.

The [full sign test](../tests/test_observers.py) varies the eight remaining signs with D0 positive. All 128 D7-positive worlds reach D5 and read three distinct inputs. All 128 D7-negative worlds miss D5 forever and read four. The offline lab compares two launches that exchange the signs of D1 and D7 to keep the total charge fixed.

## What would count as learning?

In a separate mixed-field survey, the most recent fresh sign alone predicts the rear sign in 22,602 of 22,613 eligible misses. These are overlapping events. A repeated response that looks sophisticated may admit a very short explanation.

This is why RID separates the question of **what an arrangement can do** from **how the arrangement arose**. The next [test of agency](observers.md#the-next-test) asks whether the process can acquire and revise its use of a trace produced by its own action.

[Study implementations](../rid_identity/evidence.py) · [Retry simulation](../rid_identity/retry.py) · [Regression tests](../tests/test_observers.py)

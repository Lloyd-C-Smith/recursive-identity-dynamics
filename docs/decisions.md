# When is memory worth using?

A system might retain a record, act on it and still do worse. RID compares three questions.

1. Can the record distinguish histories?
2. Would knowing it improve the best decision?
3. What does the actual policy achieve?

The first question concerns the information in a record. The second depends on the available actions and how their outcomes are scored. The third requires a policy that can actually use the record.

## A switch that changes direction

A calibration pulse reveals whether a switch passes a bit through or reverses it. A new cue arrives. Choose one of two routes to receive a signal. All four combinations of calibration and cue have equal weight.

```python
from rid_identity import studies

task = studies.controller()
cue = lambda h: h[1]
record = lambda h: h[0]
follow = lambda h: h[0] ^ h[1]

value = task.value_of_information(cue, record, score=int)
assert value.conflicts == (0, 1)
assert value.gain == 1/2

for flipped in (False, True):
    trial = studies.controller(reversal=flipped)
    result = trial.decide(tuple, score=int, policy=follow)
    print(result.fixed, result.with_view, result.actual)
# 1/2 1 1
# 1/2 1 0
```

The policy follows the cue or reverses it according to the test pulse. When the wiring stays fixed, it succeeds every time. Reverse the wiring after calibration and the same policy misses every time. In both experiments, the best rule fitted to that particular table can achieve 100%. The two tables require opposite rules.

This is why RID reports the performance of a supplied policy separately. A bound calculated after inspecting all the outcomes can be far above what an operating system achieves. To test an acquired rule, fit it on separate histories, freeze it and score it on fresh trials. Include failures and the costs of getting the extra reading.

## Scoring the alternatives

Each probe represents a possible action. Every history has a score for each action. A view is a function of history that returns the information available when choosing. The score function converts a reading to a number. Optional positive weights set the relative frequency of the histories. Scores and weights use `Fraction` arithmetic. Pass integers or fractions for exact rational inputs.

| Field from `decide` | Meaning |
|---|---|
| `fixed` | Best single action across all histories |
| `with_view` | Best action per group of histories sharing a view |
| `full` | Best action for each separate history |
| `actual` | Score of the supplied policy, or `None` when omitted |
| `best_actions` | All maximisers for each view, including ties |

The policy gets one argument, the view. Keep inaccessible information and future outcomes out of the view and the policy. History weights affect the totals. A zero score is a valid outcome and remains in the comparison.

## Why a record can matter

Write $G$ for a group of histories that look the same to the decision maker. An extra record splits $G$ into smaller groups $B$. Let $S_B(a)$ be the weighted sum of the scores of action $a$ over histories in $B$.

The best total available with the record is at least the best total without it.

$$\sum_{B\subseteq G}\max_a S_B(a) \;\geq\; \max_a \sum_{B\subseteq G} S_B(a)$$

Here the sum ranges over the groups created by the record. To see when the inequality is strict, take any action that wins for the whole group. In each smaller group its shortfall from the best action is nonnegative. The shortfalls sum to zero exactly when that action wins or ties everywhere.

**An extra record improves the optimum precisely when at least one original group has no single action that is optimal in every subgroup.** This comparison grants access to the extra record at zero cost and keeps the available actions fixed. Divide the summed differences by the total weight to obtain the gain in mean score.

The test uses the intersection of all winning action sets. Pairwise comparisons alone can miss the effect.

| History | Action A | Action B | Action C |
|---|---:|---:|---:|
| 1 | 1 | 1 | 0 |
| 2 | 1 | 0 | 1 |
| 3 | 0 | 1 | 1 |

Each pair shares a winning action. All three together share none. Under equal weights, the best fixed choice scores 2/3. A record identifying the history raises the optimum to 1. The [tests](../tests/test_experiment.py) check this case and enumerate the 512 binary three-by-three tables under all five partitions of the histories.

## A physical example

The [C72 turn experiment](access.md) asks how many further signals a process can receive after turning left or right. Each of 3,744 eligible prefixes has eight equally weighted future continuations per turn. A row stores a histogram over zero, one, two and three further signals. Repeated prefixes keep their original weight.

```python
from fractions import Fraction
from rid_identity import studies

turns = studies.turn_sweep()
def local(h):
    return h[1], h[2] & 1

def mean_reads(histogram):
    return Fraction(sum(i * n for i, n in enumerate(histogram)), 8)

v = turns.value_of_information(local, lambda h: h[3], score=mean_reads)
assert len(v.conflicts) == 8
assert v.gain == Fraction(223, 936)
```

| Information available | Groups | Best mean further signals |
|---|---:|---:|
| Current local state and cue | 8 | 1.91373 |
| Also one bit of the historical trace | 16 | 2.04728 |
| Also the entire trace pattern | 628 | 2.15198 |

The full pattern changes the optimal turn within all eight local groups. Even after supplying the single bit, the remaining pattern improves the decision in 12 of 16 groups. Of the 628 groups distinguished by the full pattern, 277 favour left, 277 favour right and 74 tie.

The unmodified particle process scores 1.91373. The higher figures give the experimenter information the process would have to obtain before the turn. The next physical question is how an earlier trace could arrive in time to change that turn, and what it costs to carry it there.

The first element of a `turn_sweep` history is a row index that distinguishes repeated measurements. The remaining fields are local state, sign history and trace mask. Keep the row index out of the decision rule. [Run the comparison](../examples/compare_histories.py) to cross-check the general calculation against the particle-specific one.

## When a decision changes the evidence

The examples above compare actions given a specified view. In a sequence of choices the action can also determine which evidence will be available next. [C83](evidence.md#the-price-of-finding-out) computes the value of learning a chosen route's outcome. [C84](evidence.md#a-last-chance) adds a cost of two consecutive misses. Compare the best continuation with a particular reader and with the result when the next update is suppressed.

```sh
python -m examples.observer_lab
```

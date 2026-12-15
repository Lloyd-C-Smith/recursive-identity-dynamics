# Continuation, physical ancestry and predictive sufficiency

```sh
python -m examples.individuation_lab
python -m unittest tests.test_individuation
```

C49B asks when a successor assignment respects the available evidence.
C49C asks which physical predictions actually require such an assignment.
The tests use separate physical sites and explicit interventions. A loss
of one-to-one matching is compatible with continued reception on both sites.

## Conditional mathematical result

Supply the eligible successors of each parent, indexed from zero, and the
symmetries of the physical data. Each symmetry gives a permutation of
parents and a permutation of successors. The caller determines which
symmetries preserve the evidence. The routine checks that they preserve
the eligible edges and accepts generators of the group.

```python
from rid_identity.individuation import (
    continuation_counts, invariant_blocks, necessity_edges, response_partition,
)

# In separate copies each parental intervention removes both capacities.
edges = necessity_edges([True, True], [[False, False], [False, False]])
reflection = ((0, 1), (1, 0))
assert continuation_counts(edges, 2).bijections == 2
assert continuation_counts(edges, 2, [reflection]).functions == 0
assert invariant_blocks([(0, 1), (1, 0)]) == (({0, 1}, {0, 1}),)

# Repeated preparations get identical class labels for this panel.
assert response_partition(["ab", "ac", "ab"], [0], str.__getitem__) == (0, 0, 0)
assert response_partition(["ab", "ac", "ab"], [0, 1], str.__getitem__) == (0, 1, 0)
```

For an equivariant map $f$, choosing $f(p)=s$ forces $f(gp)=gs$.
Such a choice extends consistently over the orbit of $p$ exactly when
every group element fixing $p$ also fixes $s$. The code propagates that
condition along the supplied generators. In the example the reflection
fixes each parent and exchanges the only two successors. Neither can be
its own reflected image. A deterministic single choice is impossible,
even allowing both parents to pick the same successor.

The number of functions is the product of the available choices per
parent orbit. Each maps onto a whole successor orbit. For bijections the
orbit sizes must match. Weight each compatible orbit pair by its number
of valid choices. The permanent counts all equivariant bijections when
the numbers of orbits agree. Otherwise the count is zero. The subset
algorithm can require exponential space and time. A count of one proves
uniqueness only under the supplied criterion and symmetries.

For a nonempty family of complete pairings, `invariant_blocks` returns
the smallest sets of parents whose sets of images are independent of
the pairing. Pulling all images back along one reference pairing gives
permutations of the parents. A set has consistent images iff it is a
union of their orbits. In the example the two *ordinary* pairings
preserve one joint block. There are no equivariant pairings to which
that construction could be applied.

## What the executable model supplies

The junction uses the **three-dimensional C49 split extension**.
Its extra interaction sends a pair of signs, one from each of two
incoming fronts, to both outgoing planes. This lab supplies the exact
split map at the junction and simulates each outgoing plane with the
[C48 gas](countercurrent.md). It does not simulate the entire 3D approach
or derive the split from the 2D law.

Let $(a,b,u,v)$ be the last two signs of each incoming pair. They arrive
at columns $-1,+1$ at tick 6. Require the earlier columns to remain
strictly ordered at ticks 2 and 4,

$$
-1-b-a < 1-v-u,\qquad -1-b < 1-v.
$$

Ten histories qualify. Before the split, parent switches can exchange
the two roles locally. Both side planes inherit the pair $(b,v)$,
with $a$ replacing $b$ if the first parent is exchanged and $u$
replacing $v$ if the second is exchanged. On each plane three bits
specify unavailable reserves at birth, at the subsequent negative
column and at the subsequent positive column. All $10\times8^2=640$
preparations enter the main census, including failed births.

At a meeting a pair $(r,s)$ can use sign $c$ if $r=s$ or a reserve is
available. The front moves by $c$ and the next pair is $(s,c)$. A missed
contact separates the two carriers. The lab measures the horizontal
displacement from particle counts after subtracting vertical drift.
It caches the two-contact response of each distinct local preparation.

After two successful contacts, both inherited signs have been replaced.
Later stock is assumed full in the capacity calculation. Checking both
first directions suffices because the second direction cannot affect
whether that second contact occurs. Unit tests vary both directions.
The unbounded continuation claim requires continued supply beyond
the finite simulation.

## Which information matters?

A necessity edge links a parent to a site if exchanging that parent alone
destroys its existing ability to receive every word. In the C49B subset
with histories $(-1,+1,-1,+1)$ and only birth and positive-exit stocks
variable, every site has full capacity before exchanges. The plane
reflection is admitted when the two stock patterns coincide.

| Ordinary complete pairings | Reflection-compatible pairings | Preparations |
| ---: | ---: | ---: |
| 0 | 0 | 8 |
| 1 | 1 | 4 |
| 2 | 0 | 2 |
| 2 | 2 | 2 |

For all 640 cases, `response_partition` gives the coarsest exact
partition for each declared forecast. Two preparations get one label iff
every common test produces the same response. The two projections
suffice because the planes evolve independently given the parental
switches. The lab compares **class membership** against independently
constructed summaries of the inherited signs and relevant stock.

| Permitted changes for motion forecasts | Classes |
| --- | ---: |
| Future signs only | 12 |
| Also either or both parental exchanges | 247 |
| Also at most one early reserve override per trial | 376 |
| Allow simultaneous early reserve overrides | 376 |
| Also exchange inherited roles before a side's first contact | 520 |

For the first two panels, the summary keeps birth obstruction and,
only at accessible births, obstruction for each possible turn. With
overrides it keeps the history and stock bits for encounters at which
disagreement can occur. The one-override result depends on the ordered
histories. A test adds the excluded $(-1,-1,+1,+1)$ case. At reserve
codes $(1,1)$ this case and its sign inverse agree on every isolated
override, yet a combined intervention separates them.

Across the 640 cases, 624 admit no complete necessity matching, eight
admit one and eight admit two. In all eight unique cases at least one
site depends on **both** parents. Unique matching does not establish
independent causal lines.

Finally, in the 112 preparations where both sites initially accept
every word, impose a left-parent exchange. An analyst can secure one
birth reserve beforehand. Within each evidence class use one common
choice, maximising the total number of receptive sites and breaking
ties by the number of cases with both sites receptive.

| Available evidence | Cases retaining both sites |
| --- | ---: |
| Ordinary motion | 88 |
| Motion and possible pairings | 92 |
| Motion and the first plane's birth-reserve bit | 100 |
| Full preparation | 100 |

A pairing summary can help a restricted decision maker. In this task
one physical reserve bit closes the remaining gap to full information.
No unique whole-successor assignment enters the dynamics or forecasts.
Different intervention sets can require more information.

# C56 · Two material restorations on a closed torus

~~~sh
python -m examples.closed_reception_lab
python -m unittest tests.test_closed_reception
~~~

This is a separate census under the [C48 countercurrent law](countercurrent.md).
Every site is eligible to receive. No detection row or sequence of successful
signs is required. The initial family and the definition of receipt are supplied.

## Population and measurement

Each site of a periodic $3\times3$ lattice starts with D, N and K. Three sites
also hold A and the other six hold U. One B can start at any site. This gives
37 particles. Vary the locations and signs of A and B and all nine D signs.
Translation places B at the origin. Horizontal reflection with charge reversal
sets its sign positive. Every representative stands for 18 equally weighted
starts, giving $\binom{9}{3}2^3 2^9=344{,}064$ representatives.

A fresh receipt is the first forward admission of an original D sign at any
site. Repeated visits by a previously admitted input earn no further credit.
Before admission a D sign streams or spectates with identical eligibility
under either polarity. An untouched D cannot share its downward address with
a restored one because reverse admission requires that D and N be absent.
The two possible outgoing fronts on first admission move to distinct sites
modulo three. Flipping that sign therefore first changes spatial occupation
immediately after the admission. Tracer labels record the address for analysis
and play no part in the collision table.

The census branches on a sign only when first admitted through tick 4. A
branch with $k$ distinct signs has weight $2^{9-k}$. In both copies after
the cut, the first subsequent unread admission time is independent of the
unread signs. Stop at that admission or the last deadline. This shortcut is
specific to a test of **at least one** new sign. Tests compare the paired
deadline times against direct simulation for all 512 sign words at one fixed
A placement and orientation.

## Two consecutive restorations

One B-or-W carrier permits at most one admission every two ticks. A reverse
front at tick 2 or 4 restores U. The U must rise into a back reaction at the
next tick. The two L inputs to the restorations must descend from admissions
at ticks 0 and 2 respectively. In paired copies, apply the collision
involution a second time locally after just one restoration and before
streaming. Each edit preserves charge, vertical populations and occupancy.

Of 71,680 representatives admitting three fresh signs by tick 4, **896**
admit a fourth at tick 6 via both restorations and lose the next admission
everywhere when either restoration is separately undone. This is one in 384
of the specified population. For a direct check, put negative A at indices
0 and 2 and positive A at 5, numbering sites $3x+y$. Set only D signs 0 and
5 positive (word 33). Fresh contacts read sites 0, 5, 7 and 3 in that order.

## Keep the failures

Now undo **all** reverse fronts at tick 4 in a diagnostic copy. Include all
344,064 representatives and count any first admission of a new D between
tick 5 and the indicated deadline, inclusive. A loss is an ordinary success
that the intervention destroys. A rescue is the reverse.

| Last tick | Ordinary | Undo at 4 | Losses | Rescues |
|---:|---:|---:|---:|---:|
| 7 | 115,072 | 108,800 | 9,344 | 3,072 |
| 10 | 128,128 | 130,560 | 9,344 | 11,776 |
| 13 | 148,352 | 148,480 | 7,808 | 7,936 |
| 16 | 168,704 | 163,456 | 6,784 | 1,536 |

The direction of the net effect changes with the deadline. A local
restoration can be necessary in particular histories even when its overall
effect on the tested population is negative. The intervention targets one
reaction direction and can be many-to-one. The initial population is
nonstationary. The sign of the effect therefore belongs to the particular
population and time window in the table.

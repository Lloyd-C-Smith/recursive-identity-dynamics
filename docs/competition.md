# Rebuilding access under competition

Can an earlier contact produce the material needed to receive another sign? What if a competitor can spend that material first?

The laboratory uses the [C48 countercurrent gas](countercurrent.md). The experiments change the preparation and the measurement. All particles, including spare stock and probes, are present at launch. Interventions operate on matched copies.

```sh
python -m examples.reconstruction_competition_lab
python -m examples.reconstruction_competition_lab --full-audit
python -m unittest tests.test_competition
```

The default command enumerates the C53 and C54 reductions, simulates the finite C55 field and evaluates the repeated C55 counting formula. The full audit adds three physical C54 supply layouts across all 1,024 words each. The repeated-field counts use a different geometry from the finite census.

## C53 · Two replacements can both succeed and still fail to meet

A descending front and back separately recruit upward particles at their first available odd depths $f$ and $b$. During free upward motion their heights are $t-2f$ and $t-2b$. The specified paths meet at tick $2f$ exactly when both depths exist and coincide. The reduction assumes clear return paths, no earlier competing reunion and an active reserve. `common_depth([1, 3], [3])` returns `None`. A later common depth cannot undo the first recruitment.

With independent fair availability between layers, first availability at layer $i$ has probability $2^{-i}$. With five layers and identical individual availability rates, pairing the same exposures gives $31/32$ reception, independent exposures give $\sum_{i=1}^5 4^{-i}=341/1024$ and opposite exposures give zero. The exposure correlation is supplied. Making both arms available immediately can give certainty.

## C54 · A useful correlation can lose to waiting

A delayed contact admits a fair sign $c$. At column $c$ the next encounter admits the sign $d_c$. Meanwhile residue from the earlier encounter can convert two independently arriving particles into usable stock U. The side conversion succeeds when $q_c=c$ and the middle one when $m=c$. The independent orientation signs $q_-,q_+,m$ are positive with probabilities $a,a,b$.

The relay needs the side conversion and, on a turn, the middle conversion. Without a turn it uses an independent fair outer supply instead of the middle. In this particular depth-four layout, two shallow arrivals give a reception on row zero at tick 4, two deep arrivals at tick 10, and mixed arrivals miss. The two effective availabilities are marginally fair. Averaging over $c$, the turn and the outer supply yields

$$
\Pr(\text{later row-zero reception})=\tfrac12+(a-\tfrac12)(b-\tfrac12).
$$

`coordinated_access` computes this probability by exact enumeration. The full audit evolves all 68 particles for ticks −4 through 10. It counts receiving collisions on row zero. Such a collision sends a front in opposite directions under a change to the incident sign. The tests check matched spatial divergence in early and late examples.

| Placement of the same six particles on row −8 | Later reception at $a=b=3/4$ |
|---|---:|
| Original order | 9/16 |
| Exchange the two A positions | 7/16 |
| Fixed deep placement | 1 |

Independent effective arms give 1/2. The original correlation helps against that comparison. The fixed deep placement sacrifices speed and wins the eventual-reception comparison. Neither these three placements nor the depth-four reduction establishes a bound over arbitrary geometries.

## C55 · An independent use for the same supply

`competing_field(word, neutral)` prepares the 39-particle field at tick −1. The three indices in `neutral` place U on eight rising sites, numbered left to right in the row of three sites at height −3 and then the row of five at −5. The remaining five carry A+. Every allocation preserves the occupation of all initial sites and the full track inventory. Local charge can vary.

`competing_trials` keeps every one of 128 seven-sign words. One probe is accompanied by a neighbouring launch at $(3,-1)$. The other six probes start in three rows, with one, two and three possible addresses. Each sign has an opposite distant compensator. For each initial word, reverse one sign and its compensator and compare all spatial counts after every step from tick −1 through tick 4. The first different frame gives a sensitivity time. The group score counts distinct starting rows with at least one such difference. No fixed receiving site or continuing particle is required. The four groups and the time window are analyst choices.

```python
from rid_identity.competition import PASSIVE, competing_trials

intact = competing_trials()
passive = competing_trials(PASSIVE)
moved = competing_trials(control="exchange_supply")
assert sum(len(t.rows) == 4 for t in intact) == 128
assert sum(len(t.rows) == 4 for t in passive) == 96
assert all(t.regenerated and 5 not in t.rows for t in moved)
```

The census evaluates all $\binom83=56$ placements at fixed launch sites. Two cover all four groups for every word. Thirty have no conversion of A back to U on any word. Their best score is 96/128, losing exactly the sector where the neighbour approaches the chosen side and spends U early.

With U at indices 0, 1 and 2, the neighbouring front passes a waiting A+. A residue L from the primary encounter converts that A+ to U at the needed address at tick 2. It is then available for a later transfer. Two interventions isolate the dependence.

- `displace_residue` moves L to the opposite side just before tick 2. This changes site occupation and still produces U, at the wrong address.
- `exchange_supply` exchanges the new U with the opposite unused A+ just before tick 3. The exchange preserves site counts, total charge and every track total. Both interventions leave the first three groups responsive but lose the last group on all 128 words.

The negative control `disable_neighbour` exchanges A charges before launch in the passive preparation and drops the neighbouring demand. The remaining three groups respond on every word. This comparison changes the task. The measured advantage requires competition in this field. Both original preparations are fixed at launch.

## C55 · Diversity and completion in the wider repeated field

This is an analytic count with small-case enumeration of the reduced conditions in the tests. Each block spans 12 ticks. Offer signs at local ticks 0, 2, 4 and 8 at columns 0, either unit side, 0 and either double side on row zero. Require a final contact at tick $12m$. This supplies a row and deadlines. There are $37m+6$ particles including the seed, rising stock, beams, competitors and balancing particles. The budget per block includes ten U and two A− below the meeting row.

One B or its descending W must travel between contacts. A gap of $2d$ ticks and admitted sign $c$ force a displacement $dc$ under this supply. Full contact therefore requires signs $(s,-s,p,-p)$ in each block. One competing front per block spends U on a side $h$. An exposed short excursion $s=h$ needs conversion of the resulting A+ back to U. The initial B sign is positive. In subsequent blocks it equals the negative of the preceding $p$. Consequently the initial fork permits both sides, while each later pair of preceding $p$ and current $s$ has two unexposed possibilities and one successful exposed possibility. The last $p$ is free.

`restoration_counts(m)` returns coefficients ordered by the number of required restorations $R$ for each fixed interference schedule.

$$
\sum_{\text{complete }w}z^{R(w)}=2(1+z)(2+z)^{m-1}.
$$

There are $4\cdot3^{m-1}$ complete histories out of $16^m$ unrestricted words. Independent fair signs give a completion probability tending to zero.

### Why advance information matters

`passive_limits(m)` applies for positive multiples of three. The rivals can reposition rising stock, including across blocks, at one particle per occupied rising site below the launch. They keep the seed, beams and hazards fixed. They get credit for all completions avoiding compulsory unguarded exposed conversions. They never see the offered word in advance.

A complete block needs four transfers with distinct departure and arrival stock at each transfer. Each extra short or long direction costs two more sites. Guarding a short direction requires one more site intercepting the competitor upstream, separate from the transfer sites and other guards. With known sides, blocks supporting both short directions need at least one guard. For $B$ such blocks and $C$ blocks supporting both long directions, $8m+3B+2C\le12m$. Thus at most $2^{5m/3}$ words qualify.

For independent unknown fair sides let $r=1,2$ count supported short directions and $a\le r$ count guarded ones. At most $r+a$ joint choices of short direction and hazard work. Each obeys $(r+a)^3\le2^{2r+a}$. Multiply across blocks, allow $2^C$ long-direction choices and divide by $2^m$ hazard schedules. Since $\sum(2r+a)+2C\le6m$ and $C\le m$, the mean is at most $2^{4m/3}$. Both bounds are attained by supporting both long directions throughout. With known sides, protect the threatened side in two of three blocks and support only the unthreatened side in the third. With unknown sides, support and guard both sides once per three blocks and a single side in the other two.

At 12 blocks the active count is 708,588. The passive optimum rises from 65,536 to 1,048,576 with advance side information. These comparisons concern completion under a specified supply. A controller can allocate material early and improve mean uninterrupted duration even when its long-run coverage is lower. No intrinsic objective or universal benefit of reconstruction follows.

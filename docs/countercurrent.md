# Material turnover in the C48 countercurrent gas

Can two acquired histories make the same physical resource necessary in one case and dispensable in the other, even when all the particles at earlier encounters have left?

Run the [matched experiment](../examples/material_turnover_lab.py) and [engine checks](../tests/test_countercurrent.py) from a checkout.

```sh
python -m examples.material_turnover_lab
python -m unittest -v tests.test_countercurrent
```

## Engine

The [countercurrent module](../rid_identity/countercurrent.py) is a reversible lattice gas with one spatially uniform collision law. Each occupied slot has a key `(x, y, track)`. Its value is a tracer that follows a specified matching through collisions. Changing all tracer labels leaves the evolution of occupied slots unchanged.

```python
from rid_identity import countercurrent as gas

state = gas.stock(range(-2, 3), range(-4, 5), {(0, 0): -1})
events = []
after_collision = gas.collide(state, events)
after_tick = gas.stream(after_collision)
assert after_tick == gas.step(state)
assert gas.inverse(after_tick) == state
assert gas.tallies(after_tick) == gas.tallies(state)
assert gas.counts(after_tick)[-1, -1] > gas.counts(after_tick)[1, -1]
```

- `V[k]` gives horizontal velocity, vertical velocity and integer charge for track `k`. Every carrier moves one row per tick in an immutable vertical direction. The charge is a mathematical conservation law of this model.
- `TABLE` lists 212 disjoint pairs of local configurations on 34 binary tracks. A collision swaps an **entire** local configuration with its partner. Any unlisted configuration stays fixed, even if a subset of its tracks could react in isolation. Each table entry also records the tracer matching and spectators.
- `collide(state, events)` optionally logs tuples `(x, y, kind, active_input_tracers)` for changed configurations. Event order across sites has no causal significance. The law uses neither the event log nor the tracers.
- `step(state)` collides and then streams. Inverse streaming followed by the same collision gives `inverse(state)`. Both operations accept `torus=(width, height)` with canonical coordinates beginning at zero. Omit it for the unbounded integer plane. The encounter proof below depends on unwrapped vertical motion.
- `tallies` counts descending and rising particles and then total charge. `counts` retains only the number of occupied tracks per site. `mode_exchange` is an optional intervention on A and B roles at fixed signs.
- `stock` supplies rising U, descending D, N and K material on a rectangle. A disabled reserve starts on the inert track I. Both K and I have zero charge and the same velocity. The optional seed gives A and B starting positions and signs.

## What can continue through replacement?

Let $A_a$ and $B_b$ meet at $(x,0)$ with an incident source $D_c$ and N, where $a,b,c$ are signs. Under the stated stock conditions the collision sends the two rising participants into upward exhaust. The two descending products include a front moving diagonally in direction $c$ and a vertical back. Equal charges need no reserve. Unequal charges additionally require K to create a T carrier that participates in the back relay.

The front and back each recruit a new U one row lower. After two ticks the new pair meets with

$$
(x,a,b)\longmapsto(x+c,b,c).
$$

All particles that were present at the preceding encounter are now two rows away. This holds for every tracer matching respecting vertical velocity. A particular cross-run comparison of *which* new particles arrive additionally requires a tracing convention. Supply, allowed reactions, seed roles and initial field are physical inputs to the experiment.

## Matched histories

A positive seed at the origin experiences the signs $-++$ or $+-+$. At tick six both histories reach $(1,0)$ with B positive. The rising participants began as U at $(1,-6)$ and $(0,-6)$ under the table's matching. A is now positive in the first history and negative in the second.

We preload all six possible source addresses for ticks 6, 8 and 10. Across the 64 fields we count distinct sequences of occupation maps for six subsequent streaming ticks. Subtracting the vertical drift of the tick-six populations removes the contribution of earlier free exhaust. This leaves the number of distinguishable movies unchanged within each row because the subtracted drift does not vary with the future signs. The code separately counts actual meeting reactions.

| Treatment | Movies following $-++$ | Movies following $+-+$ |
|---|---:|---:|
| K present | 8 | 8 |
| Same K inert | 8 | 1 |
| Inert, initial charges balanced | 8 | 1 |
| Balanced preparation with A signs exchanged at tick six | 1 | 8 |

The first two comparisons change one historical source sign across histories. The balanced pair compensates that difference at a second, unused address. The subsequent intervention swaps only the A signs across copies and keeps each tracer in place. It conserves the combined charge of the pair while changing each copy's charge. Each altered response matches its donor field by field. The single movie corresponds to separation with no further meetings during the test.

**Scope.** These are finite comparisons within the countercurrent gas. They isolate how a historical charge relation changes which material is needed to receive a fresh sign. Ordinary runs use no external controller. The geometry, available stock, measurement family and diagnostic interventions are supplied. A positive number of accessible histories alone tells us neither their probability under a given environment nor whether any unique individual persists.

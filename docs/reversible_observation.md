# Constructive observation and prospective recovery (RID 8)

RID 8 integrates reusable, standard-library implementations of the mathematical
manuscript v0.3 algorithms. These instruments concern exact finite reversible
systems; they do not select a phenomenal observer or establish scientific
priority. The supplied transitions, readout, preparation family, clock
reconfiguration and rollback remain assumptions. The six-checkpoint manuscript
verification bundle is a separate research record, not a runtime dependency.

## Constructive observation

`ReversibleObservation(readout, transitions, inverses, costs)` validates total
permutations and inverse pairs on a finite indexed state space. `C` is reserved
for XOR-recording the current binary readout into an independent bit. Moves
never depend on that recorder. `quotient()` uses the existing RID causal
minimiser, returning an equivalent reversible model and the class index of each
original state. Coordinate relabelling transports the readout and all moves.

For any supplied reversible word w, performing w, recording, and performing
its inverse implements the function r(T_w x) and restores x. Concatenation
implements XOR. Conversely every permitted predetermined closed program records
a sum of readouts along its prefixes. Hence all constructible functions form
exactly the GF(2) span of those readouts. `span(preparations)` computes the full
invariant pullback span, expanding only independent generators, and projects it
onto the requested preparations. `space_from_words` instead builds a lower bound
from a supplied word library; reaching the full projected width certifies
saturation. The latter is useful for preferring low-cost words. Neither rank
budget exhaustion nor failure of a restricted word library proves impossibility
in the unrestricted physical model.

```python
from rid_identity import ReversibleObservation

m = ReversibleObservation((0, 1), {'flip': (1, 0)}, {'flip': 'flip'})
space = m.span()
words = space.synthesize(0b01)
program = m.compile(words)
assert m.execute(program, 0) == (0, 1)
assert m.execute(program, 1) == (1, 0)
```

Bit i of an integer mask denotes preparation i; partial specifications use
`known=mask`. `synthesize` returns words or None when no combination in that
particular space satisfies the requested bits. `compile(shared=False)` uses
separate round trips. The default shared-prefix compiler visits a trie of the
odd-multiplicity words, recording once per marked vertex and reversing every
traversed edge. Thus restoration and the XOR result are preserved, while
redundant excursions can be removed. Its cost is minimal on that fixed prefix
tree, not globally optimal over physical transformation graphs, XOR bases or
adaptive policies. `execute` runs the actual physical maps; `cost` counts the
supplied operation weights.

## Prospective references

`prospective_profiles(values, transforms)` retains present and transformed
values. `preserves_equivalence` checks whether a transformation descends to the
old abstraction. `historical_conflicts(targets, evidence, transforms,
retained=...)` constructs the zero-error conflict graph: two old states with the
same retained record and the same new evidence under a known transformation
must be distinguishable by a reference symbol if their new targets differ.
`minimum_reference` exactly colours that graph within a search budget. A colour
is supplied side information, not necessarily autonomously measurable. The
minimum alphabet is the chromatic number in this known-transformation setting.
The graph does not guarantee transport under arbitrary unknown transformations.

## Adaptive reconstruction

`build_diagnostic_tree(supports, reorderings, targets=...)` searches for binary
splits by joining candidates whose possible responses overlap after a given
reordering. Optional equal-target edges ensure a target class is never split.
This is a sufficient balanced-split heuristic, not an exhaustive tree search.
It can fail even when other strategies exist. `compile_diagnostic` requires a
constructive space indexed by those response-class IDs, and solves the actual
partial binary specification; disjoint supports alone are insufficient unless
the projected space is saturated. A `DiagnosticTree` consumes one bit per
logical encounter and returns terminal candidates. The caller must implement
reconfiguration, the compiled experiment, fresh preparation, and rollback.

## Reproduce the conservative-ring benchmark

From the repository checkout:

```sh
python -m examples.reversible_observation_lab
python -m examples.reversible_observation_lab --full-audit
```

The benchmark regenerates the seven-site, four-excitation conservative system
with 720 six-gate schedules and all 35 physical states per schedule. Six
labelled external preparations are allowed for each diagnostic. No stored
certificate or third-party dependency is required. All-word quotient: 3,036
classes, of which 1,041 occur on the preparation family. Projected constructive
rank: 1,041. All 64 signed functions are available per known schedule; only 16
can be guaranteed by one schedule-independent program. There are 258 distinct
completed transformations and 720 distinct profiles under arbitrary known
positional reorderings. Exactly 26 historical conflict edges remain when the
old labelled profile and new unlabelled calibration are given; the graph needs
two colours. In the 80 ambiguous contexts, each of the five adjacent swap
experiments can be compiled into a single terminal diagnostic bit.

The rebuilt trees identify all 720 schedules with at most ten binary
encounters, or their 258 labelled profiles with at most nine. These worst-case
bounds are optimal by leaf counting. The particular functional tree can differ
from the archived manuscript tree because equivalent quotient classes and tie
breaks can be numbered differently. The default checks the compiled span
specifications for every decision and directly runs the first and last nodes;
full audit directly executes every compiled tree node on every physical state
of its candidates. Reordering and rollback are positional permutations, not a
physically constructed clock controller.

The full-identification shared-prefix compiler reproduces the manuscript mean
18,841.7042 counted operations, down from 64,487.8597 (70.78%). Physical cost is
not optimised by the binary-depth lower bound. `parity_error` and
`path_reliability` model independent recorder flips, not general gate noise:
a diagnostic with k independent recording errors of probability p has error
probability (1-(1-2p)^k)/2. Path success multiplies correct-decision
probabilities. This is not measured hardware performance. Costs exclude
preparation, reset, clock control, terminal measurement, controller memory,
computation and thermodynamic expenditure. Exact identification is relative to
the supplied finite family and absence of additional side channels.

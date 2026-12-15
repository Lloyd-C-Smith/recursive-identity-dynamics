# Run an experiment

Start with two histories you think might be interchangeable. Give both the same opportunities. A **probe** is one of those opportunities, and a **reading** is the result you decide to record. Each history gets a separate trial for each probe.

There are three ways in. Use `Experiment.replay` for a model you can step, `Experiment.measure` for a simulator you can call, or [CSV](#csv) for existing measurements. They produce the same table.

## Dynamics

Imagine a receiver that shows the bit from two inputs ago. It looks silent immediately after any pair of inputs. Can we tell which pair it received?

```python
from rid_identity import Experiment

def delay_line(edit=None):
    return Experiment.replay(
        histories=("00", "01", "10", "11"),
        inputs=("0",),
        start=lambda: "000",
        step=lambda state, bit: bit + state[:2],
        observe=lambda state: state[-1],
        horizon=2,
        intervene=edit,
        check=True,
    )

line = delay_line()
assert line.curve == ((0, 1), (1, 2), (2, 4))
```

For each trial the model starts from scratch. It consumes the history, applies any intervention once, receives a future sequence, then returns the last reading. A future can be empty. Here the only future input is silence. Every history is a string or tuple of events. Future inputs can be different from past events.

The [network example](../rid_identity/studies.py) uses three nodes running a shared local rule. It has the same measured responses as this delay line. One can test how far the agreement extends by adding probes.

Run the remaining snippets in the same Python session.

## Observation

```python
assert line.groups(1) == (("00", "01"), ("10", "11"))
w = line.witness("00", "01")
assert (w.depth, w.probe, w.left, w.right) == (2, ("0", "0"), "0", "1")
```

At depth one, reading the receiver reveals the first bit. One tick later the second bit arrives. A witness is the earliest probe that returns different readings for the selected histories. The first probe in the supplied order breaks ties. `None` means the table contains no separating test for that pair.

The curve counts groups using **all probes up to each depth**. Two histories agree if every included reading agrees. Additional probes can split a group. They can never merge groups because the earlier readings stay in the record. To study how distinctions fade over time, compare separate snapshots with individual deadlines.

## Intervention

```python
cleared = delay_line(lambda state: "00" + state[-1])
changes = line.effects(cleared, success=lambda bit: bit == "1")
assert (changes.retained, changes.lost, changes.gained, changes.failed_both) == (0, 4, 0, 8)
```

Clearing the two upstream cells preserves every immediate reading. It removes all four later positive readings from the twelve matched trials. The word `success` names the outcome being counted. Here it means seeing a one. A different question might count correct transmission of a zero as well.

`effects` aligns by history and probe labels, even when the rows or columns move. It requires the same histories, probes and depths. For a causal interpretation, keep all other relevant conditions fixed, including the future inputs and randomness. A table of unrelated observations cannot supply that control.

## Memory

```python
assert line.sufficient(lambda history: history[0], depth=1)
assert not line.sufficient(lambda history: history[0], depth=2)
```

A proposed memory is sufficient when two histories with the same memory always have the same measured response profile. The first bit works for one tick. With a longer window it loses information. This is a test of the chosen summary on the measured histories. A process may have access to less information than the analyst.

## Continuity

```python
copy = Experiment.measure(
    histories=("west", "north", "east", "south"),
    probes=line.probes,
    response=lambda name, probe: line.rows[
        ("east", "north", "west", "south").index(name)
    ][line.probes.index(probe)],
    depth=len,
)
assert [line.continuity(copy, d).bijections for d in (0, 1, 2)] == [24, 4, 1]
assert line.continuity(copy).candidates["10"] == ("west",)
```

Every new label could correspond to every old label at the start. After one tick the histories split into two pairs, leaving four complete assignments. At two ticks only one assignment preserves every response.

The criterion here is matching behaviour on a common panel. A duplicate can also match. The result keeps all candidates, including empty sets and shared successors. Complete pairings exist exactly when each profile occurs equally often on both sides. A block of size $m$ contributes $m!$ pairings, and independent block counts multiply. For physical ancestry, asymmetric eligibility or symmetry constraints use [the general continuation tools](individuation.md).

## Measure a function

If a simulator already accepts a setup and an intervention, pass those directly. RID calls `response(history, probe)` on every combination. Depth is a nonnegative integer cost or delay assigned to a probe. Without a depth function every test counts at depth zero.

```python
from rid_identity.access import turn

turns = Experiment.measure(
    histories=("A", "B"),
    probes=(-1, 1),
    response=lambda history, side: len(turn(history, side).reads),
)
assert turns.rows == ((3, 0), (0, 3))
```

Use [decision comparisons](decisions.md) when the probes represent possible actions. To share the measurements in an interactive file, render the same experiment.

```python
from pathlib import Path
from rid_identity.reporting import report_data, html_report

report = report_data(turns, name="Turns", description="How many contacts follow?")
Path("turns.html").write_text(html_report(report), encoding="utf-8")
```

## CSV

From the checkout run the following command.

```sh
python -m rid_identity --csv examples/histories.csv --html my-report.html
```

Use the exact header below. The first column identifies the trial history. A probe has one depth throughout the file. Each history and probe pair requires exactly one outcome.

```csv
history,probe,depth,response
ABC,read A,0,hit
BAC,read A,0,hit
ABC,insert D then read A,1,miss
BAC,insert D then read A,1,hit
```

```python
from io import StringIO
from rid_identity.reporting import from_csv

measurements = from_csv(StringIO("history,probe,depth,response\nA,try,0,1\nB,try,0,0\n"))
assert measurements.curve == ((0, 2),)
```

CSV preserves text, including leading zeros. Supply a scoring function such as `int` to interpret numeric strings for decisions. For repeated experiments, include the trial or seed in the history label. The CLI accepts `--csv -` for standard input. `--json` returns a list of reports with display labels, rows, depths and curves. The order of histories and probes matches their first appearance. Rows contain presentation strings. Keep the original table for typed analysis.

## Cost and reproducibility

- Use distinct hashable labels and hashable readings with stable equality. Use immutable snapshots. Reset the model for each cell. A replay check repeats the complete table in reverse order and rejects inconsistent outcomes.
- With $n$ histories, $k$ future input symbols and horizon $d$, replay measures $n(1+k+\dots+k^d)$ cells. The default limits are 100,000 cells and 2,000,000 calls to `step`. The step budget includes the history and any replay check. The cell budget counts distinct cells. Increase `max_cells` and `max_steps` explicitly for larger experiments.
- For an exact comparison over all finite input sequences of a fully specified finite machine, see [the transition quotient](observer_organisation.md). A finite probe panel answers the question for the measured choices.

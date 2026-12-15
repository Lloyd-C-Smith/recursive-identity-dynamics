# RID user guide

A process leaves a trace. The trace changes which interactions are possible. Those interactions can alter what the process retains and how it responds next. RID lets you test each part of that loop with an explicit comparison.

## Start here

Use the [offline lab](../examples/observation-lab.html) for a first look. Save the file from GitHub and open it in a browser. For the conceptual background, read [Observer and observed](observers.md). For the full list of models and experiments, use the [research map](research.md).

The [Experiment interface](experiments.md) works with models, functions and measured tables. Each row is one history. Each column is a test performed under the same conditions across histories.

| Operation | Question |
|---|---|
| `Experiment.replay` | How do responses develop under a specified local or global rule? |
| `Experiment.measure` | What happens when I run my own simulator on every history and probe? |
| `groups`, `curve`, `witness` | Which differences can a measurement reveal, and when? |
| `sufficient` | Which part of the past do I need to retain? |
| `effects` | What changes under a matched intervention? |
| `continuity` | Which correspondences remain possible after replacement or relabelling? |
| `decide`, `value_of_information` | When could a record improve an action, and what does a given policy achieve? |

### Seven worked examples

Run `python -m rid_identity` from a checkout. Install with `python -m pip install .` for the shorter commands below. Add `--html result.html` for an offline comparison or `--json` for structured output.

| Command | Experiment |
|---|---|
| `rid retry` | C84. Follow an unread signal to its next encounter and redirect a trace left by another input. |
| `rid spares` | C78. Skip a single contact in two different layouts and check which input each can ever reach. |
| `rid cache` | Insert new keys into a full Python LRU cache and compare which items survive. Reset the recency order and count changed responses. |
| `rid network` | Send pulses along a line of three relays. Match histories across a fresh copy as signals reach the far end. |
| `rid controller` | Compare a calibrated policy to the best available action before and after a change of wiring. |
| `rid particles` | Replay two encounters and redirect the outgoing particle once. |
| `rid recovery` | Delay a reading or remove an earlier recruitment event, then compare three signals at five deadlines. |

The [study definitions](../rid_identity/studies.py) use the same public interface as a new model. The [decision guide](decisions.md) derives the condition for a strict advantage and tests it on the larger C72 population.

## A cache experiment in five lines

```python
from rid_identity import studies

cache = studies.cache()
print(cache.curve)
print(cache.witness("ABCDE", "BACDE"))
print(cache.effects(studies.cache(reset=True), success=bool))
```

The cache holds five keys. We visit the same keys in 24 different orders, always ending in E. Every lookup hits at first. As new keys arrive, the cache evicts the least recently used key. What leaves first reveals what happened earlier.

| New keys inserted, up to | Histories we can tell apart |
|---:|---:|
| 0 | 1 |
| 1 | 4 |
| 2 | 12 |
| 3 | 24 |

Now read the five original keys in the same order before every test. All 24 histories behave alike again. **The total stays at 336 hits out of 480.** Comparing the trials individually reveals 60 lost hits and 60 new ones. An average alone would miss the entire effect.

## Run RID in your own project

From the repository root, run `python -m pip install .` to install the `rid_identity` package and the `rid` command. To try the tools directly from the checkout, use `python -m rid_identity`.

- The [experiment guide](experiments.md) shows how to compare your own model or measurements.
- The [research map](research.md) connects the physical questions to experiments and controls.
- The [toolkit guide](toolkit.md) covers graph dynamics, symbolic inference and reversible circuits.
- The [replay index](access.md) and [decision models](evidence.md) explain what each numerical result tests.

## Reproduction

From the repository root, run the public studies, the independent comparisons and the regression tests.

```sh
python -m rid_identity
python -m examples.compare_histories
python -m examples.access_lab
python -m examples.observer_lab
python -m unittest discover -v
```

The checkout contains the `examples` directory. The installed package includes the runtime, CLI, offline report template and replay data. To refresh the bundled lab after editing the template or a study, run `python -m rid_identity --html examples/observation-lab.html`. The [report tests](../tests/test_reporting.py) compare the bundled copy with a fresh simulation.

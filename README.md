# Recursive Identity Dynamics

**A computational framework for studying the emergence of observers, individuality and agency in physical systems.**

Imagine a universe made of particles that move, collide and move on. The same rules apply everywhere. Nothing in those rules names an observer or tells us where one ends and the rest of the world begins.

**How could a distinction between observer and observed arise inside such a universe?**

Recursive Identity Dynamics (RID) investigates this question with mathematical models and experiments you can run. Change one event. Follow the difference through the world. Find out which processes can detect it, what they retain and whether their own activity changes what they can encounter next.

[Try the offline lab](#run-an-experiment) · [Research map](docs/research.md) · [Build your own](docs/experiments.md) · [Python toolkit](docs/toolkit.md)

## The whirlpool

Water enters a whirlpool, circles and leaves. The circulation can outlast every drop that helped form it.

Now imagine a wave passing through. It alters the circulation just enough to change which waves can enter next. By the time the next wave arrives, the water that encountered the first has gone.

Where does the memory of that wave reside? If the whirlpool splits, which circulation continues the original? Could its encounters with the pond change how it responds when the current turns?

In RID, **recursion** enters when an encounter changes the conditions for a later encounter. **Identity** becomes a question about what continues through those changes and whether the evidence picks out a unique successor.

## Explore by question

| Area | What can we test? |
|---|---|
| Formation | [Where does a capacity to receive signals arise when every site is eligible?](docs/closed_reception.md) |
| Perspective | [Can two receivers see the same history while depending on different events elsewhere?](docs/transport.md) |
| Integration | [Can separate parts bring their information together before a deadline?](docs/observer_organisation.md#perspective-and-reciprocal-integration) |
| Memory | [What carries a record after every original particle has left?](docs/countercurrent.md) |
| Individuality | [When processes meet and separate, does the evidence identify a unique continuation?](docs/individuation.md) |
| Reconstruction | [Can one signal help rebuild the pathway that admits the next?](docs/reconstruction.md) |
| Agency | [Can a process use a trace of its own activity to change what it does?](docs/observers.md#agency) |
| Adaptation | [Can experience change which evidence overturns a preference?](docs/evidence.md#revising-a-preference) |
| Exploration | [When is it worth taking a worse chance now to find something out?](docs/evidence.md#the-price-of-finding-out) |
| Recovery | [Can a process regain access to the very signal it missed?](docs/evidence.md#another-chance) |

## Run an experiment

[Download the observation lab](https://github.com/Lloyd-C-Smith/recursive-identity-dynamics/raw/refs/heads/main/examples/observation-lab.html) and open the saved HTML file in a browser. It includes seven offline experiments with precomputed results.

To calculate the results yourself, run these commands with Python 3.10 or later. The runtime uses the standard library.

```sh
git clone https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git
cd recursive-identity-dynamics
python -m rid_identity --html observations.html
```

Open **observations.html** and start with **Retry**.

Two moving roles meet a signal called D5. They lack a reserve particle, so the signal passes through unread. Later they encounter D7. In one run, that encounter leaves a trace that brings them back to D5 with a different combination of signs. **The reserve is still missing. This time they can read the signal.**

| In the [38-particle experiment](docs/evidence.md#another-chance) | D7 positive | D7 negative |
|---|---:|---:|
| First encounter with D5 at tick 2 | Miss | Miss |
| First successful reading of D5 | Tick 23 | Never |
| Distinct inputs reached over the entire repeating trajectory | 3 | 4 |

Try **Redirect the trace at tick 12**. The earlier readings stay the same. Now neither run gets D5. We can check “never” because the complete labelled state eventually repeats.

Which outcome is better? Recovering a particular input and reaching more inputs give opposite answers. The experiment makes us say what we value. **Could a process acquire its own reason to favour one outcome?**

## What survives a change of material?

In a [second experiment](docs/countercurrent.md#matched-histories), two histories arrive at the same place at the same time. Every particle involved in the earlier encounters has departed. Try the same 64 possible incoming fields after each history and count the distinct patterns of motion that follow.

| Intervention | First history | Second history |
|---|---:|---:|
| Keep a reserve available | 8 | 8 |
| Make it inert | 8 | 1 |
| Also balance the starting charges across runs | 8 | 1 |
| Exchange one inherited sign between the balanced runs | 1 | 8 |

Eight patterns distinguish all eight possible sequences of three signals. With one pattern, every tested future looks the same. Exchanging a single sign moves the dependence on the reserve from one run to the other.

```sh
python -m examples.material_turnover_lab
python -m examples.observer_lab
```

## What can the process itself find out?

In the [turning experiment](docs/access.md#c72--the-cost-of-missing-a-trace), a process reaches the same local situation through two histories. Turning left opens three more encounters in one history and none in the other. Turning right reverses the outcomes.

The process turns right both times.

From outside we can see which trace would help. For the process to use it, the trace has to reach the right place before the turn. [Later experiments](docs/evidence.md) test when earlier outcomes change how a process uses the same new cue. The [open question](docs/observers.md#the-next-test) is how that ability could arise and be revised by the process itself.

## Work with RID

- [Observer and observed](docs/observers.md) explains the research programme and the tests behind each claim.
- [Research map](docs/research.md) connects earlier work to selected results through C84, including [28 particle replays](docs/access.md).
- [Experiment guide](docs/experiments.md) shows how to use a Python function, a simulator or a [CSV file](examples/histories.csv).
- [Decision guide](docs/decisions.md) compares the value of information with a process's actual behaviour.
- [User guide](docs/guide.md) covers installation, the command line and reproducibility.

```sh
python -m rid_identity spares --json
python -m examples.access_lab
python -m unittest discover -v
```

Lloyd Christopher Smith · [MIT licence](LICENSE)

# Recursive Identity Dynamics

**RID gives a Python agent a persistent identity that shapes its choices.** A new RID starts with a name, a purpose and weighted priorities for curiosity, care and continuity. When your program offers several actions, RID weighs them against those priorities and its experience. Reopen the same SQLite database and the same self picks up where it left off.

## Install

RID 2.2 runs on Python 3.10 or later and has no third-party runtime dependencies. Install the SDK from `main` or run `python -m pip install .` from a checkout.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@main"
```

## Meet RID

In the simulated sound archive, RID is offered two ways to listen to a four-note call. It chooses to isolate the signal. Playback cuts out the voice that answers the call. The archive reports that loss. When the archive reopens, RID gets the same options and chooses to play both channels. Its priorities held steady. Experience changed what it expected to hear.

To see both encounters and RID’s reasons, run this from the repository root.

```shell
python -m examples.meet_rid
```

The same decision fits inside a Python program. The host supplies an estimated effect between −1 and +1 for each priority an action touches, executes the selected action and reports the outcome it observed. [Full archive example](examples/meet_rid.py)

```python
from rid_identity import Identity

situation = "How should I listen to this call?"
options = {
    "isolate the signal": {"curiosity": 0.9, "care": 0.4, "continuity": 0.6},
    "play both channels": {"curiosity": 0.62, "care": 0.7, "continuity": 0.6},
}

with Identity("archive.sqlite3") as agent:
    me = agent.self_model
    first = me.choose(situation, options, event_id="first-listen")
    print(first.action)  # isolate the signal
    me.reflect(first.event_id, {"continuity": -1}, event_id="playback-report",
               note="Playback left out the answering voice.")

with Identity("archive.sqlite3") as agent:
    me = agent.self_model
    second = me.choose(situation, options, event_id="second-listen")
    print(second.action)  # play both channels
    print(me.who_am_i())
```

Curiosity, care and continuity start with weights of 50%, 30% and 20%. The expected continuity of isolating the signal starts at +0.6. RID gives the current forecast and each past observation equal weight. After the reported outcome of −1, its estimate becomes −0.2. That lowers the overall score for isolating the signal from 0.69 to 0.53. Playing both channels still scores 0.64.

## Working with an identity

| To… | Use |
| --- | --- |
| Resume the same self | Reopen `Identity(path, identity_id)` with the same file and key. The default key is `"rid"`. |
| Read its identity | `me.profile()` returns its stable ID, name, purpose, priorities and version. `me.who_am_i()` introduces it and recalls its latest reported outcome. |
| Give it a different starting point | Call `me.form(name, purpose, priorities)` before its first profile read, introduction or choice. RID normalises positive weights to sum to one. |
| Learn from a choice | Call `me.reflect(decision.event_id, outcomes, note=…)` once per choice. Reuse an action key across encounters to carry its experience forward. |
| Change its direction | Use `me.reorient(name=…, purpose=…, priorities=…, reason=…, expected_version=…)`. Its ID and experience carry forward. |
| Revisit a decision | `decision.reason` explains a choice. `me.history(after=0, limit=100)` returns a page of self events and their original results. |

RID also keeps standing commitments. An agent can carry an approved instruction between sessions, record conflicting evidence and explain which instruction was in force at a particular point. [Commitment API and examples](docs/commitments.md)

**Upgrading from 2.1.** Opening a 2.1 database with 2.2 upgrades it in place and preserves its commitments and history. Upgrade all processes that share the file together, since 2.1 cannot reopen the newer format.

## Research and development

The original symbolic model gives the `self` token a privileged role and tracks its strength over time. In the SDK, the starting identity is explicit and the estimated consequences of its actions change with experience. The research notes describe the symbolic model and predictive-control experiments. [Research foundations](docs/research.md)

From a checkout, install the research driver’s dependency and run the full suite.

```shell
python -m pip install -r requirements.txt
python -m unittest discover -v
```

Created by **Lloyd Christopher Smith**. [MIT licence](LICENSE) · [Original software citation on Zenodo](https://doi.org/10.5281/zenodo.21131741)

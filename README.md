# Recursive Identity Dynamics (RID)

**RID remembers who it is and uses experience to choose what to do next.** In version 2.2, RID has a persistent self with a name, a purpose and priorities that shape its choices. Reopen its database tomorrow and it can introduce itself, recall what happened and use that experience in its next decision.

For example, a simulated sound archive offers RID two ways to listen to a four-note call. RID chooses to isolate the signal. The archive reports that playback left out the voice that answered it. After a restart, the archive offers the same options with the same estimates. This time RID chooses to play both channels, and the reply comes through. Its experience changed what it expects from isolating the signal.

The engine runs inside your Python process. Your program supplies the available actions and reports the consequences it can observe. RID supplies the choice and a reason for it. The SDK also stores standing commitments, such as an approved brief, and the evidence that supports or challenges them.

The original symbolic model privileges the `self` token and tracks its strength as symbols interact. The 2.2 SDK seeds an explicit self with a purpose and weighted priorities. Those priorities and the recorded effects of earlier actions directly shape the SDK's next choice. [Original symbolic model](docs/research.md#the-self-as-a-privileged-attractor).

## Install

Use Python 3.10 or later. The development branch is installable directly from GitHub.

```shell
python -m pip install "git+https://github.com/Lloyd-C-Smith/recursive-identity-dynamics.git@rid-v2"
```

From a checkout, use `python -m pip install .`. The installed SDK uses only the Python standard library. SQLite is embedded in the Python process.

**Upgrading from 2.1.** Opening an existing RID database with 2.2 automatically upgrades its file format and preserves its commitments and history. The 2.1 SDK rejects the upgraded file. Upgrade all processes that share a database together before reopening it.

## Meet RID

Run the archive example from the repository root. It creates a temporary database, closes it between encounters and prints RID's ID, first-person account, choices and playback.

```shell
python -m examples.meet_rid
```

In your own program, keep the database file and reuse the same identity key. On first use, RID forms a self with a stable ID. Its starting purpose is “I explore unfamiliar things, care for what is entrusted to me, and carry useful discoveries forward.” Curiosity, care and continuity carry weights of 50%, 30% and 20%.

```python
from rid_identity import Identity

situation = "An unfamiliar four-note call turns up in our sound archive. How should I listen?"
options = {
    "isolate the signal": {"curiosity": 0.9, "care": 0.4, "continuity": 0.6},
    "play both channels": {"curiosity": 0.62, "care": 0.7, "continuity": 0.6},
}

with Identity("archive.sqlite3", "rid") as agent:
    me = agent.self_model
    print(me.who_am_i())
    self_id = me.profile().self_id
    first = me.choose(situation, options, event_id="first-listen")
    print(first.action)  # isolate the signal
    # The archive can observe that isolating the call dropped the reply.
    me.reflect(first.event_id, {"continuity": -1.0},
               note="Playback left out the answering voice.", event_id="playback-report")

with Identity("archive.sqlite3", "rid") as agent:
    me = agent.self_model
    assert me.profile().self_id == self_id
    second = me.choose(situation, options, event_id="second-listen")
    print(second.action)  # play both channels
    print(second.reason)
```

`choose` accepts an estimated impact from −1 to +1 for each priority an option affects. RID weights those estimates by its priorities. Here the two options initially score 0.69 and 0.64. The archive reports just one outcome, a loss of continuity. For that action, RID combines its supplied continuity estimate (+0.6) with its recorded outcome (−1), giving a new prediction of −0.2. Its overall score drops to 0.53. Playing both channels now scores higher at 0.64. [Runnable archive example](examples/meet_rid.py).

The host executes the chosen action and can record one reflection per decision. Reports accumulate by action key and priority. The next prediction gives the current estimate and each prior observation equal weight. Use the same key across encounters where that experience should carry forward. If options tie, the first listed wins. The first-person account comes from stored state, so the example runs without a language model or network service.

| When you want to… | Public API |
| --- | --- |
| Read the current self | `me.profile()` returns the stable self ID, name, purpose, priorities, version and counts of decisions and reflections. `me.who_am_i()` describes it in the first person. |
| Give a new identity a different starting point | Call `me.form(name, purpose, priorities)` before reading the profile or making its first choice. Give each priority a positive weight. RID normalises the weights to sum to one. |
| Change the purpose or priorities of an existing self | Call `me.reorient(name=…, purpose=…, priorities=…, reason=…, expected_version=me.profile().version)`. The self keeps its ID and experience. |
| Revisit how a self changed | `me.history(after=0, limit=100)` reads a page of its events. Self events and commitment changes have separate history cursors. |

## Give an agent standing commitments

Choose a durable file and a stable identity ID. Reuse both whenever the agent restarts. This example gives a drafting agent a standing instruction, then records a correction from its editor.

```python
from rid_identity import Identity

with Identity("agents.sqlite3", "drafting-agent") as agent:
    brief = agent.commit(
        "handover.format", "One-page summary",
        source="approved-brief", reason="The team approved a one-page handover.",
        event_id="brief-17",
    )
    # Read active commitments before assembling the agent's task or model input.
    print(agent.context())  # {'handover.format': 'One-page summary'} on first run

with Identity("agents.sqlite3", "drafting-agent") as agent:
    review = agent.observe(
        "handover.format", "challenge",
        source="editor", reason="The revised brief calls for two pages.",
        expected_version=brief.after.version, event_id="editor-28",
    )
    print(review.before.status, review.after.status)  # active contested
    print(agent.explain("handover.format").effective_evidence[0].reason)
    # The contested instruction is withheld from active context.
    agent.revise(
        "handover.format", "Two-page summary",
        source="brief-owner", reason="The owner approved the revised brief.",
        expected_version=review.after.version, event_id="approval-31",
    )
    print(agent.context())  # {'handover.format': 'Two-page summary'}
```

The host translates observations into `support` or `challenge` signals and assigns a stable source identifier. It decides how to handle an unresolved instruction, for example by pausing a draft for review. A challenge changes the standing of the existing value. To set a replacement, the host calls `revise` with the replacement text and its provenance. [Run the complete example](examples/agent_memory.py).

## What enters active context

A declaration starts active. For the current declaration, each source contributes its latest observation. Two messages from the same editor therefore contribute one current position. All accepted messages remain in the history. Source IDs identify distinctions made by the host. The host is responsible for the independence and authority of its source IDs.

| Status | Rule | Included in `context()` |
| --- | --- | --- |
| `active` | Zero challenges, or supporting sources outnumber challenging sources | Yes |
| `suspended` | At least two sources challenge and they outnumber supporting sources | No |
| `contested` | Every other case with a challenge, including a tie or a lone unopposed challenge | No |
| `retired` | Explicit withdrawal through `retire` | No |

Further observations can restore a contested or suspended commitment to active status. A revision starts a fresh declaration and clears its current votes. Only an explicit revision reopens a retired commitment. These thresholds are the product's default decision rules. The historical symbolic attractor and predictive-control models are documented in the [research foundations](docs/research.md).

## Explain, replay and resume

Every accepted commitment write returns a `Change` with the previous commitment, its new version and the triggering evidence. The first declaration has `before=None`. Each commitment carries its own version. Each identity also has an event sequence spanning all its commitments.

| API | Result |
| --- | --- |
| `agent.get(key)` | Current value, status and version, or `None` for an unknown key |
| `agent.context()` | A fresh dictionary of active key/value pairs |
| `agent.explain(key)` | Declaration, latest effective observation per source, and any retirement decision, with source, reason, event ID and sequence. Pass `at=n` to explain a previous decision. |
| `agent.snapshot()` | All commitment states and a consistent, identity-scoped history cursor |
| `agent.context(at=n)` / `agent.snapshot(at=n)` | Reconstruct the state at an earlier cursor, including the empty state at zero |
| `agent.history(after=n, limit=100)` | Changes strictly after the cursor, oldest first. An optional key restricts the page to one commitment. |
| `agent.retire(key, source=…, reason=…, expected_version=…)` | Explicitly withdraw the value and record why |

For provenance, save the snapshot sequence alongside the output an agent produces. Later, the host can recover the instructions it supplied and the evidence behind them.

```python
with Identity("agents.sqlite3", "drafting-agent") as agent:
    checkpoint = agent.snapshot()
    instructions_for_this_draft = checkpoint.context()
    cursor_for_this_draft = checkpoint.sequence
    # Later, even after additional reviews or revisions
    assert agent.context(at=cursor_for_this_draft) == instructions_for_this_draft
```

**Retries.** Pass a stable `event_id` when upstream systems may redeliver a message. An identical command returns the original receipt, even after later revisions. Reusing the ID with a different payload raises `EventConflictError`. Omitting the ID creates a new event each time.

**Concurrent updates.** `revise` and `retire` require the version the host reviewed. A stale write raises `VersionConflictError`. Supply `expected_version` to `observe` when evidence concerns a specific previously read version. Without it, the observation applies to the value current at the time of the write. SQLite commits the evidence and current state together. Each agent ID scopes its own keys, event IDs and cursor within the database.

## Development

Run these commands from the repository root.

```shell
python -m pip install .
python -m examples.meet_rid
python examples/agent_memory.py
python -m pip install -r requirements.txt
python -m unittest discover -v
```

The extra requirement installs PyYAML for the symbolic research driver. The earlier command `python -m rid_v2` still runs the predictive-control experiments. The research notes include the model definitions, inputs and measured results. [Research documentation](docs/research.md).

## Authorship and licence

Created by **Lloyd Christopher Smith**. RID is distributed under the [MIT licence](LICENSE).

Historical software citation: Lloyd Christopher Smith (2026), *Recursive Identity Dynamics*, v1.0.0. [Zenodo](https://doi.org/10.5281/zenodo.21131741).

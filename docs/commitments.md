# Standing commitments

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

The host translates observations into `support` or `challenge` signals and assigns a stable source identifier. It decides how to handle an unresolved instruction, for example by pausing a draft for review. A challenge changes the standing of the existing value. To set a replacement, the host calls `revise` with the replacement text and its provenance. [Run the complete example](../examples/agent_memory.py).

## What enters active context

A declaration starts active. For the current declaration, each source contributes its latest observation. Two messages from the same editor therefore contribute one current position. All accepted messages remain in the history. Source IDs identify distinctions made by the host. The host is responsible for the independence and authority of its source IDs.

| Status | Rule | Included in `context()` |
| --- | --- | --- |
| `active` | Zero challenges, or supporting sources outnumber challenging sources | Yes |
| `suspended` | At least two sources challenge and they outnumber supporting sources | No |
| `contested` | Every other case with a challenge, including a tie or a lone unopposed challenge | No |
| `retired` | Explicit withdrawal through `retire` | No |

Further observations can restore a contested or suspended commitment to active status. A revision starts a fresh declaration and clears its current votes. Only an explicit revision reopens a retired commitment.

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
from rid_identity import Identity

with Identity("agents.sqlite3", "drafting-agent") as agent:
    checkpoint = agent.snapshot()
    instructions_for_this_draft = checkpoint.context()
    cursor_for_this_draft = checkpoint.sequence
    # Later, even after additional reviews or revisions
    assert agent.context(at=cursor_for_this_draft) == instructions_for_this_draft
```

**Retries.** Pass a stable `event_id` when upstream systems may redeliver a message. An identical command returns the original receipt, even after later revisions. Reusing the ID with a different payload raises `EventConflictError`. Omitting the ID creates a new event each time.

**Concurrent updates.** `revise` and `retire` require the version the host reviewed. A stale write raises `VersionConflictError`. Supply `expected_version` to `observe` when evidence concerns a specific previously read version. Without it, the observation applies to the value current at the time of the write. SQLite commits the evidence and current state together. Each agent ID scopes its own keys, event IDs and cursor within the database.

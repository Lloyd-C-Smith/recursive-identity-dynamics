# Predictive state discovery

RID 5.2 adds exact bounded discovery of latent predictive states from reset histories, with no supplied hidden-state alphabet or transition table. This is a small deterministic Moore-machine learner, not a general discovery of physical variables or meanings.

```python
from rid_identity import discover_memory

g = discover_memory(
    ("flip", "read"), ("0", "1"),
    [((), "0"), (("flip",), "0"), (("read",), "0"),
     (("flip", "read"), "1")],
)
print(g.minimum_states, g.witness)
print(g.diagnostic())
```

## Assumptions and search

Every observation is a pair (action sequence, final output), obtained from the same reproducible reset. The host supplies the finite input and output alphabets, the observations, and permission to perform queries. The unknown system is modelled as a total, stationary deterministic Moore machine; an output is attached to each predictive state. The state count and transitions are not supplied.

The search enumerates state counts in increasing order and retains all compatible machines of the smallest size, up to isomorphism fixing the reset state. Reachable machines are numbered by breadth-first traversal in sorted action order. Output labels of unobserved states are enumerated. No larger machines are retained once a minimum size fits. Thus unanimity is conditional on the minimum-size assumption, NOT proof of model correctness. The integer labels are bookkeeping, not semantic distinctions.

Limits: at most six states, five actions, eight outputs, with default search bounds of four states, 200,000 raw transition tables and 4,096 compatible models. Exceeding a search budget raises MemoryLimit; the engine does not claim an exhaustive result from a truncated search. Inconsistent evidence or failure to find a model within the state bound raises ValueError. Complexity is exponential in the bounds; this is deliberately a small-world exact experiment.

## Missing distinctions

A non-None witness contains two observed histories and a common nonempty continuation. Their reported outputs agree before the continuation and disagree afterwards. Under reproducible deterministic reset conditions this falsifies the model in which the current output alone determines future outputs under a given action. Absence of a witness is not proof of sufficiency. The inferred predictive states can encode distinctions not directly visible, but this does not identify a unique physical implementation or independently ground semantics.

`possible_outputs(word)` returns all outcomes across retained models. `validate` separates exact agreement, compatible ambiguity and contradictions. `diagnostic` searches bounded unobserved action sequences for a split among retained models, minimizing the largest outcome bucket and breaking ties by length and lexical order. No diagnostic does not imply completeness: larger models or longer experiments may differ. The host must independently validate even a unanimous model. The learner does not execute actions or change itself autonomously.

`grammar()` derives a transition grammar over the unique minimum-size model when one exists; if several models remain, it raises ValueError rather than privileging one. The resulting grammar is conditional on that inferred model and inherits the grammar module's budgets.

## Reproducible experiment

Run `python -m examples.memory_lab`. With two actions and two visible outputs, the initial 15 observations fit one three-state machine. It fails 654 of 1,984 held-out length-six-to-ten predictions. A separate length-four validation counterexample forces four states and leaves 16 minimal models; four minimax diagnostic queries distinguish them. The final 20 observations fit one four-state machine, which correctly predicts all 1,984 held-out words and yields six transformation classes. The visible-only control fits two states. A delayed-change adversary agrees on every training observation but contradicts 1,920 held-out outcomes. Adding its first counterexample rules out the four-state bounded model class. These are deterministic simulations, not evidence of consciousness or spontaneous meaning. The explicit state-reset protocol and model family remain supplied; the external experimenter initiates model expansion.

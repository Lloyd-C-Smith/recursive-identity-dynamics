# Active model revision and diagnostic inference

RID 5.4 automates bounded experimental selection and refitting. It does not require an agent identity, intrinsic goals, semantics or a self-model.

## Active predictive-state learning

```python
from rid_identity import learn_reset

def measure(word):
    # The host supplies a permitted, reproducible reset experiment.
    return str(word.count("toggle") % 2)

run = learn_reset(("toggle",), ("0", "1"), measure, budget=8)
print(run.status, run.spent, run.model.minimum_states)
```

`learn_reset` repeatedly invokes the existing minimum-state deterministic Moore-machine inference. It begins with no model unless seed evidence is supplied. Each experiment is a word from the finite menu of allowed input sequences of length at most max_depth, including the empty word. All callback invocations count against the experiment budget (seed observations do not); no previously observed word is repeated.

The active policy uses a one-step minimax diagnostic to divide compatible minimum-size models when possible. When there is no diagnostic, it chooses the shortest lexically first untested word for coverage, even if the current model is unique. The coverage comparison policy always uses this fixed order. After each observation it refits over the entire bounded family in increasing state-count order. Each step records the prior possible outputs, actual outcome, contradiction flag, and previous and new model sizes and candidate counts. Contradiction with the prior model is not a contradiction with every larger model.

The run returns budget_exhausted, menu_exhausted, model_rejected (no compatible machine within the state bound), or search_limit (a computational bound was exceeded). The latter two statuses return no current model, rather than a stale incompatible one. Input or callback errors propagate. A zero-budget run with no seed contains no model. The defaults and limits of the memory module still apply. Query depth and query-count limits bound the menu; the transition-table and model-count limits apply per fit, not cumulatively. The experiment budget counts calls, not total action length, runtime or monetary cost. The callback must enforce authorization and real resource limits; the library does not grant permissions.

A unanimous minimum-size model can be wrong. The fallback does not certify a model outside the query menu, and none of the returned statuses is a proof of global convergence. The system revises an inferred model, not its own source code or its hypothesis-class assumptions. The host supplies the alphabets, reset mechanism, candidate representation family and intervention menu.

## Diagnostic inference

`diagnose(models, queries, measure, budget=...)` performs exact discrimination of caller-supplied deterministic response tables. Each model must predict every allowed query. It selects untested queries minimizing the largest remaining outcome bucket and retains all hypotheses consistent with the reported outcomes. Status unique_in_family is conditional on the model family; indistinguishable_in_menu means all remaining models agree on every untested allowed query. A budget shortage and a fully rejected family have separate statuses. Unlike learn_reset, this routine stops when there is no discriminating query; it does not validate predictions on which all remaining models agree. It cannot establish the family is correct.

The example supplies three binary factors w (world), s (sensor) and r (reference) and three diagnostic channels w XOR s, s XOR r and r. Without the final independent channel, simultaneously complementing all three factors preserves both observations. With all three, each assignment is uniquely recoverable. These are experimental role assignments, not independently discovered self/world boundaries. Renaming the models leaves diagnostic query choices unchanged.

## Reproducible controls

Run `python -m examples.revision_lab`.

- In the flip/read world with 20 queries, active selection discovers four states and predicts all 1,984 longer held-out sequences. Coverage alone retains three states and predicts 1,330 exactly.
- In a fixed-seed suite of 48 random deterministic worlds (16 each with two, three and four generating states, not necessarily all reachable or distinguishable), active selection wins seven paired comparisons and ties 41. No losses occurred in this particular small benchmark. Exact held-out scores count ambiguity as not exact. This is not a universal performance guarantee or a comparison against optimal active learning.
- An adversary agrees on the entire allowed menu and flips every longer output. The learned model and all training receipts are identical, but every one of the 1,984 longer predictions is contradicted.
- Across all eight diagnostic assignments, ordinary measurement leaves four candidates, adding calibration leaves two, and adding an independent reference leaves one.

The underlying methods are established active automata learning and finite hypothesis discrimination. The implementation contributes a reproducible, substrate-neutral experimental loop to RID, not a novel proof of metacognition, meaning, identity or consciousness. See D. Angluin (1987), Learning regular sets from queries and counterexamples, https://doi.org/10.1016/0890-5401(87)90052-6. RID's bounded enumeration is not the L* algorithm and has no equivalence oracle.

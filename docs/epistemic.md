# Higher-order information audit

RID enumerates the information partitions consistent with measurements of which worlds each process can distinguish. It then checks which claims hold across all compatible partitions.

```python
from rid_identity import infer_access

audit = infer_access(
    ("w0", "w1", "w2"), ("a", "b"),
    [("a", "w0", "w1", False), ("a", "w0", "w2", True)],
)
result = audit.assess(("a", "b"), ("w0", "w1"), "w0")
print(result["possible"], result["query"])
```

The experimenter supplies the worlds, process labels, truth event, actual world and pairwise distinguishability measurements. A measurement specifies whether a channel can distinguish two worlds. The audit uses the factive S5 definition of knowledge, where each channel induces an equivalence relation. Exhaustive enumeration covers the supplied worlds and partitions. A process may itself have access to only one part of this information.

All consistent partitions are retained. A nested knowledge path applies the universal information-set operator from right to left. For example, (a,b) with event E tests whether a knows that b knows E. The possible field contains all truth values across the compatible models; true_models is a count, not a calibrated probability.

When a claim is ambiguous, the query field suggests a pairwise distinguishability experiment. The claim objective minimizes the worst number of candidate pairs with opposite claim truth values; identify minimizes the largest remaining model bucket. These are greedy heuristics. The optimal objective uses exact dynamic programming to minimize the expected number of additional experiments under uniform weights on the remaining models, with unit query costs and truthful deterministic receipts. It reports uniform_cost as (total query count across candidates, number of candidates). It does not execute measurements or grant permissions. The full menu of pairwise queries is assumed feasible. Search limits are five worlds, three processes, 4,096 compatible joint models by default, and for optimal planning 32 candidates and 4,096 search nodes. Contradictory or transitively inconsistent receipts are rejected.

## Reproducible controls

Run python -m examples.epistemic_lab.

- Across 14,400 pointed four-world configurations (15 partitions per process, 16 truth events, four actual worlds), 4,096 distinct signatures comprised the event, actual world and both actual information sets. Of those, 96 admit both truth values for a knows that b knows E. Direct nonrecursive two-hop evaluation agrees with nested evaluation in every case.
- Fix one information partition and target claim, then enumerate all 15 other partitions. The two greedy policies require 55 and 47 queries in total respectively. Exact expected-cost optimization requires 37, or 2.4667 per candidate. The claim-directed greedy heuristic is worse than ordinary model discrimination. No general advantage for that heuristic is claimed.
- In alternating chains of two information relations, the first failure of nested knowledge of an event occurs when the path reaches the sole false world. Depths 1 through 64 are verified in a separate analytical control beyond the bounded public enumeration interface. Arbitrarily deep nesting is possible as the number of worlds grows. Repeated knowledge by the same process is idempotent under the assumed equivalence semantics.

The solver combines [epistemic logic](https://plato.stanford.edu/entries/logic-epistemic/) with finite decision trees. Changing the channels or the set of allowed measurements can change both the answer and the cost of finding it.

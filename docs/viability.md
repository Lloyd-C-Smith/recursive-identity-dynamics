# The Viable Self (4.2)

RID can now build a survival-relevant state abstraction from host-supplied controlled transition counts. It does not infer the physical state space, permitted actions, resource accounting or failure criterion on its own. A representation is a predictive abstraction, not evidence of consciousness.

```python
from rid_identity.viability import fit_self_model, survival_plan, audit_self_model

counts = {
    'healthy_a': {'wait': {'healthy_a': 98, 'failed': 2}},
    'healthy_b': {'wait': {'healthy_b': 98, 'failed': 2}},
}
model = fit_self_model(counts)
plan = survival_plan(model, horizon=10, budget=0, costs={'wait': 0})
print(model.blocks, plan['survival'])
# Audit against genuinely independent counts for the same state/action alphabet:
# audit_self_model(model, independent_counts, horizon=10, confidence=.95)
```

Every live state must have positive integer observation counts for every action. The failure label is a separate absorbing state, never an input row. All next-state labels must be known. At zero tolerance, partition refinement finds the coarsest stochastic-bisimulation partition of the empirical kernel respecting failure. Positive tolerance uses deterministic complete-link splitting; it is not a globally minimal partition. `empirical_defect` is the maximum total variation distance from any aggregated empirical row to the chosen representative row. The quotient retains a representative row per block and action. Unknown states are rejected, rather than silently mapped to a known block. `survival_plan` uses fixed, nonnegative integer action costs and an integer budget. No affordable action in a nonterminal block yields zero survival value. It returns values and policies indexed by (remaining horizon, remaining budget, block index); the host executes actions, if appropriate, and must enforce actual resources. This release is additive; no changes to the identity ledger or previous scientific APIs.

## Guarantee

Let P be the true finite, fully observed, stationary Markov kernel. Let phi map states into the fixed learned partition, and Q be the fitted quotient. Failure must be absorbing and observed. Assume every state has the same available actions and that their costs are state-independent. If every projected true transition row differs from its Q row by at most epsilon in TV, both the optimal full-state survival value and the true survival of the lifted quotient-optimal policy differ from the quotient value by at most

    E_h = 1 - (1 - epsilon)**h.

For any [0,1]-valued continuation, maximal coupling gives the recursive bound epsilon + (1-epsilon) E_(h-1), starting at zero. Taking maxima preserves this bound for optimal values; fixing the quotient policy establishes the other bound. Its regret in the true full-state model is therefore at most min(1, 2 E_h). Resource budgets are included in the state; equal actions debit equal amounts. This statement concerns discrete transitions; for continuous survival each observed transition must already account for intervening first exits. It cannot certify arbitrary unobserved continuous-time paths.

`audit_self_model` assumes independent identically distributed holdout transitions within each state/action row and a model fixed before looking at those holdout data. For m live rows, k blocks, n_i samples in a row, and failure probability alpha, a union bound over all subsets of blocks and rows yields

    TV(P_i, empirical_holdout_i) <= sqrt(log(m * 2**k / alpha) / (2*n_i)).

Add the observed TV between the holdout row and the quotient row and take the maximum, clipped to one. The result is a simultaneous confidence bound on the true defect, conditional on the sampling assumptions. Repeated adaptive use of the same holdout requires an additional multiplicity correction or new data. A wide bound is not evidence of safety. Numerical outputs use floating-point arithmetic, not verified interval arithmetic.

Prior art: Dean and Givan, *Model Minimization in Markov Decision Processes*, AAAI 1997; Givan, Dean and Greig, *Equivalence notions and model minimization in Markov decision processes*, Artificial Intelligence 147 (2003), DOI 10.1016/S0004-3702(02)00376-4; Weissman et al., *Inequalities for the L1 Deviation of the Empirical Distribution*, 2003. The new SDK capability applies these established methods to survival-relevant self-representation, not a claim of scientific priority or derivation of spacetime.

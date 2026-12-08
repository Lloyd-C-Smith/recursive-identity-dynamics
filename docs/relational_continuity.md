# Relational invariance versus temporal continuity

Run `python -m examples.relational_continuity_lab`. This standalone benchmark tests binary local recodings and temporal consistency, not consciousness, causal ancestry, or an autonomous self. It does not use RID's runtime as a learning agent. The four positions, complete interaction graph, known inter-time position correspondence, invertible binary recodings, and measured temporal links are supplied.

## Model and proof

At times 0 and 1, each edge ij carries a bit a_ij or b_ij specifying whether the two local binary alphabets agree or are inverted. A temporal link h_i is an invertible binary map relating the two alphabets at a known position. Independent frame recodings g_i^0 and g_i^1 transform a_ij to a_ij XOR g_i^0 XOR g_j^0, b_ij analogously, and h_i to h_i XOR g_i^0 XOR g_i^1.

The three triangle parities based at vertex zero classify spatial switching equivalence. The mixed square parity r_ij = a_ij XOR b_ij XOR h_i XOR h_j is invariant under all local recodings. A history preserves the measured spatial relations through the supplied temporal maps exactly when every r_ij is zero.

The three spatial parities at time 0 and six mixed square parities form a complete joint history invariant for this fixed labelled graph: choose a gauge making every star edge at time 0 zero, then choose the time-1 gauge so every temporal link is zero. The first spatial parities specify the remaining three edges at time 0; r specifies every time-1 edge. This is a unique normal form. The remaining overall frame inversion changes nothing.

For any connected graph on n positions, if the snapshots are switching equivalent, precisely two of the 2^n binary temporal assignments preserve the spatial maps: the two differ by a global frame inversion. If they are not switching equivalent, there are none. Under uniform counting of temporal assignments, the fraction that preserve the maps given matching snapshot signatures is 2^(1-n). This is an algebraic counting result conditional on the model, not a real-world probability or a claim that the two preserving assignments are different gauge-invariant histories. Switching equivalence itself is established signed-graph mathematics.

## Exact results

The four-position two-time model has 16 binary links (six spatial at each time and four temporal). Enumerating all 65,536 assignments yields 512 gauge classes, each of size 128. Every one of 131,072 recoding checks on class representatives passes. There are 8,192 histories whose two snapshot signatures agree; 1,024 have zero mixed discrepancy and 7,168 do not. Across 4,096 snapshot pairs, 512 admit two preserving temporal assignments, and 3,584 admit none. Two literally identical spatial snapshots can be linked by an identity bridge or a bridge that flips one position, with three nonzero mixed discrepancies in the latter case.

Static switching automorphisms on all 64 snapshots have either one four-position orbit (16 snapshots) or two two-position orbits (48 snapshots). No static snapshot admits a unique equivariant vertex selection from this structure alone. This concerns only the supplied four-position complete graph.

## Interpretation

The tests distinguish sameness of relational type from compatibility of the measured temporal transport. Local codes can be changed without changing the invariant history; this is recoding, not replacement of physical or computational components. A fully coherent history can still be a copy, and an unmeasured actual temporal link cannot be reconstructed from snapshot equivalence alone. Even the known bridge correspondence is not an independently derived fact about personal identity. The computation does not show that an organisation can discover itself, spontaneously produce symbols, or require recursion.

See established signed-graph switching results, e.g. Zaslavsky's switching theorem and the cycle-basis formulation discussed in *Characterizations of line graphs in signed and gain graphs*, https://doi.org/10.1016/j.ejc.2021.103479.

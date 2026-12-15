# Distinguishing positions in an anonymous network

Run `python -m examples.anonymous_roles_lab`. Each vertex of a connected undirected graph starts in the same state. On every synchronous round, it updates from its previous state and the unordered messages from its neighbours. The experimenter supplies the graph, vertex boundaries and update protocol. Only the simulator sees the vertex indices. The [channel experiment](perspective.md) asks a related question about the responses of pairs of channels.

## Structural role versus access

The local representation is the previous term paired with the multiset of incoming terms. The compact simulator interns equal terms; the literal protocol needs no shared interning table. This is ordinary colour refinement (one-dimensional Weisfeiler–Leman), not novel mathematics. Exact graph automorphism search provides a global comparator. Vertices in different automorphism orbits have distinct global structural roles.

All connected labelled simple graphs on five and six vertices were enumerated: 728 and 26,704 respectively. The table counts unordered vertex pairs pooled across labelled graphs.

| Vertices | All pairs | Different degrees | Different final local classes | Different automorphism orbits |
| --- | ---: | ---: | ---: | ---: |
| 5 | 7,280 | 4,960 | 5,800 | 5,800 |
| 6 | 400,560 | 288,720 | 351,900 | 351,900 |

Repeated refinement separates more pairs than degree alone in 20,910 graphs. All positions have distinct local classes in 5,760 six-vertex graphs. These counts are not probabilities for arbitrary real networks. The comparison is one round versus more rounds, not a matched computation-budget comparison.

The 12-vertex Frucht graph is cubic and asymmetric (one automorphism). Its vertices have twelve distinct global structural roles. Nevertheless, every local state remains equal after 64 rounds. By induction, any common deterministic update based only on the previous state and an unordered multiset of identical messages maintains equality on a regular graph with identical initial states. This remains true for unbounded memory and arbitrarily many synchronous rounds, provided the interface and other assumptions do not change. The local protocol therefore misses distinctions visible in the complete graph. The global comparator is independently checked against unpruned permutation enumeration on all four-vertex graphs.

## Generated access markers

Each vertex draws a temporary tag independently, stores it locally and broadcasts it. Vertices then pass on adjacency records. If every tag is distinct, the known graph size lets each vertex verify that the record set is complete and locate its own tag in the reconstructed graph. The protocol rejects collisions and assumes a reliable synchronous network. In 200 trials per width on the 12-vertex Frucht graph, the 0-, 4-, 8- and 16-bit versions recovered the graph in 0, 0, 157 and 200 trials respectively. Every accepted report agreed with the original graph. The probability of avoiding a collision with 8-bit tags is about 0.769694. The 157/200 figure comes from a fixed seed.

## Rewiring and encoding controls

Rewiring two positions in a six-vertex asymmetric graph exchanges their complete local signatures. Matching by signature now identifies 4/6 original slots. A control that keeps a record in each original slot scores 6/6. That control relies on the experimenter preserving the storage locations over time.

Nested local terms and their flat string serializations give identical pairwise distinctions on all 728 five-vertex graphs and in the relabelling control. Either representation suffices here. Their computational costs may differ.

## Interpretation

A distinct position in the full graph, a position recognisable from local messages and a position traceable across rewiring are three different results. A claim about continuity must identify which evidence links the two times and show what happens when that evidence is removed.

Relevant established background: D. Angluin (1980), Local and global properties in networks of processors; V. Arvind et al. (2017), Color Refinement, Graph Isomorphism, and Compactness, https://doi.org/10.1007/s00037-016-0147-6.

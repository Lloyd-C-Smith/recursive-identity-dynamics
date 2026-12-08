# Anonymous structural roles: access, symmetry and persistence

Run `python -m examples.anonymous_roles_lab`. This standalone research control removes the globally designated local channel of the integrated perspective experiment. It does not use the RID learner as the update rule and is not a new runtime API. Each process is a vertex of a supplied undirected connected graph, starts in the same state, and deterministically exchanges unordered messages with neighbours in synchronous rounds. Vertex indices belong to the simulator, not to local messages. A process boundary, access to its previous state, and a communication protocol are supplied. No explicit self, semantic vocabulary, node identifier or privileged process is provided in the deterministic experiment.

## Structural role versus access

The local representation is the previous term paired with the multiset of incoming terms. The compact simulator interns equal terms; the literal protocol needs no shared interning table. This is ordinary colour refinement (one-dimensional Weisfeiler–Leman), not novel mathematics. Exact graph automorphism search provides a global comparator. Different automorphism orbits define globally distinguishable structural positions, not personal identities.

All connected labelled simple graphs on five and six vertices were enumerated: 728 and 26,704 respectively. The table counts unordered vertex pairs pooled across labelled graphs.

| Vertices | All pairs | Different degrees | Different final local classes | Different automorphism orbits |
| --- | ---: | ---: | ---: | ---: |
| 5 | 7,280 | 4,960 | 5,800 | 5,800 |
| 6 | 400,560 | 288,720 | 351,900 | 351,900 |

Repeated refinement separates more pairs than degree alone in 20,910 graphs. All positions have distinct local classes in 5,760 six-vertex graphs. These counts are not probabilities for arbitrary real networks. The comparison is one round versus more rounds, not a matched computation-budget comparison.

The 12-vertex Frucht graph is cubic and asymmetric (one automorphism). Its vertices have twelve distinct global structural roles. Nevertheless, every local state remains equal after 64 rounds. By induction, any common deterministic update based only on the previous state and an unordered multiset of identical messages maintains equality on a regular graph with identical initial states. This remains true for unbounded memory and arbitrarily many synchronous rounds, provided the interface and other assumptions do not change. This is an access limitation, not a proof that the positions or subjects are identical. The global comparator is independently checked against unpruned permutation enumeration on all four-vertex graphs.

## Generated access markers

In a separate experiment each vertex receives an independent random draw from a finite tag alphabet and stores its own temporary tag. It broadcasts its tag, then floods adjacency receipts over the connected graph. When all tags are distinct, the known graph size allows verification that the full set of records has arrived; every process can reconstruct the tagged graph and locate its root by the locally retained tag. Collisions are rejected in this simulated trusted, reliable protocol with supplied node count. With 200 trials per width, the 12-vertex Frucht graph was recovered in 0, 0, 157 and 200 trials using 0-, 4-, 8- and 16-bit tags respectively. All accepted reports were checked against ground truth. The 8-bit probability of no collision is approximately 0.769694; the observed 157/200 is a fixed-seed sample, not a guarantee. No externally selected privileged node is needed. Independent randomness, a local tag register, graph size, synchronous communication and reliable messages are supplied; tags are not autonomous ontological identity.

## Rewiring and encoding controls

For a six-vertex asymmetric example, rewire two positions so their complete local signatures exchange while the simulator's slots persist. Matching the old signatures follows the exchanged roles instead of the original slots, giving 4/6 correct slot matches. Keeping each original record at its old slot recovers 6/6 by assumption; persistence of the register, rather than an inferred metaphysical identity, supplies continuity. This is a constructed counterexample, not a longitudinal learning benchmark.

Nested local terms and their flat string serialization yield identical pairwise distinctions in all 728 five-vertex graphs and the relabelling control. This establishes that explicit recursive representation is not necessary for this discrimination task; it is not a general efficiency comparison. No separate adaptive self-model or consciousness measure was implemented.

## Interpretation

Separate globally distinguishable roles, accessible local perspectives, temporary operational anchors, and persistence of tokens. The study does not derive the individual processes, their local interfaces or consciousness. It does not establish that recursive self-reference is necessary. It is a boundary test for further RID work: if a proposed self criterion is invariant under an information-preserving recoding, it must respect these equivalences and specify any additional evidence or assumptions needed to break them.

Relevant established background: D. Angluin (1980), Local and global properties in networks of processors; V. Arvind et al. (2017), Color Refinement, Graph Isomorphism, and Compactness, https://doi.org/10.1007/s00037-016-0147-6.

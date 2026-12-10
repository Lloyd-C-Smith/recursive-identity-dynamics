# Historically conditioned observational organisation

RID 7.0.0a1 integrates reusable exact finite-model algorithms and small regression witnesses from twelve December 2026 research checkpoints. The complete standalone enumerations and empirical pilots are separate research records, not runtime dependencies. No human data or claims of scientific priority are introduced here.

## Mathematical conventions

Finite deterministic transitions are total tables indexed by state, with action order retained. Output labels must be hashable. A partition is represented by its canonical class labels in state order. Binary linear maps over GF(2) are tuples of integer row masks; the least significant bit denotes coordinate zero. Reported historical ranks count distinguishable initial-history bits in the specified modelled registers, holding external inputs fixed, not all information in a physical world.

## Instruments and reproducible witnesses

| Gate | Reusable interface | Result retained and limitation |
| --- | --- | --- |
| 1: Capacity | `compare_channels`, `capacity_quotient` | Incomparable channels; latent classes 2,4,8. Deterministic partition comparison only, not noisy Blackwell comparison. |
| 2: History | `bind_history`, `affine_candidates`, `sensor_accuracy` | Four independent preparations identify a three-bit affine law; rank-deficient histories do not. Tags, law family and target supplied. |
| 3: Interpreter | `provenance_candidates` | Audited archives constrain future source routing without a supplied identity; ambiguity remains when banks agree. Audits and routing hypothesis family supplied. |
| 4: Grounding | `diagnose_tests` | Exact survival/key-success value and sure observable resolution under irreversible or rechargeable reserve. Uniform hidden keys and deterministic test outcomes supplied. |
| 5: Boundaries | `history_feedback_roles`, `causal_dependencies` | Search all four-bit role assignments, with optional recurrent exercise. Overlapping candidates survive; clamp coordinates supplied. |
| 6: Constitution | `repair_chain`, `internally_repairable`, `survival_kernel` | Overlapping repair closure, neutral rebinding and loss of sure survival after adding a harmful repair. Rules and random damage supplied. |
| 7: Inheritance | `preserves_profile`, `recovery_supports`, `communication_bits` | Distributed history, profile-specific compression and branching dependence; recoverability is not experienced continuity. |
| 8: Ownership | `local_effect`, `affine_candidates`, `causal_dependencies` | Separate locally anchored effects from physical provenance. Authorship, reception, transformation and phenomenal ownership are distinct. |
| 9: Perspective | `sensorimotor_profile` | Compensated binding changes preserve SA; environmental interventions can distinguish otherwise equivalent couplings. |
| 10: Unity | `shared_roles`, `temporal_access` | A unique shared role does not imply complete consistency or integration. Contact order changes accessibility. |
| 11: Reciprocity | `historical_transport` | Reciprocal mixing can retain or erase history depending on the external contrast. |
| 12: Abstraction | `causal_quotient`, `minimal_abstractions`, `world_abstraction` | Exact all-word quotient; incomparable minimal abstractions and intervention-relative distinctions. No unique observer selection. |

These are compact transferable algorithms and witness tests, not a reproduction of every archive's parameter sweep. The five earlier checkpoints on causal geometry, transformation algebra, perceptual composition, empirical adjudication and relevant invariants motivate the limitations: pairwise geometry loses dynamics; exact operational quotients can hide physical implementation; ordinary adaptive explanations remain possible; flexible report transforms or priors can make competing accounts observationally equivalent; viable distinctions need not be conserved. The empirical pilot analyses and complete partial-observation safety-game scans are not ported into this release.

## Using the causal runtime

~~~python
from rid_identity import LocalLaw, World, world_abstraction

law = LocalLaw.compile(
    states=2, messages=2, max_degree=1,
    emit=lambda s: s, offer=lambda s: 1,
    update=lambda s,h: int(bool(s or h[1])),
)
world = World(law, 2, ((0, 1),))
states, q = world_abstraction(world, lambda s: s[1], (world.step,))
assert len(states) == 4
assert q.depth_classes == (2, 3)
~~~

The supplied operations must be deterministic and total on all enumerated configurations. In this example, the signature selects site 1; it is explicitly chosen, not derived. The adapter bounds enumeration at 4096 states by default. The output partition and induced maps are valid under the specified operations, not all conceivable interventions.

## Capacity and exact quotients

Two deterministic channels have equivalent capacity if each induces the same partition of preparations. A channel refines another precisely when every pair equal in the first is equal in the second. Given an output partition and transition tables, repeatedly refine by the tuple of successor classes until stable. The stable partition is the coarsest transition congruence refining the outputs: it preserves every finite word by induction, and any other such congruence must distinguish every pair exposed at a finite refinement depth. This is established finite automata minimisation, not a theorem of subjectivity.

Without a supplied output signature, `minimal_abstractions` enumerates the minimal nonconstant congruences of the transition family (up to eight states). A result containing only the discrete partition indicates no proper informative quotient. These are not necessarily complementary product decompositions. Under consistent relabelling of states and transport of operations and outputs, the construction is covariant. If all deterministic transformations are permitted, every proper nontrivial congruence can be violated by mapping two members of a block to different blocks.

## Grounding, repair and inheritance

`bind_history` joins unique action/outcome tags and derives the correct binary action under the assumed success model. `affine_candidates` returns every consistent law. `sensor_accuracy` computes optimal classification by exact counts under uniform law and preparation distributions. A learned sensor may improve accuracy without adding output bandwidth; this does not equate implementation costs.

`diagnose_tests` constructs reachable beliefs by splitting hidden keys on binary tests. Correctly predicting a test preserves reserve (or restores one unit if recharge is enabled); failure costs one. The least fixed point of guaranteed finite successful diagnosis and the optimal joint survival/correct-key count are separate. The observable-resolution result may be true even if physically indistinguishable keys remain. The belief count is bounded explicitly.

`repair_chain` represents a specific neutral random single-loss/single-repair process, not all possible repair policies. A candidate's single-loss internal repairability need not imply persistence under competition for slots. The survival kernel is the largest subset outside the failure states closed under every positive-probability successor; exclusion alone means no guarantee, not necessarily almost-sure failure.

For linear inheritance, a target subspace H is recoverable from carriers W iff rank(W union H)=rank(W). When a sender and receiver together span H, the smallest linear message width equals rank(W union H)-rank(W), where W is the receiver's local span. Exact state recovery, causal dependencies, and preservation of a specified future profile are different tests. None is a unique subject-lineage criterion.

## Perspective and reciprocal integration

For invertible sensory and action bindings S,A, ordinary action-observation laws determine SA; environment maps D add conjugates SDS^-1. The profile is unchanged under S -> SG, A -> G^-1 A when all specified environmental conjugates are preserved. A common frame role is an assignment satisfying every supplied permutation edge. Multiple or zero assignments are retained.

`temporal_access` computes source sets under simultaneous pairwise full-archive exchange. The same static graph and contact count may give different causal pasts at a deadline. It assumes lossless, unrestricted exchange.

For the reciprocal sensing model k' = M(a XOR (d AND k)) XOR b, the dependence on an initial selector state is the product of M diag(d) matrices. `historical_transport` returns successive ranks of this product. For example, M=(2,5,2) is strongly connected yet its third power over GF(2) vanishes. Partial external contrast can instead preserve rank two indefinitely. Neither a joint function nor full rank nor reciprocity establishes phenomenal unity.

## Development and interpretation

Run:

~~~sh
python -m unittest tests.test_observer_research -v
python -m unittest discover -v
~~~

The new suite includes independent exhaustive image-size/transport checks for all 512 binary three-by-three matrices and independent pair-reachability checks for all 729 pairs of three-state maps. It includes explicit ambiguity and failure witnesses, as well as a runtime adapter test. All modules are standard-library only. Existing inference APIs remain available.

The models intentionally supply state spaces, intervention semantics, observations and costs. They are exploratory instruments using established finite-state minimisation, linear algebra, causal abstraction, active diagnosis, organisational closure and temporal reachability. They do not derive those primitives from fundamental physics or establish a necessary or sufficient condition for phenomenal consciousness. Ordinary implementations are valid witnesses where they instantiate the specified causal relationships.

The [Gate 14 grounded-routing experiment](grounded_routing.md), added in 7.0.0a2,
connects recorded action/outcome evidence to physically executed channel selection.
A finite conservative circuit learns a candidate bank from its own records and
controls future routes; matched corruptions, rescue, clamps, transplants and
out-of-family changes audit this connection. Its task, wiring and hypothesis
family remain supplied, and an ordinary adaptive controller reproduces its
behaviour. First-readout capacity is distinguished from the larger transcript
including later maintenance feedback.

The [Gate 15 revision and repair experiment](adaptive_access.md), added in
7.0.0a3, makes local operational consequences and the availability of their
records part of one finite circuit lifetime. It separates survival from useful
adaptation, tests the cost of repairing a recorder, and preserves ambiguity about
physical causes. Its one-bit hypothesis is updated within a supplied family;
repair does not create a new hypothesis language or learning objective.

Research objective: derive or independently justify accessible intervention and
observation structures from locality, resources and maintenance. The remaining
question includes how bounded organisations revise their own interfaces under
environmental change, and what distinct intervention predictions RID contributes.

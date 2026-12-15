# Mutable symbolic interpretation versus fixed transition laws

Run `python -m examples.mutable_interpretation_lab` to check the complete finite family against a fixed transition table.

## Model and comparison

Four input tokens map bijectively to four operation types. Two types flip individual bits in a two-bit payload. The other two change the mapping from tokens to operation types by left-composing it with a chosen permutation of the four types. The latter can change the meaning of the very tokens that implement codebook changes. The higher-level law specifying these operations is fixed and supplied. The experiment measures changes in token behaviour under that law. The system starts with its rules already specified.

For the rich interpreter, the two rewrite maps are the transposition (1,0,2,3) and the cycle (1,2,3,0). Starting with the identity codebook and payload zero, all 24 codebooks and all four payload values are reachable. We independently build an ordinary immutable transition table using the inverse codebook. Each of its 96 states is just an integer index. A one-step check for all 384 state/input pairs establishes equality of the two representations for all finite words by induction. Standard Moore-machine partition refinement produces 4, 48 and 96 output-equivalence classes at continuation depths 0, 1 and 2, and remains at 96. Thus no deterministic exact machine over the same observation/input interface can use fewer than 96 distinguishable dynamic states (at least seven bits of capacity). The two representations are matched for distinguishable dynamic states, not total program storage, circuit complexity, or runtime. The immutable table stores 384 transition entries, so the experiment does not assert equal code size.

All 87,380 nonempty words of lengths 1 to 8 are evaluated from reset. The fixed table agrees with the mutable model on the complete resulting state in all cases. A frozen-codebook control agrees on the output in 26,528 cases. These are exact uniform counts of words in the constructed family, not independent training or test samples.

## Identifiability of changing interpretations

Vary both rewrite permutations independently over the 24 permutations of the operation types, and vary the initial codebook over all 24 permutations, with payload zero. This gives 13,824 candidate initial models across 576 machines. The 55,296 pooled states are classified together using exact partition refinement. Every one of the 221,184 state/input transitions in this full family is independently checked against the mutable rule. A refinement class consists of states with identical output for every continuation up to its depth; stability gives equality for all finite continuations. The counts of distinct classes represented by the candidate initial states are 1, 12, 1,728, 6,480 and 6,480 at depths 0 through 4. There are 6,336 final classes of size two and 144 classes of size eight.

Exchanging the two hidden meta-operation names while transforming their rewrite maps and codebooks is an exact observation-preserving symmetry; all 13,824 such checks pass. Hence 12,672 candidates are identifiable within this supplied family up to that exchange. The other 1,152 remain ambiguous even beyond it. This is exact equivalence for all finite action histories, not just a failed identification algorithm. The rich interpreter belongs to a class of size two.

Twelve classes, containing 96 candidate initial models in all, are equivalent to frozen interpretations. Exhaustive classification confirms these are precisely the cases where both rewrite maps fix the two data-operation types. Some of these genuinely change the internal mapping by exchanging the silent meta-operation types, but no observable payload test can distinguish their output behaviour from the corresponding frozen system. A concrete example is the rule that exchanges the two silent meta types when the first is invoked, compared with a rule that does nothing. Their codebooks differ after the same command; their observed payloads always agree.

## Consequences and limits

A finite system whose mutable rule description participates in its own updates can be represented as a fixed transition function on the joint state of payload and rule description. This is the familiar program-as-data distinction, not a new computability theorem. See standard universal-machine and Moore-machine theory; for related minimization reasoning, https://www.cs.cornell.edu/courses/cs4120/2026sp/notes/leximpl/.

A codebook can change while every measured output stays the same. Two implementations can also agree on every response while using different internal operations. This comparison fixes the outer law, alphabet, operation types, model family, reset and output interface. The [scaling experiment](interpretation_scaling.md) compares memory and execution costs.

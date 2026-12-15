# Which part of a command history is useful?

Run `python -m examples.agency_memory_lab`. The experiment compares two ways of storing command outcomes under the same memory budget. The experimenter supplies the command interface, two-bit outputs, allowed context shifts and prediction and control tasks. Responses are stationary within a context, and the experimenter can reset the system.

## Exact experiment

Two commands return unknown values x0 and x1 in the two-bit alphabet. Observe both once; the 16 possible tables are equally represented. The environment subsequently XORs both responses with the same arbitrary two-bit offset. One fresh observation gives z, the new command-zero response. The factored representation predicts the new command-one response as z XOR (x0 XOR x1). The raw-memory implementation instead translates the old command-one response by the baseline change x0 XOR z. The formulas are algebraically identical and use the same information. Across all 64 combinations of old table and new baseline both predict exactly, and the resulting policy reaches the requested target when possible or correctly abstains in all 256 table/baseline/target combinations. Unadapted command-one lookup predicts 16/64 correctly. Storing both original outcomes works just as well as storing their difference when both systems can use the new baseline.

## Memory deletion and sufficient statistics

For each retained memory summary and fresh baseline, enumerate all compatible old tables under the declared uniform distribution. Optimal exact forecasting chooses the most frequent output in each group. Retaining only the two-bit difference x0 XOR x1 yields 64/64 correct; retaining either old output alone yields 16/64. Retaining only the Boolean flag that the two old outputs differ yields 32/64. These are optimal decoders after information deletion, not simulated neurological lesions.

Of the 35 two-dimensional row spaces of binary linear maps on the four old memory bits, exactly one preserves every distinction needed for transfer. It is the span of masks 5 and 10, which computes the coordinatewise difference. Eighteen spaces allow 32/64 exact predictions and sixteen allow 16/64. These counts cover the supplied family in sample. More generally, given a new baseline, an exact predictor must distinguish all four differences. Two bits suffice. Any exact summary using only four codes must therefore group old tables by their difference, up to relabelling.

All 20,160 invertible four-bit linear encodings allow exact reconstruction of the old table. All 1,290,240 full-memory comparisons pass. Keep the first two coordinates and erase the rest, and the optimal prediction scores split three ways. Of the encodings, 9,216 score 16/64, 10,368 score 32/64 and 576 score 64/64. Which distinctions survive deletion determines the loss. The comparison matches storage capacity. Runtime and circuit costs may differ.

Without a fresh baseline, all 120 unordered pairs of distinct old tables have incompatible correct command/abstention responses for at least one target. Hence exact target control for arbitrary tables requires at least 16 distinguishable memory states. An ordinary memory with four bits is sufficient.

## Adversarial control

If the context also changes the action-dependent difference, the old observations and the fresh baseline can be identical while the new command-one response differs. In all 192 cases where the difference changes, the transfer prediction fails. No algorithm given only these observations can discriminate such alternatives without a further assumption or informative probe.

## Consequence for RID

The two-bit difference is sufficient for this transfer task because the environment preserves it. An invertible change of coordinates in any finite controller preserves behaviour when the update, readout and deletion maps change with it. A drop in performance after erasing one register therefore tells us which information mattered in that encoding. To distinguish architectures, specify which recodings and interventions are physically available and compare their costs. The experiment leaves the origin of the command interface open.

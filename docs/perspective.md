# Which channels respond alike?

Run `python -m examples.perspective_lab` from the checkout.

Three channels report on the same hidden system. Which pairs distinguish the same states and respond in the same way to interventions? The experiment checks **every unordered pair**. Each channel can have zero, one or two partners. A match describes a relationship between measurements. It leaves open whether two reports share a physical source.

## What the experiment supplies

Two commands each toggle one hidden bit. A training query reports only whether both bits are on. After 20 queries, the bounded learner retains one minimum model with four states. It predicts all 960 held-out command sequences of lengths six through nine. The grammar has four transformation classes. Of the three possible product cuts, one allows selective control with primitive commands and all three allow it with composed commands.

The simulator assigns each channel one of three readouts, the first bit, the second bit or their XOR. The audit receives only the measurements. For each of four representative reset histories, issuing 0 leaves the state unchanged and issuing 1 applies the chosen command. Reading three channels in both conditions gives 24 measurements per case, separate from training. The four histories cover the readout states by construction. A learned minimum model alone would give no such guarantee for new channels.

## When does a pair match?

1. At baseline, the channels distinguish exactly the same pairs of states.
2. Across all eight state and intervention combinations, the two channels either always agree or always give opposite bits. This allows one fixed change of code.
3. Each channel changes its report under the intervention in at least one state.

For example, if `p` and `q` both read the first bit and `r` reads the second, toggling the first bit gives the pair `(p, q)`. Inverting every report from `p` preserves the match. Inverting only some responses to the command can break the match even when the baseline partitions agree and both channels still respond.

## Exhaustive results

Three readouts per channel and three nonzero toggle commands give $3^3 \times 3 = 81$ cases.

| Matching pairs in a case | Cases | Interpretation |
|---|---:|---|
| 0 | 39 | No pair meets all three conditions |
| 1 | 36 | Two channels match each other and the third has no partner |
| 3 | 6 | All three match one another |

Exactly two matching pairs are impossible. Composing two fixed binary recodings gives another fixed recoding. If two matches share a channel, the third pair must also match.

Each channel has one partner in 24 cases, two partners in six and none in 51. The regression tests check these counts separately for each channel. The full lab checks all 24 state permutations and all six channel permutations in every case, for 11,664 comparisons including per-channel forecast outcomes. Separate tests check that the audit rejects contradictory or incomplete measurements and keeps every tie.

The [example helper](../examples/perspective_lab.py) now takes `perspective(contexts, channels, receipts)`. Its `candidates` are pairs. The `status` and `forecasts` mappings cover every channel. The installed [perspective module](../rid_identity/perspective.py) has a separate API.

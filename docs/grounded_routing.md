# Grounded history-conditioned routing

Gate 14 connects RID's historical inference tools to physically represented channel selection. The experiment asks whether binding stored actions to their outcomes changes later access under matched recording, computation and exposure budgets. It implements the inference and routing as a fixed conservative circuit. An independent ordinary affine learner audits the result; it does not supply the circuit's learned state.

This is an exact, constructed finite-model experiment. The task, hypothesis family, circuit wiring, clock, preparation ensemble and correctness feedback are supplied. It does not derive semantic meaning, an individual observer, phenomenal consciousness or spatial geometry. All reported proportions describe uniform finite test grids, not probabilities for physical systems in general.

## Model and physical execution

An environmental key encodes an affine binary law on three-bit contexts:

\[
f_k(x)=k_3\mathbin\oplus k_0x_0\mathbin\oplus k_1x_1\mathbin\oplus k_2x_2.
\]

Key bits 0–2 are slopes; bit 3 is the intercept. There are 16 keys and eight contexts. The compiler creates one immutable gate program shared by every key, action order and audit control. The hidden key initializes environmental cells, never the inferred candidate bank.

Each logical bit is represented by a dual-rail pair: zero is `(0, 1)` and one is `(1, 0)`. A `RailGate` conditionally swaps a target pair, controlled by at most two other logical cells. Each data gate is an involution, reads at most three data cells and preserves occupation. This is bounded circuit support on supplied wiring; no metric adjacency or autonomous lattice is derived. Execution tokens and the supplied clock are additional machinery outside that three-cell bound.

Every scheduled event spends a distinct dual-rail execution token, including events whose controls are false. Expenditure moves the token's excitation between rails. A reduced budget prepares later tokens as already spent; their allocated storage and occupation remain the same. Exhaustion halts execution before examining the next event's controls. The data gates are reversible, but the directed clock-and-halting convention is not claimed to be a complete autonomous reversible physical law.

| Resource | Allocation |
| --- | ---: |
| Data, input, archive and working cells | 942 dual-rail cells |
| Execution tokens | 1,768 dual-rail cells |
| Complete storage | 2,710 dual-rail cells / 5,420 rails |
| Full execution | 1,768 clock events |
| Stored training archive | 40 logical bits |
| Installed candidate bank | 16 logical bits |

All intermediate and displaced information remains in allocated cells; no garbage is silently erased or reused. Prepared blanks and the clock are explicit inputs. Conserved occupation and event tokens are abstract resource accounts, not thermodynamic energy or a physical implementation cost estimate.

## Learning from a bound archive

Training uses contexts `0, 1, 2, 4`, with both binary actions at each context: eight episodes. Four prepared action-order bits choose which action occurs first within each pair. Environmental circuitry produces the success bit

\[
s=\mathbf 1[a=f_k(x)].
\]

Five cells record each episode: three context bits, the action and the outcome. The circuit reads these 40 archive cells and computes the implied label

\[
\ell=a\mathbin\oplus 1\mathbin\oplus s=f_k(x).
\]

For every candidate key, gates evaluate its predicted labels and combine all eight agreement bits. The surviving candidates are copied into the 16-cell installed bank. No Python calculation loads the true or estimated key into this bank. Candidate-specific constants occur in the fixed compiled circuit, identically for every environmental key.

The four training contexts identify every affine coefficient. Test contexts `3, 5, 6, 7` are held out. At each test context, the circuit determines whether the installed candidates predict only zero, only one, both, or neither. It activates a route only when all surviving candidates agree. Ambiguity produces abstention, not a forced guess.

## What the learned route exposes

Two physical pathways carry independent bits: target payload `p` and nuisance `n`. Environmental gates swap their locations according to the true contextual routing law. The installed candidate bank controls a second swap selecting the local output. An active correct route exposes `p`; an active wrong route exposes `n`.

For each fixed key, context and control preparation, exhaust all four `(p, n)` preparations. Read the initial output as `(ready, output)`. In preparation order `00, 01, 10, 11`, correct and wrong routes induce partitions

\[
P_{\rm target}=(0,0,1,1),\qquad
P_{\rm nuisance}=(0,1,0,1).
\]

Both have two classes and one-bit output width. They are incomparable: each preserves distinctions the other loses. The normal bound archive selects the target partition at every held-out context. The result concerns which distinctions the chosen channel exposes, rather than a larger output alphabet or a universal increase in information.

Both pathways already exist in the supplied apparatus. Learning selects between them under the fixed protocol; it need not enlarge the set of all channels reachable under hypothetical unrestricted interventions.

## Matched causal controls

Audit switches select interventions inside the same fixed program. Unused control events still consume tokens. Initial learner/work allocations match; environmental inputs and the designated audit-switch preparations deliberately differ. Record corruption, clamps and transplants are external causal audits, not choices available to the controller.

| Control | Intervention and expected result |
| --- | --- |
| Action order | All 16 paired action orders preserve correct inference for every key. Record position alone cannot substitute for reading the stored action. |
| Pre-inference scrambling | Independently swap each context pair's archived outcomes. Across all 16 masks, including the unchanged mask, half the held-out channels expose target and half nuisance. |
| Rescue | Apply the same swaps twice before inference. The restored archive restores target access. |
| Post-installation scrambling | Alter the archive after the bank has been installed. The future program uses the bank, so its channels remain unchanged. |
| Bank clamp | Swap the installed bank with a prepared key-zero bank. Archive corruption no longer changes future routing. |
| Bank transplant | Swap in each possible one-hot donor bank. Future routing follows that bank; the true environmental law remains fixed. |

The full-rank scrambled and clamped grids contain 512 target and 512 nuisance channels each; rescued and post-installation grids contain 1,024 target channels each. On the four payload preparations, target channels always return the target bit; nuisance channels match it in two cases. Consequently the scrambled grid has `1/2` correct routing and `3/4` target-bit correctness. These are different statistics.

This experiment implements paired record corruption, not a supposedly tag-free observer with an unspecified residual memory. Other physical cells retain the original intermediate information, but the future inference reads the designated archive and later routing reads the installed bank. Claims concern those actual dependencies; an outside audit can inspect more than the controller uses.

## Failed grounding and a misspecified family

For the exposure-matched rank-deficient preparation, use training contexts `0, 0, 1, 2`. Eight episodes and all allocated resources remain unchanged, but two affine candidates survive. They agree at held-out context `3` and disagree at `5, 6, 7`. The actual controller reads the target at `3` and abstains at the other three contexts, producing constant initial-output channels there. It does not achieve a forced-guess average: no guessing policy is implemented.

A separate negative control keeps the entire training history fixed and flips environmental routing only at held-out context `7` (`test_flip=8`). The learned affine model cannot anticipate this deviation. Three of four future channels expose the target; the fourth exposes nuisance. Across independent payload/nuisance preparations, route correctness is `3/4` and target-bit correctness is `7/8`. Correct identification within the assumed family does not guarantee generalisation outside it.

## Maintenance feedback and subsequent access

Each test context has its own initially available reserve and a fresh second payload. After the first output, a correctness comparison spends that reserve when an active output differs from the target. This task-linked feedback is built into the environmental wiring; its viability semantics are not learned. A second read requires both an active first route and retained reserve. Correct routing therefore preserves second-payload access for every preparation; a wrong route loses it when payload and nuisance differ. An abstaining controller retains its reserve but does not activate the second read.

The first-channel partitions above are measured **before this maintenance feedback**. On an active probe, reserve status is itself the equality bit `reserve = 1[output = p]`. Reading both output and reserve would reconstruct `p` as `output XOR (1 - reserve)`. Thus the combined transcript can reveal additional information; this experiment does not establish permanent target inaccessibility or an all-word capacity deficit. Its later effect is on reserve and access to a fresh payload. Each context has an independent reserve, and there is no ongoing self-repair or repeated resource-regeneration loop.

## Reproduction, audit and interpretation

From the repository root:

```sh
python -m examples.grounded_routing_lab > grounded_routing_results.json
python -m unittest discover -v
```

The benchmark emits resource allocations, phase ranges, exact control counts, abstentions and the out-of-family result. Independent `affine_candidates` calculations check the physically computed candidate bank; direct channel equations check the routed outputs and reserve effects. The ordinary learner is used only by this verification code. It demonstrates that established finite adaptive inference reproduces the reported behaviour.

The 7.0.0a2 replay executes 4,800 complete physical circuit runs and checks 4,288 channels, each on the four payload/nuisance preparations. It covers all 256 environmental-key/action-order combinations and all 256 environmental-key/donor-key combinations. An additional 19,008 active-probe assertions verify that the first output together with reserve feedback reconstructs the original target. The regression tests also change hidden key cells after training, corrupt a single outcome into contradictory evidence, test resource exhaustion and verify the channel of the fresh second payload.

The supported conclusion is conditional: stored action/outcome correspondence is processed by a fixed circuit into a routing state that changes held-out physical access; causal interventions locate that dependence, and incomplete or misspecified evidence produces the predicted failures. Nothing here selects a unique observer or establishes a new category of computation.

The conservative representation follows the established circuit tradition of [Fredkin and Toffoli, *Conservative Logic*](https://hdl.handle.net/1721.1/149008). Intervention-relative descriptions and their limitations have established antecedents in [Beckers and Halpern, *Abstracting Causal Models*](https://arxiv.org/abs/1812.03789). Neither reference is evidence for this experiment's numerical results, which come from its reproducible finite audit. No scientific-priority claim is made.

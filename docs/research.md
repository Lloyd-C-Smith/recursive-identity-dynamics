# RID research foundations and version 2.0 models

### A research programme on identity, observerhood and recursive organisation

**Identity as an attractor. Observation as participation. Reality as a problem of recursive organisation.**

What if identity is not a thing that survives change, but the organisation of change around an invariant? What if an observer is not fundamentally outside the world it describes, but a process within that world whose representations participate in its subsequent evolution?

Recursive Identity Dynamics (RID) investigates these questions through philosophy, dynamical systems and computational experimentation. The version 2.0 source in this repository includes a symbolic model of commitment and a control experiment in which an agent learns the effects of its own actions.

## The radical thesis

RID proposes that identity is better understood as a dynamically maintained organisation than as an immutable substance. A system can change its constituent states while preserving a pattern that structures its future transitions.

The deeper conjecture is that recursive self-representation can become an organising force: a system's representation of itself may help determine what that system subsequently becomes.

This opens a research programme extending from symbolic identity to endogenous observerhood, reciprocal modelling and the relationship between representation and reality. These are hypotheses to investigate, not discoveries already established by the software.

## The self as a privileged attractor

RID deliberately privileges the symbol `self`. This is an architectural choice, not an accidental defect. Symmetry breaking, initial conditions and inductive biases are legitimate ingredients of dynamical systems.

The experiment is not intended to demonstrate that a system invents the concept of self from nothing. It investigates how a designated candidate acquires strength, contextual breadth, dominance and persistent commitment through repeated updates.

A privileged candidate and a dynamically maintained attractor are conceptually distinct. The former specifies a bias; the latter concerns the resulting dynamics. Privileging a candidate does not by itself demonstrate an attractor, nor does it preclude one.

The ambitious question is whether recursive reinforcement can produce a regime in which identity becomes an organising constraint on subsequent interpretation, rather than merely a surviving label.

## A dynamical research framework

As a proposed abstraction, let the internal state be x, the incoming stimulus be u, and the self-representation be s. A coupled system can be expressed as:

```text
x(t+1) = F(x(t), s(t), u(t))
s(t+1) = G(s(t), x(t), u(t))
```

The important possibility is a feedback relation: the system updates its representation of itself, and that representation influences the system's future organisation.

An identity attractor, in the stronger dynamical sense, would be an invariant or recurrent set with a basin of attraction and measurable recovery after perturbation. In a stochastic or time-dependent system, the appropriate notion of stability must be specified accordingly. A dominant token or a commitment event alone is not proof of such an attractor.

This abstraction describes the research target, not a claim that the current implementation realises every component of it.

## Beyond identity: the observer within reality

RID explores a progression of increasingly ambitious questions:

- **Identity:** Can continuity of organisation persist despite changes in constituent states?
- **Recursive self-modelling:** Can a representation of the system become causally important to its own persistence?
- **Endogenous observation:** Can an information-registering process model its environment while accounting for its own participation in that environment?
- **Reciprocal modelling:** Can interacting observers jointly generate stable relational structures through mutual representation and action?
- **Ontology:** To what extent are the structures available to an observer shaped by the interplay between external constraints and recursive interpretation?

The last question motivates a speculative view of reality as an interplay between constraint and interpretation. It does not imply that belief alone changes external physical laws. Internal coherence and external accuracy remain distinct; the environment constrains which interpretations succeed.

The programme also asks whether recursive organisation could illuminate the functional prerequisites of consciousness. It does not equate symbolic stability with subjective experience.

## Running RID 2.0

Use Python 3.10 or later. From the repository root, the following commands install the symbolic driver's dependency, run the test suite and run the default experiments. The control experiments use the Python standard library.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m rid_v2 > results.json
```

The default report covers seeds 0 through 9 and 240 turns per run. It includes per-seed results, paired differences and a checksum of each disturbance schedule. To inspect the trajectories for a single seed, include the per-turn trace.

```bash
python -m rid_v2 --scenario reversal --seeds 42 --steps 240 --trace > reversal.json
```

### Symbolic commitment

The symbolic driver tracks a deliberately privileged `self` among five competing symbols. Before commitment, `self` must lead with sufficient strength and margin, occur in at least eight distinct contexts, and satisfy the integrity and mode criteria for 25 consecutive evaluations. The minimum turn for the first qualifying evaluation is 1,200. Strength continues to change after commitment. Six consecutive turns below the maintenance criteria (leadership, strength or integrity) release the commitment. The same symbol can qualify again.

Goal coherence measures the overlap between consecutive sets of inferred goals, averaged over the last ten transitions. Repeated tokens can increase the evidence for a goal. The graph derives its relations from the original tokens and counts each distinct directed, typed edge once. The symbolic observer records each update and the exact turns at which commitments change. Interventions can insert a goal, change the current mode or pause subsequent reinforcement for a specified number of turns.

```bash
python recursive_identity_dynamics/recursive_identity_dynamics.py --seed 42 --steps 5000 --summary symbolic.json
```

Use `--stimuli path/to/inputs.txt` to replay one stimulus per line and `--no-late-bias` to turn off the scheduled convergence pressure while retaining the privileged candidate. The summary reports the seed and the commitment history. An integration test supplies eight alternating self-bearing contexts, switches to origin-bearing input, then restores the original contexts. With the default thresholds the model commits at turn 1,224, releases at 1,244 and recommits at 1,376. The heterogeneous 5,000-turn input stream for seed 42 produces zero commitments under these settings.

The [pre-v2 source snapshot](https://github.com/Lloyd-C-Smith/recursive-identity-dynamics/tree/b57bfc7206f201a468ca01f3d10a5e206313cd12) preserves the original driver. A separate run of that driver with Python's random seed set to 42 locked `self` at turn 3,312. The original driver also uses a wall-clock cooldown. Its [archived summary](../recursive_identity_dynamics/summary.json) has no recorded seed.

### A predictive model of the agent's own action

In the control experiment an agent has a position, a target of zero and an action bounded between −1 and +1. Its privileged self-representation contains an estimate of how far **its own** action will move it. Before each transition, the agent chooses an action and predicts its effect. It updates the estimate using the observed error. The simulator knows the true action gain. The agent has access to positions, its applied action and, after a joint transition, the other agents' actions. Their influence on its position is governed by a known coupling. The random disturbance is hidden when actions are chosen.

The physical update for agent $i$ is

$$
x_{i,t+1} = x_{i,t} + g_i a_{i,t} + c\,\bar a_{-i,t} + \epsilon_{i,t}.
$$

Here $g_i$ is the physical action gain, $c$ is the coupling strength, and $\bar a_{-i,t}$ is the other agents' mean action, taken as zero for a single agent. Each observer can learn to anticipate each peer's action from its publicly observed distance to target. All agents choose from the same pre-turn state. A full-state forecast is recorded before the transition. For learning about its own actions, each agent can subsequently account for the observed contribution of its peers.

The agent also measures how much its own-action estimate improves prediction over a passive forecast. Discounted evidence raises or lowers commitment to `self`. The ordinary predictive policy can consult the estimate at any evidence level. A separate condition makes commitment a requirement for consulting it. The symbolic text driver and the scalar control experiment are two different models. The gain estimate has a defined physical referent in the latter.

### Experiments and outcomes

Each scenario starts every condition with identical initial states, disturbances and warm-up behaviour. Immediately before the midpoint transition, all arms receive a displacement of 1.5 state units (opposite directions in the two-agent scenario). Subsequent actions can produce different trajectories. Recovery is the first post-event turn in a run of three consecutive turns with all agents within 0.25 units of their target. An arm that never recovers within the observation window reports `null`.

| Scenario | Intervention and comparison |
| --- | --- |
| `stable` | The original gain of +0.5 remains correct. Compare learned control, fixed-prior control, a trial-and-error policy and learned control gated by commitment. |
| `reversal` | Reverse the actuator gain from +0.5 to −0.5 and compare the same four policies. The trial-and-error policy can change direction after two worsening corrections using the size and direction of the observed error. |
| `memory` | Invert the stored gain in one copy of the agent. Its physical actuator, original prior and evidence history are preserved. |
| `coupled` | Two agents share action effects. After a common warm-up, compare continued use of peer predictions with withdrawing them. |

In the fixed-prior and trial-and-error arms a copy of the predictive model continues learning from the applied action. The forecast and commitment fields describe that model. The externally measured position error and time in band describe the actual controller's performance.

**Observed reversal results.** These are the default ten seeds, with 120 post-event turns per arm. Each seed contributes equally.

| Policy | Runs recovered | Median recovery turn among recoveries | Mean absolute distance from target |
| --- | ---: | ---: | ---: |
| Learned self-model | 10/10 | 12 | 0.268 |
| Fixed original gain | 0/10 | — | 31.545 |
| Trial and error | 10/10 | 7 | 0.135 |
| Learned gain used only while committed | 10/10 | 36 | 2.000 |

The fixed-prior policy starts with the correct gain in the stable scenario and recovers in a median of three turns. After a reversal, continuing to use the learned gain restores control. Trial and error recovers faster on this task. Requiring explicit commitment delays recovery. The inversion of the physical gain and the inversion of the stored estimate give sign-symmetric trajectories for the learned controller in this scalar model and count as related checks. In the coupled scenario, peer forecasts increase the fraction of post-event turns with both agents in band from 86.3% to 94.2%.

These experiments establish which pathways affect regulation in the specified environment. A mathematical basin of attraction, causal necessity for identity in general, and emergence of shared meanings remain open research questions.

### Source

| Path | Role |
| --- | --- |
| [Symbolic engine](../recursive_identity_dynamics/recursive_identity_dynamics.py) | Stimulus generation and replay, goal updates, reinforcement, integrity interventions and the commitment gate |
| [Predictive agent](../rid_v2/model.py) | Own-action gain estimation, reversible commitment and memory intervention |
| [Interactive world](../rid_v2/environment.py) | Matched disturbances, simultaneous actions, peer predictions and external outcome measurements |
| [Comparison controller](../rid_v2/controls.py) | Outcome-driven direction changes |
| [Experiments](../rid_v2/experiments.py) | Matched interventions, per-turn traces, recovery and per-seed comparisons |
| [Tests](../tests/) | Regression checks for both models and their public entry points |

## Authorship and citation

Created by **Lloyd Christopher Smith**.

The existing software citation is retained under the original RID title:

> Lloyd Christopher Smith. (2026). *Recursive Identity Dynamics* (Version v1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.21131741

## Licence

See [LICENSE](../LICENSE).

## Earlier work

The original research roadmap and an alternative model in which every symbol could become the leading candidate are preserved in the project history. [Research roadmap](https://github.com/Lloyd-C-Smith/recursive-identity-dynamics/blob/6a38dac28187f17ed80078564992bd7a6dbe6d21/RESEARCH_ROADMAP.md) · [Alternative model and its documentation](https://github.com/Lloyd-C-Smith/recursive-identity-dynamics/tree/544b0102d4953a8d799ad283e0c85e7cda2e9161).

"""A signed actuator and a shared disturbance field for RID experiments."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Protocol, Sequence

from .model import Agent, Observation


def make_schedule(
    seed: int, steps: int, n_agents: int = 1, *, noise_scale: float = 0.12
) -> tuple[tuple[float, ...], ...]:
    """Draw one additive disturbance per agent per turn, independently of actions."""
    if steps < 0 or n_agents < 1:
        raise ValueError("steps must be non-negative and n_agents positive")
    if not math.isfinite(noise_scale) or noise_scale < 0:
        raise ValueError("noise_scale must be finite and non-negative")
    rng = random.Random(seed)
    return tuple(
        tuple(rng.uniform(-noise_scale, noise_scale) for _ in range(n_agents))
        for _ in range(steps)
    )


@dataclass
class _PeerResponse:
    """Estimate a peer's action from its publicly observed target error.

    A discounted least-squares fit keeps recent evidence and starts from a
    neutral prediction. Clipping prevents large excursions from dominating it.
    """

    product: float = 0.0
    power: float = 0.0

    def predict(self, cue: float) -> float:
        slope = self.product / (self.power + 0.05)
        return max(-1.0, min(1.0, slope * cue))

    def observe(self, cue: float, action: float) -> None:
        self.product = 0.95 * self.product + cue * action
        self.power = 0.95 * self.power + cue * cue


@dataclass(frozen=True)
class WorldStep:
    before: tuple[float, ...]
    after: tuple[float, ...]
    actions: tuple[float, ...]
    predicted_peer_actions: tuple[float, ...]
    peer_actions: tuple[float, ...]
    predictions: tuple[float, ...]
    observations: tuple[Observation, ...]
    in_band: tuple[bool, ...]
    mean_abs_error: float


class Controller(Protocol):
    """An alternative policy with no access to the shadow agent's model."""

    def act(self, state: float) -> float: ...

    def observe(self, before: float, action: float, after: float) -> None: ...


class World:
    """Each action moves its owner and, through known coupling, its peers.

    Agent positions and targets are public. Each observer fits a model to
    each peer's past actions. All agents decide from the same pre-turn state.
    The actual actuator gains and upcoming disturbances are private to the
    environment. Physical errors are measured relative to each agent's target.
    """

    def __init__(
        self,
        gains: Sequence[float],
        *,
        initial_states: Sequence[float] | None = None,
        coupling: float = 0.0,
        target_band: float = 0.25,
        model_peers: bool = True,
    ):
        self.n_agents = len(gains)
        if self.n_agents < 1:
            raise ValueError("at least one agent is required")
        if not math.isfinite(target_band) or target_band < 0:
            raise ValueError("target_band must be finite and non-negative")
        if not math.isfinite(coupling):
            raise ValueError("coupling must be finite")
        self.set_gains(gains)
        self.states = (
            (0.0,) * self.n_agents
            if initial_states is None
            else self._vector(initial_states, "initial_states")
        )
        self.coupling = coupling
        self.target_band = target_band
        self.model_peers = model_peers
        self._peers = tuple(
            {j: _PeerResponse() for j in range(self.n_agents) if j != i}
            for i in range(self.n_agents)
        )

    def _vector(self, values: Sequence[float], name: str) -> tuple[float, ...]:
        values = tuple(float(x) for x in values)
        if len(values) != self.n_agents or not all(math.isfinite(x) for x in values):
            raise ValueError(f"{name} needs one finite value per agent")
        return values

    def set_gains(self, gains: Sequence[float]) -> None:
        """Replace physical actuator responses, including their polarity."""
        self.gains = self._vector(gains, "gains")

    def displace(self, offsets: Sequence[float]) -> None:
        offsets = self._vector(offsets, "offsets")
        self.states = self._vector(
            tuple(x + offset for x, offset in zip(self.states, offsets)), "displaced states"
        )

    def step(
        self,
        agents: Sequence[Agent],
        forcing: Sequence[float],
        *,
        feedback: bool = True,
        controllers: Sequence[Controller] | None = None,
    ) -> WorldStep:
        """Advance one turn, optionally delegating decisions to comparison policies.

        Agents still predict and learn from the actions actually taken. In a
        controller run, those predictions are shadow measurements. Controllers
        observe the physical transition without access to agent diagnostics.
        """
        if len(agents) != self.n_agents or len({id(a) for a in agents}) != self.n_agents:
            raise ValueError("supply a distinct agent for each position")
        if controllers is not None:
            if len(controllers) != self.n_agents:
                raise ValueError("supply one controller per agent")
            identities = {id(c) for c in controllers}
            if len(identities) != self.n_agents or identities.intersection(id(a) for a in agents):
                raise ValueError("controllers must be distinct from agents and each other")
        forcing = self._vector(forcing, "forcing")
        before = self.states
        cues = tuple(
            max(-1.0, min(1.0, a.target - x)) for a, x in zip(agents, before)
        )
        predicted_peers = tuple(
            sum(model.predict(cues[j]) for j, model in peers.items()) / len(peers)
            if self.model_peers and peers else 0.0
            for peers in self._peers
        )
        decision_states = tuple(x + self.coupling * peer for x, peer in zip(before, predicted_peers))
        if controllers is None:
            actions = tuple(a.act(x, feedback=feedback) for a, x in zip(agents, decision_states))
        else:
            actions = tuple(c.act(x) for c, x in zip(controllers, decision_states))
        actions = self._vector(actions, "actions")
        if any(abs(action) > 1.0 for action in actions):
            raise ValueError("actions must be between -1 and 1")
        predictions = tuple(
            x + agent.gain * action + self.coupling * peer
            for x, agent, action, peer in zip(before, agents, actions, predicted_peers)
        )
        actual_peers = tuple(
            sum(actions[j] for j in peers) / len(peers) if peers else 0.0
            for peers in self._peers
        )
        after = tuple(
            x + gain * action + self.coupling * peer + noise
            for x, gain, action, peer, noise in zip(
                before, self.gains, actions, actual_peers, forcing
            )
        )
        after = self._vector(after, "resulting states")
        # Peer actions become public only after the joint transition. Subtract
        # their known physical effect when updating each agent's own actuator model.
        observations = tuple(
            agent.observe(x, action, y, external_change=self.coupling * peer)
            for agent, x, action, y, peer in zip(agents, before, actions, after, actual_peers)
        )
        if controllers is not None:
            for controller, x, action, y in zip(controllers, before, actions, after):
                controller.observe(x, action, y)
        if self.model_peers:
            for peers in self._peers:
                for j, model in peers.items():
                    model.observe(cues[j], actions[j])
        self.states = after
        physical_errors = tuple(abs(y - agent.target) for y, agent in zip(after, agents))
        return WorldStep(
            before=before,
            after=after,
            actions=actions,
            predicted_peer_actions=predicted_peers,
            peer_actions=actual_peers,
            predictions=predictions,
            observations=observations,
            in_band=tuple(error <= self.target_band for error in physical_errors),
            mean_abs_error=sum(physical_errors) / self.n_agents,
        )

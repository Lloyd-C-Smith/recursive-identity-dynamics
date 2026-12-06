"""A privileged self-representation in an action-dependent scalar environment.

The content of `self` is a learned estimate of the change caused by one unit of
the agent's own action. The agent uses that estimate both to predict outcomes
and to choose actions. A separate running score measures the evidence for this
representation relative to predicting only the external change. Commitment is
a reversible reading of this score.
"""

from dataclasses import dataclass
from math import copysign, isfinite
from typing import Optional


def _finite(value: float, name: str) -> float:
    value = float(value)
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


@dataclass(frozen=True)
class Observation:
    """Predictions made before learning, followed by the updated measurements."""

    prediction: float
    passive_prediction: float
    error: float
    evidence: float
    coherence: float
    strength: float
    committed: bool


class Agent:
    """Estimate and use own actuator gain with normalized error correction.

    Each update retains 88% of the previous strength and coherence. Strength
    starts at 0.2 for the designated self candidate. Sustained evidence raises
    it across 0.55, and a drop to 0.25 releases the commitment. The estimated
    gain remains plastic in either state. These are model parameters.
    """

    SELF = "self"
    _RETENTION = 0.88
    _RESOLUTION = 0.05
    _COMMIT = 0.55
    _RELEASE = 0.25

    def __init__(
        self,
        target: float = 0.0,
        prior_gain: float = 0.5,
        learning_rate: float = 0.2,
    ) -> None:
        self.target = _finite(target, "target")
        self.prior_gain = _finite(prior_gain, "prior_gain")
        self.learning_rate = _finite(learning_rate, "learning_rate")
        if not 0.0 <= self.learning_rate <= 1.0:
            raise ValueError("learning_rate must be between 0 and 1")
        self.gain = self.prior_gain
        self.strength = 0.2
        self.coherence = 0.0
        self.committed = False

    @property
    def invariant(self) -> Optional[str]:
        """The currently committed symbol, if any."""
        return self.SELF if self.committed else None

    def act(self, state: float, *, feedback: bool = True) -> float:
        """Bounded correction using the learned gain, or the original prior.

        The fixed-prior comparison uses identical observations, target and
        action limits. A lower bound on the gain magnitude permits exploratory
        corrections when the learned gain passes through zero.
        """
        state = _finite(state, "state")
        gain = self.gain if feedback else self.prior_gain
        effective_gain = copysign(max(abs(gain), self._RESOLUTION), gain)
        correction = (self.target - state) / effective_gain
        return max(-1.0, min(1.0, correction))

    def observe(
        self,
        before: float,
        action: float,
        after: float,
        *,
        external_change: float = 0.0,
    ) -> Observation:
        """Learn from a transition using the action that was actually applied.

        `external_change` is the part of the transition separately accounted
        for (e.g. observable peer action through a known coupling). Unknown
        forcing remains in the prediction error. An action of zero supplies
        no information about gain.
        """
        before = _finite(before, "before")
        action = _finite(action, "action")
        after = _finite(after, "after")
        external_change = _finite(external_change, "external_change")
        if abs(action) > 1.0:
            raise ValueError("action must be between -1 and 1")

        passive_prediction = before + external_change
        prediction = passive_prediction + self.gain * action
        error = after - prediction
        passive_error = abs(after - passive_prediction)

        # Relative reduction in absolute prediction error. The resolution
        # prevents vanishing changes from counting as strong evidence.
        evidence = max(0.0, passive_error - abs(error)) / (
            passive_error + self._RESOLUTION
        )
        accuracy = self._RESOLUTION / (self._RESOLUTION + abs(error))
        weight = 1.0 - self._RETENTION
        self.strength += weight * (evidence - self.strength)
        self.coherence += weight * (accuracy - self.coherence)
        if self.strength >= self._COMMIT:
            self.committed = True
        elif self.strength <= self._RELEASE:
            self.committed = False

        # Normalized least-mean-squares update. Regularization reduces the
        # influence of small actions whose effects are hard to distinguish.
        self.gain += self.learning_rate * error * action / (
            action * action + self._RESOLUTION**2
        )
        return Observation(
            prediction, passive_prediction, error, evidence,
            self.coherence, self.strength, self.committed,
        )

    def perturb_memory(self, gain: float) -> None:
        """Replace the learned gain while preserving its prior and history."""
        self.gain = _finite(gain, "gain")

"""Outcome-driven control for comparing policies on the same physical task."""

from math import copysign, isfinite


class DirectionController:
    """Reverse a bounded proportional controller after two worsening moves.

    The controller starts with the supplied actuator polarity and fixed gain
    magnitude. It retains the current direction and a count of consecutive
    failed corrections. It does not fit or query a forward predictor.
    """

    def __init__(self, target: float = 0.0, prior_gain: float = 0.5) -> None:
        if not isfinite(target) or not isfinite(prior_gain):
            raise ValueError("target and prior_gain must be finite")
        self.target = target
        self.direction = copysign(1.0, prior_gain)
        self._magnitude = max(abs(prior_gain), 0.05)
        self._failures = 0

    def act(self, state: float) -> float:
        if not isfinite(state):
            raise ValueError("state must be finite")
        correction = self.direction * (self.target - state) / self._magnitude
        return max(-1.0, min(1.0, correction))

    def observe(self, before: float, action: float, after: float) -> None:
        """Count a failed correction when error grows on the same target side.

        Ignore weak motor commands (below 0.25) and small changes in absolute
        error (at most 0.05 state units). A crossing of the target is an
        overshoot. It supplies no evidence for reversing direction.
        """
        if not all(isfinite(value) for value in (before, action, after)):
            raise ValueError("before, action and after must be finite")
        if abs(action) > 1.0:
            raise ValueError("action must be between -1 and 1")
        start_error = before - self.target
        end_error = after - self.target
        worsening = (
            abs(action) >= 0.25
            and start_error * self.direction * action < 0
            and start_error * end_error > 0
            and abs(end_error) > abs(start_error) + 0.05
        )
        self._failures = self._failures + 1 if worsening else 0
        if self._failures == 2:
            self.direction *= -1.0
            self._failures = 0

"""Identity formation, value-weighted choice and learning from observed outcomes."""

from __future__ import annotations

from math import fsum, isfinite
from uuid import uuid4

from ._types import InvalidTransitionError, VersionConflictError
from ._validation import _number, _text


def _finite(field: str, value: object) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a finite number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{field} must be a finite number") from exc
    if not isfinite(number):
        raise ValueError(f"{field} must be a finite number")
    return number


def _weights(values: object) -> dict[str, float]:
    if not isinstance(values, dict) or not values:
        raise ValueError("priorities must be a nonempty mapping of names to positive weights")
    weights = {}
    for label, value in values.items():
        key = _text("priority", label, identifier=True)
        weight = _finite(f"weight for {key!r}", value)
        if weight <= 0:
            raise ValueError(f"weight for {key!r} must be positive")
        weights[key] = weight
    # Scaling first also handles several finite weights near the maximum float.
    largest = max(weights.values())
    scaled = {key: weight / largest for key, weight in weights.items()}
    total = fsum(scaled.values())
    normalized = {key: value / total for key, value in scaled.items()}
    if 0.0 in normalized.values():
        raise ValueError("priority weight ratio is too large to retain every positive weight")
    return normalized


def _effects(field: str, values: object, priorities: dict) -> dict[str, float]:
    if not isinstance(values, dict) or not values:
        raise ValueError(f"{field} must be a nonempty mapping of priorities to effects")
    impacts = {}
    for label, value in values.items():
        key = _text("priority", label, identifier=True)
        if key not in priorities:
            raise ValueError(f"unknown priority {key!r} in {field}")
        effect = _finite(f"{field} for {key!r}", value)
        if not -1 <= effect <= 1:
            raise ValueError(f"{field} for {key!r} must be between -1 and 1")
        impacts[key] = effect
    return impacts


def _profile(previous: dict | None, command: dict) -> tuple[dict, dict]:
    if command["op"] == "form":
        if previous is not None:
            raise InvalidTransitionError("This self already exists. Use reorient to change it.")
    else:
        _text("reason", command.get("reason"))
        expected = _number("expected_version", command.get("expected_version"), 1)
        if expected != previous["version"]:
            raise VersionConflictError(f"Expected self version {expected}, found {previous['version']}")

    name = _text("name", command.get("name"))
    purpose = _text("purpose", command.get("purpose"))
    priorities = _weights(command.get("priorities"))
    if previous is None:
        current = {
            "self_id": str(uuid4()), "version": 1, "decision_count": 0,
            "reflection_count": 0, "experiences": {}, "last_reflection": None,
        }
    else:
        current = dict(previous, version=previous["version"] + 1)
    current.update(name=name, purpose=purpose, priorities=priorities)
    return current, {key: value for key, value in current.items() if key != "experiences"}


def _choose(previous: dict, command: dict) -> tuple[dict, dict]:
    situation = _text("situation", command.get("situation"))
    options = command.get("options")
    if not isinstance(options, list) or not options:
        raise ValueError("options must be a nonempty list")
    priorities = previous["priorities"]
    scores = {}
    experience_counts = {}
    winner = runner_up = None
    winner_contributions = runner_up_contributions = {}
    for option in options:
        if not isinstance(option, dict):
            raise ValueError("each option must contain a key and impacts")
        action = _text("option key", option.get("key"), identifier=True)
        if action in scores:
            raise ValueError(f"duplicate option key {action!r}")
        impacts = _effects("impacts", option.get("impacts"), priorities)
        experience = previous["experiences"].get(action, {})
        counts = {}
        predictions = {}
        for dimension in priorities:
            estimate = impacts.get(dimension, 0.0)
            observed = experience.get(dimension)
            if observed is not None:
                # The caller's estimate counts as one observation for this decision.
                count = observed["count"]
                counts[dimension] = count
                estimate = (estimate + count * observed["mean"]) / (1 + count)
            predictions[dimension] = estimate
        if counts:
            experience_counts[action] = counts
        contributions = {key: priorities[key] * prediction for key, prediction in predictions.items()}
        score = fsum(contributions.values())
        scores[action] = score
        if winner is None or score > scores[winner]:
            runner_up, runner_up_contributions = winner, winner_contributions
            winner = action
            winner_predictions = predictions
            winner_contributions = contributions
        elif runner_up is None or score > scores[runner_up]:
            runner_up, runner_up_contributions = action, contributions

    deciding_priority = None
    if runner_up is not None and scores[winner] > scores[runner_up]:
        deciding_priority = max(
            sorted(priorities), key=lambda key: winner_contributions[key] - runner_up_contributions[key]
        )
    current = dict(previous, version=previous["version"] + 1,
                   decision_count=previous["decision_count"] + 1)
    return current, {
        "self_id": current["self_id"], "version": current["version"],
        "decision_id": command["event_id"], "situation": situation, "action": winner,
        "priorities": priorities.copy(), "scores": scores,
        "predicted": winner_predictions, "contributions": winner_contributions,
        "experience_counts": experience_counts, "runner_up": runner_up,
        "deciding_priority": deciding_priority,
    }


def _reflect(previous: dict, command: dict, receipt: dict | None) -> tuple[dict, dict]:
    decision_id = _text("decision_id", command.get("decision_id"), identifier=True)
    note = _text("note", command.get("note"))
    if (receipt is None or receipt.get("decision_id") != decision_id
            or receipt.get("self_id") != previous["self_id"]):
        raise InvalidTransitionError(f"No decision {decision_id!r} for this self")
    action = receipt["action"]
    # A later reorientation cannot change the vocabulary or forecast of this decision.
    outcomes = _effects("outcomes", command.get("outcomes"), receipt["priorities"])
    expected = {dimension: receipt["predicted"][dimension] for dimension in outcomes}
    experience = previous["experiences"].get(action, {}).copy()
    for dimension, outcome in outcomes.items():
        old = experience.get(dimension)
        count = 1 if old is None else old["count"] + 1
        mean = outcome if old is None else old["mean"] + (outcome - old["mean"]) / count
        experience[dimension] = {"count": count, "mean": mean}
    experiences = previous["experiences"].copy()
    experiences[action] = experience
    reflection = {"decision_id": decision_id, "action": action, "outcomes": outcomes, "note": note}
    current = dict(previous, version=previous["version"] + 1,
                   reflection_count=previous["reflection_count"] + 1,
                   last_reflection=reflection, experiences=experiences)
    return current, dict(reflection, self_id=current["self_id"], version=current["version"],
                         expected=expected, reflection_count=current["reflection_count"])


def transition(
    previous: dict | None, command: dict, decision_receipt: dict | None = None,
) -> tuple[dict, dict]:
    """Return the next state and event receipt without modifying the previous state.

    Storage replays existing event receipts and enforces a single reflection per decision.
    """
    operation = command.get("op")
    _text("event_id", command.get("event_id"), identifier=True)
    if operation not in ("form", "reorient", "choose", "reflect"):
        raise ValueError(f"Unknown self operation {operation!r}")
    if operation != "form" and previous is None:
        raise InvalidTransitionError("Form a self first.")
    if operation in ("form", "reorient"):
        return _profile(previous, command)
    if operation == "choose":
        return _choose(previous, command)
    return _reflect(previous, command, decision_receipt)

"""A persistent self that chooses according to its priorities and remembered outcomes."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from uuid import uuid4

from ._self_dynamics import transition
from ._store import Store
from ._types import InvalidTransitionError
from ._validation import _text


def _event_id(value: str | None) -> str:
    return uuid4().hex if value is None else _text("event_id", value, identifier=True)


def _origin() -> dict:
    return {
        "op": "form", "event_id": _event_id(None), "name": "RID",
        "purpose": "I explore unfamiliar things, care for what is entrusted to me, "
                   "and carry useful discoveries forward.",
        "priorities": {"curiosity": 0.5, "care": 0.3, "continuity": 0.2},
    }


def _mapping(field: str, values: Mapping) -> dict:
    if not isinstance(values, Mapping):
        raise ValueError(f"{field} must be a mapping")
    return {_text(f"{field} key", key, identifier=True): value for key, value in values.items()}


def _freeze(value):
    """Detach public records from mutable JSON containers, including nested outcomes."""
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


@dataclass(frozen=True, slots=True)
class Experience:
    """A decision and the observed effects the host later reported for it."""

    decision_id: str
    action: str
    outcomes: Mapping[str, float]
    note: str


@dataclass(frozen=True, slots=True)
class SelfProfile:
    """Identity and priorities at a particular moment in this self's history."""

    self_id: str
    name: str
    purpose: str
    priorities: Mapping[str, float]
    version: int
    decision_count: int
    reflection_count: int
    last_reflection: Experience | None

    @classmethod
    def _read(cls, state: dict) -> SelfProfile:
        last = state["last_reflection"]
        return cls(state["self_id"], state["name"], state["purpose"], _freeze(state["priorities"]),
                   state["version"], state["decision_count"], state["reflection_count"],
                   Experience(**_freeze(last)) if last is not None else None)


@dataclass(frozen=True, slots=True)
class Decision:
    """One chosen action, its weighted forecast and the scores of its alternatives."""

    self_id: str
    version: int
    event_id: str
    situation: str
    action: str
    priorities: Mapping[str, float]
    scores: Mapping[str, float]
    predicted: Mapping[str, float]
    contributions: Mapping[str, float]
    experience_counts: Mapping[str, Mapping[str, int]]
    runner_up: str | None
    deciding_priority: str | None

    @classmethod
    def _read(cls, row: dict) -> Decision:
        values = dict(_freeze(row))
        values["event_id"] = values.pop("decision_id")
        return cls(**values)

    @property
    def reason(self) -> str:
        best = self.scores[self.action]
        if self.runner_up is None:
            why = "It was the only available action."
        elif self.deciding_priority is None:
            why = "It was the first listed action with the highest score."
        else:
            next_best = self.scores[self.runner_up]
            why = (f"Compared with “{self.runner_up}”, the biggest advantage I expected "
                   f"was in {self.deciding_priority}. My overall scores were "
                   f"{best:.4g} and {next_best:.4g}, respectively.")
        reason = f"I chose “{self.action}”. {why}"
        if self.experience_counts:
            remembered = ", ".join(f"“{action}”" for action in self.experience_counts)
            reason += f" I used past outcomes for {remembered}."
        return reason


@dataclass(frozen=True, slots=True)
class Reflection(Experience):
    """The observed outcome alongside the forecast made when the choice was recorded."""

    self_id: str
    version: int
    event_id: str
    expected: Mapping[str, float]
    reflection_count: int


@dataclass(frozen=True, slots=True)
class SelfEvent:
    """An accepted command and its original result, in this self's own timeline."""

    sequence: int
    event_id: str
    operation: str
    command: Mapping
    result: SelfProfile | Decision | Reflection


def _receipt(command: dict, row: dict) -> SelfProfile | Decision | Reflection:
    if command["op"] == "choose":
        return Decision._read(row)
    if command["op"] == "reflect":
        return Reflection(event_id=command["event_id"], **_freeze(row))
    return SelfProfile._read(row)


class SelfModel:
    """Access through Identity.self_model. Each stored namespace has one persistent self."""

    def __init__(self, store: Store):
        self._store = store

    def profile(self) -> SelfProfile:
        """Read the self, forming native RID on first use."""
        state = self._store.load_self()
        if state is None:
            try:
                state = self._store.apply_self(_origin(), transition)
            except InvalidTransitionError:
                # Another handle formed this same self between the read and the write.
                state = self._store.load_self()
                if state is None:
                    raise
        return SelfProfile._read(state)

    def who_am_i(self) -> str:
        """Introduce this self from its current profile and most recent observed outcome."""
        profile = self.profile()
        statement = profile.purpose.strip()
        if not statement.endswith((".", "!", "?")):
            statement += "."
        priorities = sorted(profile.priorities, key=lambda k: (-profile.priorities[k], k))
        weights = ", ".join(f"{key} ({profile.priorities[key]:.0%})" for key in priorities)
        account = f"I'm {profile.name}. {statement} My priorities are {weights}."
        if profile.last_reflection is not None:
            last = profile.last_reflection
            account += f" I remember choosing “{last.action}”. The reported outcome was “{last.note}”"
        return account

    def form(self, name: str, purpose: str, priorities: Mapping[str, float], *,
             event_id: str | None = None) -> SelfProfile:
        """Form a custom self before the first profile read or choice."""
        command = {"op": "form", "event_id": _event_id(event_id), "name": name,
                   "purpose": purpose, "priorities": _mapping("priorities", priorities)}
        return SelfProfile._read(self._store.apply_self(command, transition))

    def choose(self, situation: str, options: Mapping[str, Mapping[str, float]], *,
               event_id: str | None = None) -> Decision:
        """Select a candidate using the stored priorities and past outcomes for each action.

        Give each option a stable key and an effect estimate in [-1, 1] for at
        least one priority. List options in preferred tie-breaking order.
        """
        command = {
            "op": "choose", "event_id": _event_id(event_id), "situation": situation,
            "options": [{"key": action, "impacts": _mapping("impacts", impacts)}
                        for action, impacts in _mapping("options", options).items()],
        }
        row = self._store.apply_self(command, transition, origin=_origin())
        return Decision._read(row)

    def reflect(self, decision_id: str, outcomes: Mapping[str, float], *, note: str,
                event_id: str | None = None) -> Reflection:
        """Record one observation for a choice and learn the effects actually reported."""
        command = {"op": "reflect", "event_id": _event_id(event_id),
                   "decision_id": _text("decision_id", decision_id, identifier=True),
                   "outcomes": _mapping("outcomes", outcomes), "note": note}
        row = self._store.apply_self(command, transition)
        return Reflection(event_id=command["event_id"], **_freeze(row))

    def reorient(self, *, name: str, purpose: str, priorities: Mapping[str, float],
                 reason: str, expected_version: int, event_id: str | None = None) -> SelfProfile:
        """Deliberately change a self's direction while keeping its ID and experiences."""
        command = {"op": "reorient", "event_id": _event_id(event_id), "name": name,
                   "purpose": purpose, "priorities": _mapping("priorities", priorities),
                   "reason": reason, "expected_version": expected_version}
        return SelfProfile._read(self._store.apply_self(command, transition))

    def history(self, *, after: int = 0, limit: int = 100) -> tuple[SelfEvent, ...]:
        """Read accepted self events after a cursor. Reading history never forms a self."""
        result = []
        for item in self._store.self_history(after=after, limit=limit):
            command = item["command"]
            result.append(SelfEvent(item["sequence"], command["event_id"], command["op"],
                                    _freeze(command), _receipt(command, item["result"])))
        return tuple(result)

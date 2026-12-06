"""Pure commitment transitions. Stored events carry caller-assigned source IDs."""

from ._types import CommitmentExistsError, InvalidTransitionError, UnknownCommitmentError


def _status(votes: dict) -> str:
    challenges = sum(vote["signal"] == "challenge" for vote in votes.values())
    supports = len(votes) - challenges
    if challenges == 0 or supports > challenges:
        return "active"
    if challenges >= 2 and challenges > supports:
        return "suspended"
    return "contested"


def transition(previous: dict | None, command: dict) -> dict:
    """Apply one validated command. Leave the input state usable as a snapshot."""
    operation = command["op"]
    key = command["key"]
    event_id = command["event_id"]

    if operation == "commit" and previous is not None:
        raise CommitmentExistsError(f"Commitment {key!r} already exists. Use revise to replace it.")
    if operation != "commit" and previous is None:
        raise UnknownCommitmentError(f"No commitment named {key!r}.")

    if operation in ("commit", "revise"):
        return {
            "key": key,
            "value": command["value"],
            "status": "active",
            "version": 1 if previous is None else previous["version"] + 1,
            "declaration_id": event_id,
            "retirement_id": None,
            "votes": {},
        }

    if previous["status"] == "retired":
        raise InvalidTransitionError(f"Commitment {key!r} is retired. Use revise to reactivate it.")
    current = dict(previous, version=previous["version"] + 1)
    if operation == "retire":
        current.update(status="retired", retirement_id=event_id)
    elif operation == "observe":
        signal = command["signal"]
        if signal not in ("support", "challenge"):
            raise ValueError("signal must be 'support' or 'challenge'")
        votes = previous["votes"].copy()
        votes[command["source"]] = {"signal": signal, "event_id": event_id}
        current.update(votes=votes, status=_status(votes))
    else:
        raise ValueError(f"Unknown identity operation {operation!r}")
    return current

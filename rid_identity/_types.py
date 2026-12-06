"""Immutable public records and errors for the identity ledger."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


class IdentityError(Exception):
    """Base class for identity engine errors."""


class EventConflictError(IdentityError):
    """An event ID was already used for a different command."""


class VersionConflictError(IdentityError):
    """The stored commitment has a different version than the caller expected."""


class CommitmentExistsError(IdentityError):
    """The key is already declared for this identity."""


class UnknownCommitmentError(IdentityError):
    """This identity has no commitment with the requested key."""


class InvalidTransitionError(IdentityError):
    """The requested operation is unavailable in the commitment's current state."""


@dataclass(frozen=True, slots=True)
class Commitment:
    """The value and status of one named commitment at a particular version."""

    key: str
    value: str
    status: str
    version: int

    @classmethod
    def from_state(cls, state: dict) -> Commitment:
        return cls(state["key"], state["value"], state["status"], state["version"])


@dataclass(frozen=True, slots=True)
class Evidence:
    """A recorded operation and the provenance supplied by its caller."""

    event_id: str
    sequence: int
    key: str
    operation: str
    value: str | None
    signal: str | None
    source: str
    reason: str
    expected_version: int | None

    @classmethod
    def from_result(cls, row: dict) -> Evidence:
        command = row["command"]
        return cls(
            event_id=command["event_id"],
            sequence=row["sequence"],
            key=command["key"],
            operation=command["op"],
            value=command["value"],
            signal=command["signal"],
            source=command["source"],
            reason=command["reason"],
            expected_version=command["expected_version"],
        )


@dataclass(frozen=True, slots=True)
class Change:
    """An accepted operation and the commitment immediately before and after it."""

    evidence: Evidence
    before: Commitment | None
    after: Commitment

    @classmethod
    def from_result(cls, row: dict) -> Change:
        previous = row["before"]
        return cls(
            evidence=Evidence.from_result(row),
            before=Commitment.from_state(previous) if previous is not None else None,
            after=Commitment.from_state(row["after"]),
        )


@dataclass(frozen=True, slots=True)
class Explanation:
    """Current declaration, latest vote per source, and any retirement decision."""

    commitment: Commitment
    declaration: Evidence
    effective_evidence: tuple[Evidence, ...]
    retirement: Evidence | None

    @classmethod
    def from_results(cls, state: dict, rows: Iterable[dict]) -> Explanation:
        declaration_id = state["declaration_id"]
        retirement_id = state["retirement_id"]
        vote_ids = {vote["event_id"] for vote in state["votes"].values()}
        relevant_ids = vote_ids | {declaration_id}
        if retirement_id is not None:
            relevant_ids.add(retirement_id)
        evidence = {
            row["command"]["event_id"]: Evidence.from_result(row)
            for row in rows if row["command"]["event_id"] in relevant_ids
        }
        votes = sorted((evidence[key] for key in vote_ids), key=lambda vote: vote.sequence)
        return cls(
            commitment=Commitment.from_state(state),
            declaration=evidence[declaration_id],
            effective_evidence=tuple(votes),
            retirement=evidence[retirement_id] if retirement_id is not None else None,
        )

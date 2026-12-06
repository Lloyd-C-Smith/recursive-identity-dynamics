"""Install the SDK, then run python examples/agent_memory.py."""

from pathlib import Path
from tempfile import TemporaryDirectory

from rid_identity import Identity


def handover_instruction(identity: Identity) -> str:
    """The host agent builds its next instruction from active commitments."""
    brief_format = identity.context().get("brief_format")
    if brief_format is None:
        return "Hold the handover until the editor resolves the format."
    return f"Draft the handover in {brief_format}."


def main() -> None:
    # A service would use the same durable path on every start.
    with TemporaryDirectory() as directory:
        path = Path(directory) / "agent.sqlite"
        with Identity(path, "writer") as identity:
            identity.commit(
                "brief_format", "one page",
                source="design-brief", reason="The approved brief specifies a one-page handover.",
                event_id="brief-001",
            )

        with Identity(path, "writer") as identity:
            print(handover_instruction(identity))
            change = identity.observe(
                "brief_format", "challenge",
                source="editor", reason="The editor requested a two-page handover.",
                event_id="review-002",
            )
            print(handover_instruction(identity))
            identity.revise(
                "brief_format", "two pages",
                source="approved-amendment", reason="The editor approved the revised brief.",
                event_id="amendment-003", expected_version=change.after.version,
            )

        with Identity(path, "writer") as identity:
            print(handover_instruction(identity))
            explanation = identity.explain("brief_format")
            print("Basis for this format:", explanation.declaration.reason)


if __name__ == "__main__":
    main()

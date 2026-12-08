"""From the repository root, run python -m examples.meet_rid."""

from pathlib import Path
from tempfile import TemporaryDirectory

from rid_identity import Identity


SITUATION = "An unfamiliar four-note call turns up in our sound archive. How should I listen?"

# The host supplies estimates and explicit profile priorities.
OPTIONS = {
    "isolate the signal": {"curiosity": 0.9, "care": 0.4, "continuity": 0.6},
    "play both channels": {"curiosity": 0.62, "care": 0.7, "continuity": 0.6},
}

# A tiny simulated recording. The reply on the right makes the call on the left intelligible.
RECORDING = ("A voice sings four notes.", "A second voice answers with the same four notes.")
PLAYBACK = {"isolate the signal": RECORDING[:1], "play both channels": RECORDING}


def visit_archive(path: Path, *, record_outcome: bool) -> None:
    with Identity(path, "rid") as agent:
        me = agent.self_model
        # This demonstration deliberately supplies a legacy persona.
        if me.profile() is None:
            me.form("Archive guide", "I care for the archive.",
                    {"curiosity": .5, "care": .3, "continuity": .2})
        print(me.who_am_i())
        print("Self ID:", me.profile().self_id)
        decision = me.choose(SITUATION, OPTIONS)
        print("Choice:", decision.action)
        print(decision.reason)

        heard = PLAYBACK[decision.action]
        print("Playback:", " ".join(heard))
        if record_outcome:
            kept_reply = heard == RECORDING
            note = (
                "Playback kept the call and the answering voice together."
                if kept_reply else "Playback kept the call but left out the answering voice."
            )
            # The host knows which channels played. It supplies only that observed outcome.
            me.reflect(decision.event_id, {"continuity": 1.0 if kept_reply else -1.0}, note=note)
            print("Archive observation:", note)


def main() -> None:
    with TemporaryDirectory() as directory:
        path = Path(directory) / "rid.sqlite"
        print(SITUATION)
        visit_archive(path, record_outcome=True)
        print("\nThe archive reopens. Same recording, same options.")
        visit_archive(path, record_outcome=False)


if __name__ == "__main__":
    main()

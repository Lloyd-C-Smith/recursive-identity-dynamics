"""RID learns two environments, survives a restart, then relearns a changed one."""
from pathlib import Path
from tempfile import TemporaryDirectory

from rid_identity import Identity


START = {"health": .1}
GOOD = {"health": .9}
BAD = {"health": 0.0}
ACTIONS = {"left": {}, "right": {}}


def main():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "rid.sqlite"
        with Identity(path, "relay") as identity:
            me = identity.adaptive
            sid = me.configure({"health": .8})["self_id"]
            for _ in range(4):
                for context, correct in (("A", "left"), ("B", "right")):
                    for action in ACTIONS:
                        me.learn(context, action, START, GOOD if action == correct else BAD)
            for _ in range(3):
                me.probe("A", "relay", GOOD, BAD, reciprocal=(1, 0))
            print("Learned dependency:", me.assess("A")["dependencies"]["relay"]["status"])
            print("Before restart:", me.choose("A", START, ACTIONS)["action"],
                  me.choose("B", START, ACTIONS)["action"])

        with Identity(path, "relay") as identity:
            me = identity.adaptive
            assert me.snapshot()["self_id"] == sid
            print("Same learned self after restart:", sid)
            first = me.choose("A", START, ACTIONS)
            # The host changes the apparatus without changing the context label.
            surprise = me.reflect(first["event_id"], BAD)
            print("First prediction error:", surprise["forecast_error"], "suspect:", surprise["suspect"])
            check = me.choose("A", START, ACTIONS, explore=True)
            change = me.reflect(check["event_id"], BAD)
            print("Context changed:", change["changed"], "stale:", change["stale_actions"])
            check = me.choose("A", START, ACTIONS, explore=True)
            me.reflect(check["event_id"], GOOD)
            print("After relearning:", me.choose("A", START, ACTIONS)["action"],
                  me.choose("B", START, ACTIONS)["action"])
            assert me.choose("A", START, ACTIONS)["action"] == "right"
            assert me.choose("B", START, ACTIONS)["action"] == "right"

            empty = {"health": .2, "energy": 0.0}
            charged = {"health": .2, "energy": .8}
            repaired = {"health": .9, "energy": .3}
            for _ in range(4):
                me.learn("workshop", "charge", empty, charged)
                me.learn("workshop", "repair", charged, repaired)
            plan = me.choose("workshop", empty, {
                "charge": {}, "repair": {"requires": {"energy": .5}},
            }, horizon=2)
            print("New job:", " -> ".join(plan["plan"]))
            print("Derived intermediate goal:", plan["subgoals"])
            assert plan["plan"] == ["charge", "repair"]


if __name__ == "__main__":
    main()

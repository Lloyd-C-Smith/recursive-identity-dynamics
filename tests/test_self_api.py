import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType

from rid_identity import EventConflictError, Identity, InvalidTransitionError, VersionConflictError


class PublicSelfTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "selves.sqlite3"

    def test_unaccepted_first_choice_leaves_room_for_custom_formation(self):
        with Identity(self.path) as agent:
            me = agent.self_model
            self.assertIsNone(me.profile())
            with self.assertRaises(InvalidTransitionError):
                me.who_am_i()
            with self.assertRaises(InvalidTransitionError):
                me.choose("What next?", {"rush": {"unknown": 1}})
            self.assertIsNone(me.profile())
            self.assertEqual(me.history(), ())
            formed = me.form("Iris", "I keep a record.", {"accuracy": 4, "speed": 1},
                             event_id="first")
            self.assertEqual(me.profile(), formed)
            self.assertEqual(me.history()[0].result, formed)
            with self.assertRaises(InvalidTransitionError):
                me.form("Replacement", "I have a new task.", {"speed": 1})
            self.assertIn("I'm Iris. I keep a record.", me.who_am_i())

    def test_retries_return_original_true_account_even_after_reorientation(self):
        with Identity(self.path) as agent:
            me = agent.self_model
            agent.commit("self", "Keep the archive", source="editor", reason="My brief",
                         event_id="select")
            me.form("Archive", "I keep a record.", {"curiosity": .5, "care": .3, "continuity": .2})
            options = MappingProxyType({"inspect": {"curiosity": 1}, "file": {"care": 1}})
            first = me.choose("Handle a record", options, event_id="select")
            lesson = me.reflect(first.event_id, {"care": -1}, note="An edge tore.",
                                event_id="edge")
            new_values = {"care": .8, "curiosity": .2}
            profile = me.reorient(name="RID at the archive", purpose="I keep records intact.",
                                  priorities=new_values, reason="A page tore",
                                  expected_version=lesson.version, event_id="change")
            with self.assertRaises(VersionConflictError):
                me.reorient(name="RID", purpose="I explore.", priorities={"curiosity": 1},
                            reason="Older plan", expected_version=lesson.version)
            self.assertEqual(profile.self_id, first.self_id)
            self.assertEqual(me.profile().last_reflection.note, "An edge tore.")
            self.assertEqual(agent.context(), {"self": "Keep the archive"})
            self.assertEqual(agent.snapshot().sequence, 1)
        with Identity(self.path) as agent:
            me = agent.self_model
            self.assertEqual(me.choose("Handle a record", options, event_id="select"), first)
            self.assertEqual(me.reflect("select", {"care": -1}, note="An edge tore.",
                                        event_id="edge"), lesson)
            with self.assertRaises(EventConflictError):
                me.choose("Changed", options, event_id="select")
            self.assertEqual(me.choose("Handle a record", options).action, "file")
            self.assertEqual(me.profile().decision_count, 2)
            self.assertIn("An edge tore.", me.who_am_i())
            events = me.history(after=1, limit=3)
            self.assertEqual([event.result for event in events], [first, lesson, profile])
            self.assertEqual(events[-1].command["reason"], "A page tore")
            with self.assertRaises(TypeError):
                events[0].command["options"][0]["impacts"]["curiosity"] = 0
            with self.assertRaises(TypeError):
                first.priorities["care"] = 0

    def test_isolation_and_tie_break_after_serialization(self):
        with Identity(self.path) as agent, Identity(self.path, "other") as other:
            left, right = agent.self_model, other.self_model
            self.assertIsNone(left.profile())
            self.assertIsNone(right.profile())
            left.form("Left", "Configured test profile.", {"curiosity": 1})
            right.form("Right", "Configured test profile.", {"curiosity": 1})
            options = {"z": {"curiosity": 1}, "a": {"curiosity": 1}}
            decision = left.choose("Choose one", options, event_id="mine")
            self.assertEqual(decision.action, "z")
            self.assertIn("first listed", decision.reason)
            self.assertEqual(left.history()[-1].result, decision)
            self.assertNotEqual(left.profile().self_id, right.profile().self_id)
            self.assertEqual(right.profile().decision_count, 0)
            with self.assertRaises(InvalidTransitionError):
                right.reflect("mine", {"curiosity": -1}, note="Wrong namespace")
            with self.assertRaises(EventConflictError):
                left.choose("Choose one", dict(reversed(options.items())), event_id="mine")
            only = right.choose("Choose one", {"z": {"curiosity": 1}})
            self.assertIn("only available action", only.reason)

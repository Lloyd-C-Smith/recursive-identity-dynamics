"""Whole-workflow checks against the public, framework-independent API."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rid_identity import (
    CommitmentExistsError,
    EventConflictError,
    Identity,
    InvalidTransitionError,
    UnknownCommitmentError,
    VersionConflictError,
)


class IdentitySDKTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "agents.db"
        self.identity = Identity(self.path, "writer")
        self.addCleanup(self.identity.close)

    def test_new_process_resumes_and_explains_the_original_source(self):
        self.identity.commit("language", "isiZulu", source="brief", reason="Requested in the brief",
                             event_id="brief-1")
        code = """
import json, sys
from rid_identity import Identity
with Identity(sys.argv[1], "writer") as handle:
    change = handle.observe("language", "challenge", source="editor", reason="Locale changed",
                            event_id="edit-2", expected_version=1)
    print(json.dumps([handle.context(), change.after.version, handle.explain("language").declaration.source]))
"""
        result = subprocess.run([sys.executable, "-c", code, str(self.path)],
                                check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout), [{}, 2, "brief"])
        explained = self.identity.explain("language")
        self.assertEqual(explained.effective_evidence[0].reason, "Locale changed")
        self.assertEqual(explained.commitment.status, "contested")

    def test_get_state_changes_and_reconstruct_exact_decision_context(self):
        h = self.identity
        self.assertEqual(h.snapshot().sequence, 0)
        self.assertIsNone(h.get("format"))
        initial = h.commit("format", "one page", source="brief", reason="Initial brief")
        h.commit("language", "English", source="brief", reason="Audience preference")
        cursor = h.snapshot().sequence
        bad = h.observe("format", "challenge", source="review", reason="Updated brief")
        h.revise("format", "two pages", source="owner", reason="Signed revision",
                 expected_version=bad.after.version)
        h.retire("language", source="owner", reason="End of project", expected_version=1)
        self.assertEqual(h.context(), {"format": "two pages"})
        self.assertEqual(h.context(at=cursor), {"format": "one page", "language": "English"})
        self.assertEqual(h.context(at=bad.evidence.sequence), {"language": "English"})
        self.assertEqual(h.context(at=0), {})
        self.assertEqual(h.snapshot(at=initial.evidence.sequence).commitments, (initial.after,))
        with self.assertRaises(ValueError):
            h.snapshot(at=99)
        page = h.history(after=cursor, limit=2)
        self.assertEqual([c.evidence.operation for c in page], ["observe", "revise"])
        self.assertEqual(h.history(after=page[-1].evidence.sequence)[0].after.status, "retired")
        self.assertEqual(h.explain("language").retirement.reason, "End of project")

    def test_past_explanation_keeps_only_evidence_available_at_that_cursor(self):
        h = self.identity
        h.commit("format", "brief", source="owner", reason="Original brief")
        h.observe("format", "support", source="review", reason="Confirmed")
        conflict = h.observe("format", "challenge", source="review", reason="Incorrect")
        h.revise("format", "long", source="owner", reason="Revised", expected_version=3)
        original_review = h.explain("format", at=2)
        self.assertEqual(original_review.commitment.status, "active")
        self.assertEqual(original_review.effective_evidence[0].reason, "Confirmed")
        challenged = h.explain("format", at=conflict.evidence.sequence)
        self.assertEqual(challenged.effective_evidence, (conflict.evidence,))
        self.assertEqual(challenged.declaration.value, "brief")
        self.assertEqual(h.explain("format").effective_evidence, ())
        with self.assertRaises(UnknownCommitmentError):
            h.explain("format", at=0)
        with self.assertRaises(ValueError):
            h.explain("format", at=5)

    def test_retry_receipt_survives_revision_and_detects_reused_event_ids(self):
        h = self.identity
        args = dict(source="brief", reason="Initial request", event_id="req-42")
        receipt = h.commit("format", "short", **args)
        h.revise("format", "long", expected_version=1, source="user", reason="Updated")
        self.assertEqual(h.commit("format", "short", **args), receipt)
        with self.assertRaises(EventConflictError):
            h.commit("format", "long", **args)
        with self.assertRaises(CommitmentExistsError):
            h.commit("format", "long", source="other", reason="Attempted to overwrite")
        with self.assertRaises(VersionConflictError):
            h.observe("format", "challenge", source="editor", reason="Old review", expected_version=1)
        self.assertEqual(h.snapshot().sequence, 2)
        self.assertEqual(h.context(), {"format": "long"})

    def test_caller_scopes_and_namespaced_ids(self):
        with Identity(self.path, "another") as other:
            for handle, value in ((self.identity, "English"), (other, "isiXhosa")):
                handle.commit("language", value, source="brief", reason="Reader",
                              event_id="same-event-id")
            self.assertEqual(self.identity.context(), {"language": "English"})
            self.assertEqual(other.context(), {"language": "isiXhosa"})
            self.assertEqual(len(other.history()), 1)
            self.assertEqual(other.snapshot().identity_id, "another")

    def test_explicit_retirement_rejects_votes_until_revised(self):
        h = self.identity
        h.commit("format", "brief", source="owner", reason="Initial")
        change = h.retire("format", source="owner", reason="Withdrawn", expected_version=1)
        with self.assertRaises(InvalidTransitionError):
            h.observe("format", "support", source="review", reason="Still useful")
        h.revise("format", "brief", source="owner", reason="Restored for phase two",
                 expected_version=change.after.version)
        current = h.explain("format")
        self.assertIsNone(current.retirement)
        self.assertEqual(current.declaration.reason, "Restored for phase two")
        self.assertEqual(h.context(), {"format": "brief"})
        self.assertEqual(len(h.history("format")), 3)

    def test_invalid_input_preserves_state_and_cursor(self):
        h = self.identity
        h.commit("format", "short", source="brief", reason="Initial")
        for kw in ({"after": True}, {"after": 2**63}, {"limit": 0}, {"limit": 1001}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                h.history(**kw)
        for attr in ("source", "reason", "event_id"):
            kw = dict(source="owner", reason="Clarified", event_id="q")
            kw[attr] = " "
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                h.observe("format", "support", **kw)
        with self.assertRaises(ValueError):
            h.observe("format", "blank", source="owner", reason="Invalid")
        with self.assertRaises(UnknownCommitmentError):
            h.explain("missing")
        with self.assertRaises(UnknownCommitmentError):
            h.revise("missing", "test", source="owner", reason="Missing", expected_version=1)
        self.assertEqual(h.snapshot().sequence, 1)


if __name__ == "__main__":
    unittest.main()

from dataclasses import FrozenInstanceError
import unittest

from rid_identity._policy import transition
from rid_identity._types import (
    Change, CommitmentExistsError, Explanation, InvalidTransitionError, UnknownCommitmentError,
)


class CommitmentPolicyTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        self.state = None

    def apply(self, op, source, reason, *, signal=None, value=None):
        sequence = len(self.rows) + 1
        command = {
            "op": op,
            "key": "output",
            "value": value,
            "source": source,
            "reason": reason,
            "signal": signal,
            "expected_version": None,
            "event_id": f"e{sequence}",
        }
        next_state = transition(self.state, command)
        self.rows.append({
            "sequence": sequence, "command": command, "before": self.state, "after": next_state
        })
        self.state = next_state
        return next_state["status"]

    def declare(self):
        return self.apply("commit", "owner", "initial brief", value="markdown")

    def observe(self, source, signal, reason="observation"):
        return self.apply("observe", source, reason, signal=signal)

    def test_distinct_sources_and_recovery(self):
        self.assertEqual(self.declare(), "active")
        self.assertEqual(self.observe("editor", "challenge"), "contested")
        self.assertEqual(self.observe("editor", "challenge"), "contested")
        self.assertEqual(self.observe("reviewer", "challenge"), "suspended")
        self.assertEqual(self.observe("editor", "support"), "contested")
        self.assertEqual(self.observe("owner", "support"), "active")
        self.assertEqual(self.state["value"], "markdown")
        self.assertEqual(self.state["version"], 6)
        self.assertEqual(self.rows[1]["after"]["votes"]["editor"]["event_id"], "e2")

    def test_tie_remains_contested_even_with_two_challenges(self):
        self.declare()
        for source in ("editor", "reviewer"):
            self.observe(source, "support")
        self.assertEqual(self.observe("legal", "challenge"), "active")
        self.assertEqual(self.observe("owner", "challenge"), "contested")

    def test_requires_explicit_declaration_or_revision(self):
        with self.assertRaises(UnknownCommitmentError):
            self.observe("editor", "support")
        with self.assertRaises(UnknownCommitmentError):
            self.apply("revise", "owner", "revised brief", value="text")
        with self.assertRaises(UnknownCommitmentError):
            self.apply("retire", "owner", "finished")
        self.declare()
        with self.assertRaises(CommitmentExistsError):
            self.apply("commit", "owner", "replacement", value="text")
        with self.assertRaises(ValueError):
            self.observe("owner", "unclear")

    def test_revision_starts_new_votes_and_preserves_prior_snapshots(self):
        self.declare()
        self.observe("editor", "challenge")
        self.observe("reviewer", "challenge")
        self.apply("revise", "owner", "new brief", value="plain text")
        self.assertEqual(self.state["version"], 4)
        self.assertEqual(self.state["votes"], {})
        self.assertEqual(self.state["status"], "active")
        self.assertEqual(self.rows[2]["after"]["status"], "suspended")
        why = Explanation.from_results(self.state, self.rows)
        self.assertEqual(why.declaration.reason, "new brief")
        self.assertEqual(why.effective_evidence, ())
        self.assertIsNone(why.retirement)

    def test_explanation_retains_only_effective_evidence_in_sequence_order(self):
        self.declare()
        self.observe("editor", "support", "old instruction")
        self.observe("owner", "challenge", "new request")
        self.observe("editor", "challenge", "revised instruction")
        why = Explanation.from_results(self.state, reversed(self.rows))
        self.assertEqual(why.declaration.event_id, "e1")
        self.assertEqual(why.commitment.status, "suspended")
        self.assertEqual([e.reason for e in why.effective_evidence],
                         ["new request", "revised instruction"])
        self.assertIsNone(why.retirement)

    def test_retirement_and_explicit_reactivation(self):
        self.declare()
        self.observe("editor", "challenge")
        self.apply("retire", "owner", "work completed")
        why = Explanation.from_results(self.state, self.rows)
        self.assertEqual(why.commitment.status, "retired")
        self.assertEqual(why.declaration.value, "markdown")
        self.assertEqual(why.retirement.reason, "work completed")
        self.assertEqual(len(why.effective_evidence), 1)
        with self.assertRaises(InvalidTransitionError):
            self.observe("editor", "support")
        with self.assertRaises(InvalidTransitionError):
            self.apply("retire", "owner", "again")
        self.apply("revise", "owner", "work resumed", value="markdown")
        self.assertEqual(self.state["version"], 4)
        self.assertEqual(self.state["status"], "active")
        why = Explanation.from_results(self.state, self.rows)
        self.assertIsNone(why.retirement)
        self.assertEqual(why.effective_evidence, ())

    def test_change_records_are_immutable_snapshots(self):
        self.declare()
        change = Change.from_result(self.rows[-1])
        self.assertIsNone(change.before)
        self.assertEqual(change.after.version, 1)
        self.assertEqual(change.evidence.source, "owner")
        self.observe("reviewer", "challenge")
        updated = Change.from_result(self.rows[-1])
        self.assertEqual(updated.before, change.after)
        self.assertEqual(updated.after.version, 2)
        with self.assertRaises(FrozenInstanceError):
            updated.after.status = "active"

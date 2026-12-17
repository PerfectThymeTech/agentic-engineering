import unittest
from dataclasses import replace

from tooling.ci import execution_policy as policy


SCOPE = policy.ApprovalScope("owner/repo", 7, "007-example", "maintainer", "baseline")
WRITER = policy.Writer("copilot/example", "run-1", "agent")
READY = policy.Execution(SCOPE, SCOPE, WRITER, WRITER, hold=False, questions_open=False,
                         gap_passes=0, triage_busy=False, validated=True, dependencies_ready=True,
                         work_remaining=True, converged=False)
RELAY = policy.Handoff(enabled=True, eligible_branch=True, active_session=False,
                       manual_takeover=False, duplicate=False, progress="verified")


class ExecutionTest(unittest.TestCase):
    def test_one_primary_reason_and_actor_for_both_decisions(self):
        state = replace(READY, hold=True, approval=None, questions_open=True, gap_passes=5,
                        triage_busy=True, owner=None, validated=False, dependencies_ready=False,
                        work_remaining=False, publish="reconcile")
        for changes, reason, actor in [
            ({}, "human hold", "human"),
            ({"hold": False}, "approval missing or scope changed", "human"),
            ({"approval": SCOPE}, "open questions", "human"),
            ({"questions_open": False}, "convergence limit reached", "human"),
            ({"gap_passes": 4}, "review triage has priority", "triage"),
            ({"triage_busy": False}, "writer not verified", "human"),
            ({"owner": WRITER}, "publication unconfirmed", "agent"),
            ({"publish": "none"}, "validation failed", "human"),
            ({"validated": True}, "dependency blocked", "human"),
            ({"dependencies_ready": True}, "no eligible work", "human"),
        ]:
            state = replace(state, **changes)
            for handoff in (None, RELAY):
                with self.subTest(reason=reason, handoff=handoff):
                    decision = policy.decide(state, handoff=handoff)
                    self.assertEqual((decision.reason, decision.actor), (reason, actor))
                    self.assertFalse(decision.can_work or decision.can_relay)

    def test_missing_or_changed_approval_and_writer_never_authorize(self):
        for field in vars(SCOPE):
            changed = replace(SCOPE, **{field: 8 if field == "pr" else "other"})
            self.assertEqual(policy.decide(replace(READY, scope=changed)).next, "human")
        for field in vars(WRITER):
            changed = replace(WRITER, **{field: "other"})
            for handoff in (None, RELAY):
                denied = policy.decide(replace(READY, writer=changed, publish="due"), handoff=handoff)
                self.assertEqual(denied.publish, "none")
                self.assertFalse(denied.can_work or denied.can_relay)
        for changes in (dict(scope=None, approval=None), dict(writer=None, owner=None),
                        dict(gap_passes=-1), dict(gap_passes=None), dict(gap_passes=6)):
            self.assertEqual(policy.decide(replace(READY, **changes)).next, "human")

    def test_flush_is_not_a_pause_or_permission(self):
        due = policy.decide(replace(READY, publish="due"))
        self.assertEqual((due.publish, due.next), ("due", "work"))
        self.assertFalse(due.can_work)
        self.assertTrue(policy.decide(READY).can_work)
        for publish in ("due", "none"):
            held = policy.decide(replace(READY, hold=True, publish=publish))
            self.assertEqual(held.next, "human")
            self.assertFalse(held.can_work)
        self.assertFalse(policy.decide(replace(READY, publish="due"), handoff=RELAY).can_relay)

    def test_only_verified_convergence_completes(self):
        done = replace(READY, work_remaining=False, converged=True)
        self.assertEqual(policy.decide(done).next, "complete")
        self.assertFalse(policy.decide(done, handoff=RELAY).can_relay)
        self.assertEqual(policy.decide(replace(done, validated=False)).next, "human")
        self.assertEqual(policy.decide(replace(done, converged=False)).next, "human")

    def test_handoff_needs_independent_eligibility_and_progress_even_on_first_restart(self):
        self.assertTrue(policy.decide(READY, handoff=RELAY).can_relay)
        for changes in (dict(enabled=False), dict(eligible_branch=False), dict(active_session=True),
                        dict(manual_takeover=True), dict(duplicate=True), dict(progress="unknown"),
                        dict(progress="stall"), dict(progress="oscillation")):
            with self.subTest(changes=changes):
                decision = policy.decide(READY, handoff=replace(RELAY, **changes))
                self.assertFalse(decision.can_relay or decision.can_work)
                self.assertTrue(decision.reason)
                self.assertTrue(decision.actor)

    def test_superseded_handoff_cannot_write_even_with_a_higher_priority_stop(self):
        for field in ("manual_takeover", "active_session", "duplicate"):
            handoff = replace(RELAY, **{field: True})
            for hold in (False, True):
                decision = policy.decide(replace(READY, hold=hold, publish="due"), handoff=handoff)
                self.assertEqual(decision.publish, "none")
                self.assertEqual(decision.actor, "human" if hold else "current writer")

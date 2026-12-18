import unittest
from dataclasses import replace

from tooling.tests import execution_policy as policy


SCOPE = policy.ApprovalScope("owner/repo", 7, "007-example", "maintainer", "baseline", "approval-1")
WRITER = policy.Writer("copilot/example", "run-1", "agent")
HISTORY = policy.Usage(SCOPE, requests=(), runs=(("run-1", None),), verified=True)


def resource(unit, needed, maximum):
    return policy.Resource(unit, needed, bound=policy.Bound(SCOPE, unit, maximum, 2 * maximum),
                           spent=policy.Reading(unit, 0, 100, "run-1", trusted=True, scope=SCOPE),
                           remaining=policy.Reading(unit, 2 * maximum, 100, "run-1", trusted=True, scope=SCOPE))


CAPACITY = policy.Capacity(HISTORY, now=100, max_age=10, reserve_seconds=20,
                           time=resource("seconds", 80, 100), context=resource("tokens", 30, 30),
                           cost=resource("units", 5, 5))
READY = policy.Execution(SCOPE, SCOPE, WRITER, WRITER, hold=False, questions_open=False,
                         gap_passes=0, triage_busy=False, validated=True, dependencies_ready=True,
                         work_remaining=True, converged=False, capacity=CAPACITY)
RELAY = policy.Handoff(enabled=True, eligible_branch=True, active_session=False,
                       manual_takeover=False, duplicate=False, progress="verified")


class ProgressTest(unittest.TestCase):
    def setUp(self):
        self.initial = policy.Revision("a" * 40, "", ("T001",), ())
        self.check = policy.Check("T001", "verify", "ordered output", "in order", "pass")
        self.done = policy.Revision("b" * 40, self.initial.sha, ("T001",), ("T001",),
                                    (self.check,), "feat(x): order output (T001) Refs #7", True)

    def progress(self, *steps, start="a", consumed="a", approval="a"):
        return policy.progress((self.initial, *steps), "7", approval * 40, start * 40, consumed * 40)

    def test_checks_both_baselines_and_requires_continuous_history(self):
        self.assertEqual(self.progress(self.done), "verified")
        for field in ("start", "consumed"):
            self.assertEqual(self.progress(self.done, **{field: "b"}), "stall")
            self.assertEqual(self.progress(self.done, **{field: "c"}), "unknown")
        self.assertEqual(self.progress(self.done, approval="b"), "unknown")
        self.assertEqual(self.progress(replace(self.done, parent="0" * 40)), "unknown")
        self.assertEqual(self.progress(self.done, self.done), "unknown")
        self.assertEqual(self.progress(replace(self.done, tasks=(None,))), "unknown")
        self.assertEqual(self.progress(replace(self.done, checks=(None,))), "unknown")

    def test_checkbox_ledger_and_malformed_or_unrelated_checks_do_not_count(self):
        for changes in (dict(checks=()), dict(substantive=False), dict(checked=()),
                        dict(subject="feat(x): change T001 Refs #70"), dict(subject="T001 Refs #7"),
                        dict(checks=(self.check, self.check)), dict(checks=(replace(self.check, check=""),)),
                        dict(checks=(replace(self.check, result="failed"),)),
                        dict(checks=(replace(self.check, observed="x" * 4097),))):
            with self.subTest(changes=changes):
                self.assertNotEqual(self.progress(replace(self.done, **changes)), "verified")
        ledger = replace(self.done, sha="c" * 40, parent=self.done.sha, checks=(), substantive=False)
        self.assertEqual(self.progress(self.done, ledger, start="b"), "stall")
        reopened = replace(ledger, checked=())
        again = replace(self.done, sha="d" * 40, parent=reopened.sha)
        self.assertEqual(self.progress(self.done, reopened, again, start="c"), "oscillation")

    def test_gap_key_ignores_renames_and_credits_only_new_in_scope_failures(self):
        failure = policy.Check("T002", "verify", "ordered output", "missing item", "fail", "FR-001")
        gap = replace(self.done, tasks=("T001", "T002"), checked=(), checks=(failure,), substantive=False)
        self.assertEqual(self.progress(gap), "verified")
        for check in (replace(failure, source=""), replace(failure, task="T001"), replace(failure, observed="")):
            self.assertNotEqual(self.progress(replace(gap, checks=(check,))), "verified")
        renamed = replace(failure, task="T003", check="new name", observed=" Missing   Item ")
        next_gap = replace(gap, sha="c" * 40, parent=gap.sha, tasks=gap.tasks + ("T003",), checks=(renamed,))
        self.assertEqual(self.progress(gap, next_gap, start="b"), "stall")
        distinct = replace(next_gap, checks=(replace(renamed, observed="extra item"),))
        self.assertEqual(self.progress(gap, distinct, start="b"), "verified")
        closed = replace(gap, sha="c" * 40, parent=gap.sha, checks=(replace(failure, result="pass"),))
        self.assertEqual(self.progress(gap, closed, start="b"), "verified")
        self.assertEqual(self.progress(gap, closed), "oscillation")
        repeat = replace(next_gap, sha="d" * 40, parent=closed.sha)
        self.assertEqual(self.progress(gap, closed, repeat, start="c"), "oscillation")
        reclosed = replace(closed, sha="e" * 40, parent=repeat.sha, tasks=repeat.tasks)
        self.assertEqual(self.progress(gap, closed, repeat, reclosed, start="d"), "oscillation")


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
        self.assertTrue(policy.decide(READY, handoff=RELAY).model_eligible)
        for changes in (dict(enabled=False), dict(eligible_branch=False), dict(active_session=True),
                        dict(manual_takeover=True), dict(duplicate=True), dict(progress="unknown"),
                        dict(progress="stall"), dict(progress="oscillation")):
            with self.subTest(changes=changes):
                decision = policy.decide(READY, handoff=replace(RELAY, **changes))
                self.assertFalse(decision.can_relay or decision.can_work or decision.model_eligible)
                self.assertTrue(decision.reason)
                self.assertTrue(decision.actor)

    def test_superseded_handoff_cannot_write_even_with_a_higher_priority_stop(self):
        for field in ("manual_takeover", "active_session", "duplicate"):
            handoff = replace(RELAY, **{field: True})
            for hold in (False, True):
                decision = policy.decide(replace(READY, hold=hold, publish="due"), handoff=handoff)
                self.assertEqual(decision.publish, "none")
                self.assertEqual(decision.actor, "human" if hold else "current writer")


class BatchTest(unittest.TestCase):
    def test_clock_starts_with_first_commit_and_does_not_slide(self):
        empty = policy.Batch()
        self.assertEqual(empty.publication(720, duration=1200), "none")
        first = empty.append("a", 720)
        second = first.append("b", 1260)
        self.assertEqual((second.start, second.commits), (720, ("a", "b")))
        self.assertEqual(second.publication(1260, duration=59), "none")
        for duration in (60, 120, None, -1, True):
            self.assertEqual(second.publication(1260, duration=duration), "due")
        self.assertEqual(second.publication(1319), "none")
        self.assertEqual(second.publication(1320), "due")
        self.assertEqual(second.publication(1321), "due")

    def test_third_commit_and_coincident_events_require_one_flush(self):
        batch = policy.Batch().append("a", 0).append("b", 1).append("c", 2)
        self.assertEqual(batch.publication(2), "due")
        self.assertEqual(batch.publication(600, events=("phase", "completion", "reserve")), "due")
        with self.assertRaises(ValueError):
            batch.append("d", 3)
        with self.assertRaises(ValueError):
            policy.Batch().append("a", 0).append("a", 1)

    def test_early_events_never_push_empty_batches(self):
        empty = policy.Batch()
        pending = empty.append("a", 10)
        for event in ("phase", "evidence", "human", "risk", "handoff", "reserve", "completion", "shared-state"):
            with self.subTest(event=event):
                self.assertEqual(empty.publication(11, events=(event,)), "none")
                self.assertEqual(pending.publication(11, events=(event,)), "due")
        for event in ("local-dependency", "test"):
            self.assertEqual(pending.publication(11, events=(event,)), "none")
            self.assertEqual(pending.publication(610, events=(event,)), "due")
        self.assertFalse(policy.decide(replace(READY, validated=False)).can_work)

    def test_unreliable_timing_or_tracking_requires_immediate_publication(self):
        pending = policy.Batch().append("a", 10)
        for now in (9, None, True, float("nan")):
            self.assertEqual(pending.publication(now), "due")
        self.assertEqual(pending.publication(10, reliable=False), "due")
        self.assertEqual(policy.Batch().append("a", None).append("b", 11).publication(11), "due")

    def test_failed_or_unknown_publication_freezes_the_batch(self):
        for outcome in ("failed", "unknown"):
            batch = replace(policy.Batch().append("a", 10), outcome=outcome)
            self.assertEqual(batch.publication(610, events=("handoff",)), "reconcile")
            with self.assertRaises(ValueError):
                batch.append("b", 11)


class CapacityTest(unittest.TestCase):
    def test_fallback_requires_fresh_usage_and_independent_remaining_allowance(self):
        item = CAPACITY.context
        for restart in (False, True):
            def blocked(**changes):
                capacity = replace(CAPACITY, context=replace(item, **changes))
                return capacity.blocker(SCOPE, WRITER, restart=restart)

            with self.subTest(restart=restart):
                self.assertIn("usage unverified", blocked(spent=None))
                self.assertIn("allowance unverified", blocked(remaining=None))
                for change in (dict(session="another"), dict(unit="credits"), dict(trusted=False),
                               dict(scope=replace(SCOPE, pr=9)), dict(value=True)):
                    self.assertIn("allowance unverified", blocked(remaining=replace(item.remaining, **change)))
                self.assertIn("stale", blocked(remaining=replace(item.remaining, observed_at=89)))
                self.assertIn("stale", blocked(spent=replace(item.spent, observed_at=89)))
                exact = item.bound.per_session * (1 + int(restart))
                self.assertEqual(blocked(remaining=replace(item.remaining, value=exact)), "")
                self.assertIn("insufficient", blocked(remaining=replace(item.remaining, value=exact - 1)))

    def test_live_unknown_stale_untrusted_and_exhausted_are_distinct(self):
        item = CAPACITY.cost
        for live, reason in ((replace(item.spent, value=5, trusted=False), "unverified"),
                             (replace(item.spent, value=5, observed_at=89), "stale"),
                             (replace(item.spent, value=0), "exhausted"),
                             (replace(item.spent, value=4), "insufficient")):
            state = replace(READY, capacity=replace(CAPACITY, cost=replace(item, live=live)))
            self.assertIn(reason, policy.decide(state).reason)
        partial = replace(READY, capacity=replace(CAPACITY, context=None))
        self.assertIn("context", policy.decide(partial).reason)
        self.assertEqual(policy.decide(replace(partial, publish="due")).publish, "due")

    def test_even_productive_rechecks_never_request_a_restart(self):
        for count in (0, 8, 15, 16):
            requests = tuple(str(n) for n in range(count))
            usage = replace(HISTORY, requests=requests)
            resources = {}
            for name in ("time", "context", "cost"):
                item = getattr(CAPACITY, name)
                resources[name] = replace(item, live=replace(item.spent, session=None, value=200))
            state = replace(READY, capacity=replace(CAPACITY, usage=usage, **resources))
            before = usage.consumed()
            for _ in range(3):  # Wait eligibility, completion and a returning waiter.
                decision = policy.decide(state, handoff=RELAY)
                self.assertEqual((decision.publish, decision.next, decision.actor), ("none", "human", "human"))
                self.assertFalse(decision.can_relay or decision.can_work)
                self.assertEqual(decision.model_eligible, count < 16)
                self.assertIn("#228" if count < 16 else "limit", decision.reason)
                self.assertEqual(usage.consumed(), before)

    def test_exact_coverage_and_reserve_for_each_resource(self):
        self.assertTrue(policy.decide(READY).can_work)
        self.assertTrue(policy.decide(READY, handoff=RELAY).model_eligible)
        for name in ("time", "context", "cost"):
            item = getattr(CAPACITY, name)
            bound = item.bound
            for change in (None, replace(bound, total=bound.total - 1),
                           replace(bound, scope=replace(SCOPE, revision="different")),
                           replace(bound, unit="wrong"), replace(bound, per_session=0)):
                with self.subTest(name=name, bound=change):
                    capacity = replace(CAPACITY, **{name: replace(item, bound=change)})
                    decision = policy.decide(replace(READY, capacity=capacity), handoff=RELAY)
                    self.assertFalse(decision.model_eligible)
                    self.assertIn(name, decision.reason)
            for spent in (None, replace(item.spent, value=1), replace(item.spent, observed_at=89),
                          replace(item.spent, session="other"), replace(item.spent, trusted=False)):
                with self.subTest(name=name, spent=spent):
                    capacity = replace(CAPACITY, **{name: replace(item, spent=spent)})
                    self.assertFalse(policy.decide(replace(READY, capacity=capacity)).can_work)

    def test_live_readings_are_session_scoped_and_never_replaced_by_fallback(self):
        live = policy.Reading("seconds", 100, 100, "run-1", trusted=True, scope=SCOPE)
        for session, handoff in (("run-1", None), (None, RELAY)):
            reading = replace(live, session=session)
            time = replace(CAPACITY.time, live=reading, bound=None, spent=None)
            decision = policy.decide(replace(READY, capacity=replace(CAPACITY, time=time)), handoff=handoff)
            self.assertTrue(decision.can_work if handoff is None else decision.model_eligible)
            for change in (dict(value=0), dict(value=99), dict(unit="minutes"), dict(trusted=False),
                           dict(session="run-1" if handoff else None), dict(observed_at=101),
                           dict(observed_at=89), dict(observed_at=True), dict(scope=replace(SCOPE, pr=8))):
                with self.subTest(change=change, session=session):
                    time = replace(CAPACITY.time, live=replace(reading, **change))
                    state = replace(READY, capacity=replace(CAPACITY, time=time))
                    denied = policy.decide(state, handoff=handoff)
                    self.assertEqual(denied.next, "human")
                    self.assertFalse(denied.model_eligible)

    def test_current_session_time_readings_age_until_the_decision(self):
        aged = policy.Reading("seconds", 100, 90, "run-1", trusted=True, scope=SCOPE)
        live = replace(CAPACITY.time, live=aged, bound=None, spent=None)
        state = replace(READY, capacity=replace(CAPACITY, time=live))
        self.assertEqual(state.capacity.blocker(SCOPE, WRITER, restart=False), "time capacity insufficient")
        fresh = replace(live, live=replace(aged, value=110))
        self.assertTrue(policy.decide(replace(READY, capacity=replace(CAPACITY, time=fresh))).can_work)
        time = CAPACITY.time
        for field, value in (("spent", 0), ("remaining", 100)):
            with self.subTest(field=field):
                reading = replace(getattr(time, field), value=value, observed_at=95)
                capacity = replace(CAPACITY, time=replace(time, **{field: reading}))
                self.assertEqual(capacity.blocker(SCOPE, WRITER, restart=False), "time capacity insufficient")
        tokens = replace(CAPACITY.context.spent, value=30, observed_at=90)
        context = replace(CAPACITY.context, live=tokens)
        self.assertEqual(replace(CAPACITY, context=context).blocker(SCOPE, WRITER, restart=False), "")

    def test_unknown_or_invalid_inputs_block_before_no_eligible_work(self):
        for value in (-1, True, None, "5", float("nan"), float("inf")):
            for capacity in (None, replace(CAPACITY, reserve_seconds=value), replace(CAPACITY, now=value),
                             replace(CAPACITY, max_age=value), replace(CAPACITY, cost=None),
                             replace(CAPACITY, cost=replace(CAPACITY.cost, needed=value)),
                             replace(CAPACITY, cost=replace(CAPACITY.cost, bound=replace(
                                 CAPACITY.cost.bound, total=value)))):
                with self.subTest(capacity=capacity):
                    state = replace(READY, capacity=capacity, work_remaining=False)
                    self.assertIn("capacity", policy.decide(state).reason)
                    self.assertEqual(policy.decide(replace(state, validated=False)).reason, "validation failed")

    def test_outstanding_and_matched_requests_reserve_once_and_manual_runs_cost_a_session(self):
        pending = replace(HISTORY, requests=("relay-1",))
        matched = replace(pending, runs=HISTORY.runs + (("run-2", "relay-1"),))
        repeated = replace(matched, runs=matched.runs * 2, requests=matched.requests * 2)
        manual = replace(matched, runs=matched.runs + (("manual", None),))
        for usage, sessions in ((pending, 2), (matched, 2), (repeated, 2), (manual, 3)):
            with self.subTest(usage=usage):
                self.assertEqual(usage.consumed(), (1, sessions))
                state = replace(READY, capacity=replace(CAPACITY, usage=usage))
                self.assertFalse(policy.decide(state, handoff=RELAY).model_eligible)
                self.assertEqual(policy.decide(state).can_work, sessions <= 2)

    def test_outstanding_request_uses_one_full_session_of_verified_balance(self):
        pending = replace(HISTORY, requests=("relay-1", "relay-1"))
        matched = replace(pending, runs=HISTORY.runs + (("run-2", "relay-1"),))
        for usage, sessions in ((pending, 3), (matched, 2)):
            resources = {}
            for name in ("time", "context", "cost"):
                item = getattr(CAPACITY, name)
                maximum = item.bound.per_session
                resources[name] = replace(item, bound=replace(item.bound, total=3 * maximum),
                                          remaining=replace(item.remaining, value=sessions * maximum))
            capacity = replace(CAPACITY, usage=usage, **resources)
            self.assertEqual(capacity.blocker(SCOPE, WRITER, restart=True), "")
            balance = capacity.cost.remaining
            short = replace(capacity, cost=replace(capacity.cost, remaining=replace(balance, value=balance.value - 1)))
            self.assertEqual(short.blocker(SCOPE, WRITER, restart=True), "cost capacity allowance insufficient")

    def test_invalid_or_incomplete_usage_fails_closed(self):
        for usage in (None, replace(HISTORY, verified=False), replace(HISTORY, scope=replace(SCOPE, pr=8)),
                      replace(HISTORY, requests=None), replace(HISTORY, runs=(("run-1",),)),
                      replace(HISTORY, runs=(("run-1", []),)), replace(HISTORY, runs=(("other", None),)),
                      replace(HISTORY, runs=()), replace(HISTORY, requests=("",)),
                      replace(HISTORY, runs=(("run-1", "missing"),)),
                      replace(HISTORY, requests=("r",), runs=(("run-1", "r"), ("run-2", "r"))),
                      replace(HISTORY, requests=("r",), runs=(("run-1", None), ("run-1", "r")))):
            with self.subTest(usage=usage):
                state = replace(READY, capacity=replace(CAPACITY, usage=usage))
                self.assertFalse(policy.decide(state).can_work)
                self.assertFalse(policy.decide(state, handoff=RELAY).model_eligible)

    def test_live_reading_cannot_extend_an_existing_reservation(self):
        cost = CAPACITY.cost
        live = replace(cost.spent, value=100)
        for spent in (None, replace(cost.spent, value=1)):
            current = replace(cost, live=live, spent=spent, reserved=True)
            state = replace(READY, capacity=replace(CAPACITY, cost=current))
            self.assertFalse(policy.decide(state).can_work)
        self.assertTrue(policy.decide(replace(READY, capacity=replace(
            CAPACITY, cost=replace(cost, live=live, reserved=True)))).can_work)

    def test_new_approval_needs_its_own_history_and_allowances(self):
        approval = replace(SCOPE, revision="approval-2")
        state = replace(READY, scope=approval, approval=approval)
        self.assertFalse(policy.decide(state, handoff=RELAY).model_eligible)
        capacity = replace(CAPACITY, usage=replace(HISTORY, scope=approval))
        self.assertFalse(policy.decide(replace(state, capacity=capacity), handoff=RELAY).model_eligible)
        for name in ("time", "context", "cost"):
            item = getattr(capacity, name)
            capacity = replace(capacity, **{name: replace(item, bound=replace(item.bound, scope=approval),
                                                         spent=replace(item.spent, scope=approval),
                                                         remaining=replace(item.remaining, scope=approval))})
        self.assertTrue(policy.decide(replace(state, capacity=capacity), handoff=RELAY).model_eligible)

    def test_automatic_cap_is_per_approval_not_per_session(self):
        def funded(item):
            return replace(item, bound=replace(item.bound, total=item.bound.per_session * 30),
                           spent=replace(item.spent, session="manual"),
                           remaining=replace(item.remaining, session="manual"))

        manual = replace(WRITER, session="manual")
        for count in (8, 15, 16, 17):
            requests = tuple(f"request-{i}" for i in range(count))
            matched = tuple((f"automatic-{i}", request) for i, request in enumerate(requests))
            usage = replace(HISTORY, requests=requests, runs=HISTORY.runs + matched + (("manual", None),))
            capacity = replace(CAPACITY, usage=usage, time=funded(CAPACITY.time),
                               context=funded(CAPACITY.context), cost=funded(CAPACITY.cost))
            state = replace(READY, owner=manual, writer=manual, capacity=capacity)
            self.assertEqual(usage.consumed(), (count, count + 2))
            self.assertEqual(policy.decide(state, handoff=RELAY).model_eligible, count < 16)
            self.assertTrue(policy.decide(state).can_work)

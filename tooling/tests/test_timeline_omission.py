import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import timeline_omission as tom  # noqa: E402

HOSTILE = "ghp_SECRET octocat MDQ6VXNlcjE= https://example.test/x\nclassification=agreement"
BOT = {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"}


def rest_event(node="LE_a", when="2026-01-01T00:00:01Z", label="sdd:review-triage", actor=BOT,
               event="labeled"):
    return {"node_id": node, "event": event, "actor": actor, "label": {"name": label},
            "created_at": when}


def graphql_node(node="LE_a", when="2026-01-01T00:00:01Z", label="sdd:review-triage",
                 actor=None, typename="LabeledEvent"):
    actor = {"__typename": "Bot", "databaseId": 41898282} if actor is None else actor
    return {"__typename": typename, "id": node, "actor": actor, "label": {"name": label},
            "createdAt": when}


def start(node="LE_a", when="2026-01-01T00:00:01Z", actor_id=41898282, actor_type="Bot"):
    return tom.ReviewStart(tom.REPOSITORY, tom.PULL_REQUEST, node, actor_id, actor_type,
                           "labeled", tom.LOCK_LABEL, when)


class ConstantsTest(unittest.TestCase):
    def test_target_constants(self):
        self.assertEqual(tom.REPOSITORY, "PerfectThymeTech/agentic-engineering")
        self.assertEqual(tom.PULL_REQUEST, 185)
        self.assertEqual(tom.LOCK_LABEL, "sdd:review-triage")
        self.assertEqual(tom.WORKFLOW, ".github/workflows/timeline-omission-check.yml")

    def test_stop_reasons_are_the_fixed_list_from_the_contract(self):
        self.assertEqual(tom.STOP_REASONS, (
            "not_default_branch", "not_first_attempt", "wrong_repository",
            "authorization_missing", "authorization_mismatch", "source_unavailable",
            "incomplete_read", "repeated_page", "invalid_event", "untrusted_actor",
            "no_starts", "ambiguous_order", "head_changed", "passes_differ",
            "page_limit", "request_limit", "time_limit", "rate_reserve", "internal_error",
        ))
        contract = (ROOT / "specs/278-timeline-omission-check/contracts/output.md").read_text()
        for reason in tom.STOP_REASONS:
            with self.subTest(reason=reason):
                self.assertIn(f"| `{reason}` |", contract)


class NormalizeTest(unittest.TestCase):
    def assertStops(self, reason, make):
        with self.assertRaises(tom.Stop) as caught:
            make()
        self.assertEqual(caught.exception.reason, reason)

    def test_trusted_actor_constants(self):
        self.assertEqual((tom.TRUSTED_ACTOR_ID, tom.TRUSTED_ACTOR_TYPE), (41898282, "Bot"))

    def test_rest_and_graphql_starts_normalize_to_the_same_value(self):
        self.assertEqual(tom.rest_start(rest_event()), start())
        self.assertEqual(tom.graphql_start(graphql_node()), start())

    def test_other_events_and_labels_are_skipped(self):
        for event in (rest_event(event="unlabeled"), rest_event(event="commented"),
                      rest_event(label="sdd:feature"), rest_event(label=HOSTILE),
                      {"event": "cross-referenced", "actor": BOT}):
            with self.subTest(event=event):
                self.assertIsNone(tom.rest_start(event))
        for node in (graphql_node(typename="UnlabeledEvent"), graphql_node(label="bug"),
                     graphql_node(label=HOSTILE)):
            with self.subTest(node=node):
                self.assertIsNone(tom.graphql_start(node))

    def test_missing_or_malformed_rest_fields_stop(self):
        bad = [None, [], HOSTILE, {"event": None}, {"event": 7}]
        for key in ("node_id", "label", "created_at"):
            event = rest_event()
            del event[key]
            bad.append(event)
        for key, values in (("node_id", (None, "", 7, HOSTILE, "a" * 200)),
                            ("label", (None, "x", {}, {"name": None}, {"name": 7})),
                            ("created_at", (None, 7, "", HOSTILE, "2026-01-01 00:00:01",
                                            "2026-01-01T00:00:01.5Z", "2026-01-01T00:00:01+00:00",
                                            "2026-02-30T00:00:01Z")),
                            ("actor", ("x", 7, {"id": "41898282", "type": "Bot"},
                                       {"id": True, "type": "Bot"}, {"id": 41898282, "type": 7},
                                       {"type": "Bot"}, {"id": 41898282}))):
            for value in values:
                bad.append(dict(rest_event(), **{key: value}))
        for event in bad:
            with self.subTest(event=event):
                self.assertStops("invalid_event", lambda: tom.rest_start(event))

    def test_missing_or_malformed_graphql_fields_stop(self):
        bad = [None, [], HOSTILE, {"__typename": None}, {"__typename": 7}]
        for key in ("id", "label", "createdAt"):
            node = graphql_node()
            del node[key]
            bad.append(node)
        for key, values in (("id", (None, "", 7, HOSTILE)),
                            ("label", (None, "x", {}, {"name": None})),
                            ("createdAt", (None, 7, HOSTILE, "2026-01-01T00:00:01.000Z")),
                            ("actor", ("x", {}, {"__typename": 7},
                                       {"__typename": "Bot"}, {"__typename": "Bot", "databaseId": "1"},
                                       {"__typename": "Bot", "databaseId": False}))):
            for value in values:
                bad.append(dict(graphql_node(), **{key: value}))
        for node in bad:
            with self.subTest(node=node):
                self.assertStops("invalid_event", lambda: tom.graphql_start(node))

    def test_missing_or_other_actors_are_kept_for_validation(self):
        self.assertEqual(tom.rest_start(rest_event(actor=None)), start(actor_id=None, actor_type=None))
        user = {"login": "github-actions[bot]", "id": 1, "type": "User"}
        self.assertEqual(tom.rest_start(rest_event(actor=user)), start(actor_id=1, actor_type="User"))
        self.assertEqual(tom.graphql_start(graphql_node(actor={"__typename": "User"})),
                         start(actor_id=None, actor_type="User"))
        event = rest_event()
        del event["actor"]
        self.assertEqual(tom.rest_start(event), start(actor_id=None, actor_type=None))

    def test_a_start_from_another_target_stops(self):
        self.assertStops("invalid_event", lambda: tom.rest_start(rest_event(), repository="o/r"))
        self.assertStops("invalid_event", lambda: tom.graphql_start(graphql_node(), pull_request=186))


def observation(*names, **actors):
    return tuple(start(name, f"2026-01-01T00:00:{i:02d}Z", *actors.get(name, (41898282, "Bot")))
                 for i, name in enumerate(names, 1))


class ObservationTest(unittest.TestCase):
    def assertStops(self, reason, make):
        with self.assertRaises(tom.Stop) as caught:
            make()
        self.assertEqual(caught.exception.reason, reason)

    def test_a_valid_observation_is_returned_unchanged(self):
        obs = observation("A", "B", "C")
        self.assertEqual(tom.validate(obs), obs)

    def test_no_starts(self):
        self.assertStops("no_starts", lambda: tom.validate(()))

    def test_repeated_event_identity(self):
        obs = observation("A", "B") + (start("A", "2026-01-01T00:00:09Z"),)
        self.assertStops("repeated_page", lambda: tom.validate(obs))

    def test_untrusted_actors(self):
        for actor in ((41898283, "Bot"), (41898282, "User"), (None, None), (None, "User"),
                      (1, "Bot")):
            with self.subTest(actor=actor):
                obs = observation("A", "B", B=actor)
                self.assertStops("untrusted_actor", lambda: tom.validate(obs))

    def test_matching_login_with_another_id_is_untrusted(self):
        login = {"login": "github-actions[bot]", "id": 7, "type": "Bot"}
        obs = (tom.rest_start(rest_event(actor=login)),)
        self.assertStops("untrusted_actor", lambda: tom.validate(obs))

    def test_same_second_or_backwards_is_ambiguous(self):
        tie = (start("A", "2026-01-01T00:00:01Z"), start("B", "2026-01-01T00:00:01Z"))
        back = (start("A", "2026-01-01T00:00:02Z"), start("B", "2026-01-01T00:00:01Z"))
        for obs in (tie, back):
            with self.subTest(obs=obs):
                self.assertStops("ambiguous_order", lambda: tom.validate(obs))

    def test_other_values_are_invalid(self):
        for value in (None, [start()], (start(), None), (HOSTILE,)):
            with self.subTest(value=value):
                self.assertStops("invalid_event", lambda: tom.validate(value))


def letters(text, **changes):
    """Starts named by letter; each letter has its own fixed second in both sources."""
    return tuple(replace(start(name, f"2026-01-01T00:00:{ord(name) - 60:02d}Z"), **changes.get(name, {}))
                 for name in text.split())


class ClassifyTest(unittest.TestCase):
    def test_user_story_1_and_quickstart_rows(self):
        cases = (
            ("A C", "A B C", "classification=ordered-omission timeline=2 history=3 omission=internal"),
            ("A B", "A B C", "classification=ordered-omission timeline=2 history=3 omission=end"),
            ("A C", "A B C D", "classification=ordered-omission timeline=2 history=4 omission=both"),
            ("B C", "A B C", "classification=ordered-omission timeline=2 history=3 omission=internal"),
            ("A B C", "A B C", "classification=agreement timeline=3 history=3"),
            ("A D", "A B C", "classification=not-ordered-omission timeline=2 history=3"),
            ("A B C D", "A B C", "classification=not-ordered-omission timeline=4 history=3"),
            ("A B D", "A B C", "classification=not-ordered-omission timeline=3 history=3"),
            ("A B", "A C", "classification=not-ordered-omission timeline=2 history=2"),
        )
        for timeline, history, line in cases:
            with self.subTest(timeline=timeline, history=history):
                outcome = tom.compare(letters(timeline), letters(history))
                self.assertEqual(tom.render(outcome), line)

    def test_reordering_is_not_an_omission(self):
        reordered = tom.classify(letters("C A"), letters("A B C"))
        self.assertEqual(reordered, tom.Classified("not-ordered-omission", 2, 3))
        with self.assertRaises(tom.Stop) as caught:
            tom.compare(letters("C A"), letters("A B C"))
        self.assertEqual(caught.exception.reason, "ambiguous_order")
        early_c = letters("C A", C={"time": "2026-01-01T00:00:01Z"})
        self.assertEqual(tom.compare(early_c, letters("A B C")),
                         tom.Classified("not-ordered-omission", 2, 3))

    def test_a_property_that_differs_for_the_same_event_is_not_an_omission(self):
        for change in ({"time": "2026-01-01T00:00:59Z"}, {"label": "sdd:feature"},
                       {"action": "unlabeled"}, {"pull_request": 186},
                       {"repository": "PerfectThymeTech/other"}):
            with self.subTest(change=change):
                outcome = tom.classify(letters("A C", C=change), letters("A B C"))
                self.assertEqual(outcome, tom.Classified("not-ordered-omission", 2, 3))

    def test_the_same_event_with_another_actor_stops(self):
        for actor in ({"actor_id": 1}, {"actor_type": "User"}):
            with self.subTest(actor=actor), self.assertRaises(tom.Stop) as caught:
                tom.compare(letters("A C", C=actor), letters("A B C"))
            self.assertEqual(caught.exception.reason, "untrusted_actor")
        with self.assertRaises(tom.Stop) as caught:
            tom.compare(letters("A C"), letters("A B C", B={"actor_id": 1}))
        self.assertEqual(caught.exception.reason, "untrusted_actor")

    def test_compare_validates_both_sources(self):
        for timeline, history, reason in (((), letters("A"), "no_starts"),
                                          (letters("A"), (), "no_starts"),
                                          (letters("B A"), letters("A B"), "ambiguous_order")):
            with self.subTest(reason=reason), self.assertRaises(tom.Stop) as caught:
                tom.compare(timeline, history)
            self.assertEqual(caught.exception.reason, reason)

    def test_identical_passes_are_accepted(self):
        self.assertIsNone(tom.same_passes(letters("A B"), letters("A B")))

    def test_passes_that_differ_by_one_field_or_by_order_stop(self):
        for second in (letters("A B", B={"time": "2026-01-01T00:00:59Z"}),
                       letters("A B", A={"actor_id": 1}), letters("B A"), letters("A"),
                       letters("A B C"), list(letters("A B"))):
            with self.subTest(second=second), self.assertRaises(tom.Stop) as caught:
                tom.same_passes(letters("A B"), second)
            self.assertEqual(caught.exception.reason, "passes_differ")


class RenderTest(unittest.TestCase):
    def test_classified_lines(self):
        cases = (
            (tom.Classified("ordered-omission", 2, 3, "internal"),
             "classification=ordered-omission timeline=2 history=3 omission=internal"),
            (tom.Classified("ordered-omission", 2, 3, "end"),
             "classification=ordered-omission timeline=2 history=3 omission=end"),
            (tom.Classified("ordered-omission", 2, 4, "both"),
             "classification=ordered-omission timeline=2 history=4 omission=both"),
            (tom.Classified("agreement", 3, 3),
             "classification=agreement timeline=3 history=3"),
            (tom.Classified("not-ordered-omission", 2, 3),
             "classification=not-ordered-omission timeline=2 history=3"),
        )
        for outcome, line in cases:
            with self.subTest(line=line):
                self.assertEqual(tom.render(outcome), line)

    def test_every_stop_reason_renders_one_fixed_line(self):
        for reason in tom.STOP_REASONS:
            with self.subTest(reason=reason):
                self.assertEqual(tom.render(tom.Stopped(reason)), f"stopped={reason}")

    def test_invalid_outcomes_are_rejected(self):
        bad = (
            lambda: tom.Stopped(HOSTILE),
            lambda: tom.Stopped("repeated_event"),
            lambda: tom.Classified(HOSTILE, 1, 2),
            lambda: tom.Classified("agreement", 2, 3),
            lambda: tom.Classified("agreement", 3, 3, "end"),
            lambda: tom.Classified("ordered-omission", 3, 3, "end"),
            lambda: tom.Classified("ordered-omission", 2, 3),
            lambda: tom.Classified("ordered-omission", 2, 3, HOSTILE),
            lambda: tom.Classified("not-ordered-omission", 2, 3, "end"),
            lambda: tom.Classified("agreement", -1, -1),
            lambda: tom.Classified("agreement", 0, 0),
            lambda: tom.Classified("agreement", True, True),
            lambda: tom.Classified("agreement", "3", "3"),
        )
        for make in bad:
            with self.subTest(make=make), self.assertRaises(ValueError):
                make()

    def test_render_rejects_anything_else(self):
        for value in (None, HOSTILE, object()):
            with self.subTest(value=value), self.assertRaises(ValueError):
                tom.render(value)


class MainTest(unittest.TestCase):
    def run_main(self, runner, summary=None):
        out, err = io.StringIO(), io.StringIO()
        env = {"GITHUB_STEP_SUMMARY": summary} if summary else {}
        with redirect_stdout(out), redirect_stderr(err):
            code = tom.main(runner=runner, env=env)
        return code, out.getvalue(), err.getvalue()

    def test_classified_exits_zero_with_one_line(self):
        code, out, err = self.run_main(lambda: tom.Classified("agreement", 3, 3))
        self.assertEqual((code, out, err), (0, "classification=agreement timeline=3 history=3\n", ""))

    def test_stopped_exits_one_with_one_line(self):
        code, out, err = self.run_main(lambda: tom.Stopped("head_changed"))
        self.assertEqual((code, out, err), (1, "stopped=head_changed\n", ""))

    def test_stop_exception_becomes_its_fixed_reason(self):
        def stop():
            raise tom.Stop("page_limit")

        def forged():
            raise tom.Stop(HOSTILE)

        self.assertEqual(self.run_main(stop), (1, "stopped=page_limit\n", ""))
        self.assertEqual(self.run_main(forged), (1, "stopped=internal_error\n", ""))

    def test_same_line_goes_to_the_step_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.md"
            code, out, _ = self.run_main(lambda: tom.Stopped("time_limit"), str(path))
            self.assertEqual(code, 1)
            self.assertEqual(path.read_text(), out)

    def test_any_exception_is_internal_error_without_leaking(self):
        def boom():
            raise RuntimeError(HOSTILE)

        for runner in (boom, lambda: HOSTILE, lambda: None, lambda: 1 / 0):
            with self.subTest(runner=runner):
                code, out, err = self.run_main(runner)
                self.assertEqual((code, out, err), (1, "stopped=internal_error\n", ""))
                for part in HOSTILE.split():
                    self.assertNotIn(part, out + err)
                self.assertNotIn("Traceback", out + err)

    def test_keyboard_interrupt_and_system_exit_are_contained(self):
        def interrupt():
            raise KeyboardInterrupt(HOSTILE)

        def leave():
            raise SystemExit(HOSTILE)

        for runner in (interrupt, leave):
            with self.subTest(runner=runner):
                self.assertEqual(self.run_main(runner), (1, "stopped=internal_error\n", ""))

    def test_unwritable_summary_still_prints_internal_error_only(self):
        code, out, err = self.run_main(lambda: tom.Classified("agreement", 1, 1),
                                       "/nonexistent/dir/summary.md")
        self.assertEqual((code, out, err), (1, "stopped=internal_error\n", ""))


if __name__ == "__main__":
    unittest.main()

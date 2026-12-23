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


TIMELINE = "https://api.github.com/repositories/1/issues/185/timeline?per_page=100&page="


def link(**rels):
    return ", ".join(f'<{TIMELINE}{page}>; rel="{rel}"' for rel, page in rels.items()) or None


def rest_pages(*sizes, last=None):
    """REST pages as the API links them: next and last on all but the final page."""
    count = len(sizes)
    pages = []
    for number, size in enumerate(sizes, 1):
        rels = {"next": number + 1} if number < count else {}
        if number == 1 and count > 1:
            rels["last"] = count if last is None else last
        events = [{"event": "commented", "node_id": f"IC_{number}_{i}"} for i in range(size)]
        pages.append((link(**rels), events))
    return pages


def graphql_pages(*sizes, total=None):
    total = sum(sizes) if total is None else total
    pages = []
    for number, size in enumerate(sizes, 1):
        more = number < len(sizes)
        pages.append({"totalCount": total,
                      "pageInfo": {"hasNextPage": more, "endCursor": f"c{number}" if more else None},
                      "nodes": [{"__typename": "LabeledEvent", "id": f"LE_{number}_{i}"}
                                for i in range(size)]})
    return pages


class CompletionTest(unittest.TestCase):
    def assertStops(self, reason, make):
        with self.assertRaises(tom.Stop) as caught:
            make()
        self.assertEqual(caught.exception.reason, reason)

    def test_limits(self):
        self.assertEqual((tom.MAX_PAGES, tom.PAGE_SIZE), (10, 100))

    def test_complete_rest_reads(self):
        self.assertEqual(tom.check_rest_pages(rest_pages(0)), [])
        self.assertEqual(len(tom.check_rest_pages(rest_pages(3))), 3)
        self.assertEqual(len(tom.check_rest_pages(rest_pages(100, 100, 7))), 207)
        self.assertEqual(len(tom.check_rest_pages(rest_pages(*[100] * 10))), 1000)

    def test_rest_last_page(self):
        self.assertEqual(tom.rest_last_page(None), 1)
        self.assertEqual(tom.rest_last_page(link(next=2, last=7)), 7)
        self.assertStops("page_limit", lambda: tom.rest_last_page(link(next=2, last=11)))
        for header in (link(next=2), link(next=2, last=0), HOSTILE, f"<{TIMELINE}x>; rel=\"last\"",
                       link(next=2, last=3) + ", " + link(last=4), "<a>; rel=last"):
            with self.subTest(header=header):
                self.assertStops("incomplete_read", lambda: tom.rest_last_page(header))

    def test_incomplete_rest_reads(self):
        reported_more = rest_pages(100, 100, last=3)
        early_end = rest_pages(100, 0, 5)
        final_has_next = rest_pages(100, 5)
        final_has_next[-1] = (link(next=3), final_has_next[-1][1])
        for pages in ([], reported_more, early_end, final_has_next, rest_pages(100, 100, 5, last=2)):
            with self.subTest(pages=pages):
                self.assertStops("incomplete_read", lambda: tom.check_rest_pages(pages))

    def test_rest_page_limit(self):
        self.assertStops("page_limit", lambda: tom.check_rest_pages(rest_pages(*[100] * 11)))
        self.assertStops("page_limit", lambda: tom.check_rest_pages(rest_pages(100, 5, last=11)))
        pages = rest_pages(*[100] * 10)
        pages[-1] = (link(next=11), pages[-1][1])
        self.assertStops("page_limit", lambda: tom.check_rest_pages(pages))

    def test_rest_repeats(self):
        pages = rest_pages(100, 100, 5)
        pages[1] = (link(next=2), pages[1][1])
        self.assertStops("repeated_page", lambda: tom.check_rest_pages(pages))
        pages = rest_pages(100, 5)
        pages[1][1][0]["node_id"] = pages[0][1][0]["node_id"]
        self.assertStops("repeated_page", lambda: tom.check_rest_pages(pages))

    def test_invalid_rest_bodies(self):
        for body in (None, {}, HOSTILE):
            with self.subTest(body=body):
                self.assertStops("source_unavailable", lambda: tom.check_rest_pages([(None, body)]))

    def test_complete_graphql_reads(self):
        self.assertEqual(tom.check_graphql_pages(graphql_pages(0)), [])
        self.assertEqual(len(tom.check_graphql_pages(graphql_pages(100, 19))), 119)

    def test_incomplete_graphql_reads(self):
        more = graphql_pages(100, 19)
        more[-1]["pageInfo"]["hasNextPage"] = True
        more[-1]["pageInfo"]["endCursor"] = "c9"
        changed = graphql_pages(100, 19)
        changed[1]["totalCount"] = 120
        short = graphql_pages(100, 19, total=120)
        stopped_early = graphql_pages(100, 19)
        stopped_early[0]["pageInfo"]["hasNextPage"] = False
        empty_middle = graphql_pages(100, 0, 19)
        no_cursor = graphql_pages(100, 19)
        no_cursor[0]["pageInfo"]["endCursor"] = None
        for pages in ([], more, changed, short, stopped_early, empty_middle, no_cursor):
            with self.subTest(pages=pages):
                self.assertStops("incomplete_read", lambda: tom.check_graphql_pages(pages))

    def test_graphql_repeats(self):
        cursor = graphql_pages(100, 100, 19)
        cursor[1]["pageInfo"]["endCursor"] = "c1"
        node = graphql_pages(100, 19)
        node[1]["nodes"][0]["id"] = node[0]["nodes"][0]["id"]
        for pages in (cursor, node):
            with self.subTest(pages=pages):
                self.assertStops("repeated_page", lambda: tom.check_graphql_pages(pages))

    def test_graphql_page_limit(self):
        self.assertStops("page_limit", lambda: tom.check_graphql_pages(graphql_pages(*[100] * 11)))
        self.assertStops("page_limit", lambda: tom.check_graphql_pages(graphql_pages(100, total=1001)))
        pages = graphql_pages(*[100] * 10, total=1000)
        pages[-1]["pageInfo"].update(hasNextPage=True, endCursor="c10")
        self.assertStops("page_limit", lambda: tom.check_graphql_pages(pages))

    def test_invalid_graphql_pages(self):
        bad = [None, HOSTILE, {}]
        for key, value in (("totalCount", "3"), ("totalCount", True), ("totalCount", -1),
                           ("pageInfo", None), ("nodes", None), ("nodes", {})):
            bad.append(dict(graphql_pages(3)[0], **{key: value}))
        for info in ({"endCursor": None}, {"hasNextPage": "no", "endCursor": None},
                     {"hasNextPage": False, "endCursor": 7}):
            bad.append(dict(graphql_pages(3)[0], pageInfo=info))
        for page in bad:
            with self.subTest(page=page):
                self.assertStops("source_unavailable", lambda: tom.check_graphql_pages([page]))


class Clock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.budget = tom.Budget(self.clock)

    def assertRefuses(self, reason, request):
        before = (self.budget.history, self.budget.total)
        with self.assertRaises(tom.Stop) as caught:
            request()
        self.assertEqual(caught.exception.reason, reason)
        self.assertEqual((self.budget.history, self.budget.total), before)
        with self.assertRaises(tom.Stop) as again:
            self.budget.request("rest", history=False)
        self.assertEqual(again.exception.reason, reason)

    def test_limits_are_the_fr009_ceilings(self):
        self.assertEqual((tom.MAX_PAGES, tom.HISTORY_REQUESTS, tom.TOTAL_REQUESTS),
                         (10, 40, 60))
        self.assertEqual((tom.HISTORY_SECONDS, tom.JOB_SECONDS, tom.RESERVE), (180, 300, 0.5))

    def test_pages_per_read(self):
        self.budget.begin_read()
        for _ in range(10):
            self.budget.request("rest", page=True)
        self.assertRefuses("page_limit", lambda: self.budget.request("rest", page=True))

    def test_a_new_read_starts_a_new_page_count(self):
        for _ in range(3):
            self.budget.begin_read()
            for _ in range(10):
                self.budget.request("rest", page=True)
        self.assertEqual(self.budget.history, 30)

    def test_history_requests(self):
        for read in range(4):
            self.budget.begin_read()
            for _ in range(10):
                self.budget.request("rest", page=True)
        self.assertEqual(self.budget.history, 40)
        self.assertRefuses("request_limit", lambda: self.budget.request("rest"))

    def test_total_requests(self):
        for _ in range(20):
            self.budget.request("rest", history=False)
        for _ in range(40):
            self.budget.request("graphql")
        self.assertEqual((self.budget.history, self.budget.total), (40, 60))
        self.assertRefuses("request_limit", lambda: self.budget.request("rest", history=False))

    def test_authorization_requests_are_not_history_requests(self):
        for _ in range(59):
            self.budget.request("rest", history=False)
        self.assertEqual((self.budget.history, self.budget.total), (0, 59))
        self.budget.request("rest")
        self.assertRefuses("request_limit", lambda: self.budget.request("rest"))

    def test_history_deadline_starts_with_the_first_history_request(self):
        self.budget.request("rest", history=False)
        self.clock.now += 100
        self.budget.request("rest")
        self.clock.now += 179
        self.assertEqual(self.budget.request("rest"), 1)
        self.clock.now += 1
        self.assertRefuses("time_limit", lambda: self.budget.request("rest"))

    def test_job_deadline(self):
        self.clock.now += 299
        self.assertEqual(self.budget.request("rest", history=False), 1)
        self.clock.now += 1
        self.assertRefuses("time_limit", lambda: self.budget.request("rest", history=False))

    def test_timeout_is_the_shorter_remaining_time(self):
        self.assertEqual(self.budget.request("rest", history=False), 30)
        self.clock.now += 290
        self.assertEqual(self.budget.request("rest"), 10)

    def test_reserve_is_checked_before_each_request(self):
        self.budget.request("rest")
        self.budget.record("rest", 5000, 5000)
        self.budget.request("rest")
        self.budget.record("rest", 2500, 5000)
        self.budget.request("rest")
        self.budget.record("rest", 2499, 5000)
        self.budget.request("graphql")
        self.budget.record("graphql", 4000, 5000)
        self.assertRefuses("rate_reserve", lambda: self.budget.request("rest"))

    def test_the_first_report_of_each_api_is_checked_at_once(self):
        self.budget.request("graphql")
        with self.assertRaises(tom.Stop) as caught:
            self.budget.record("graphql", 2499, 5000)
        self.assertEqual(caught.exception.reason, "rate_reserve")

    def test_invalid_rate_reports(self):
        for remaining, limit in ((None, 5000), ("2500", "5000"), (1, 0), (-1, 5000), (6000, 5000),
                                 (True, 5000)):
            with self.subTest(remaining=remaining, limit=limit):
                budget = tom.Budget(self.clock)
                budget.request("rest")
                with self.assertRaises(tom.Stop) as caught:
                    budget.record("rest", remaining, limit)
                self.assertEqual(caught.exception.reason, "source_unavailable")

    def test_unknown_api(self):
        with self.assertRaises(ValueError):
            self.budget.request("other")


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

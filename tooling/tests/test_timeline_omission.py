import io
import json
import signal
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import call, patch
from urllib.parse import parse_qs, urlsplit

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
        with self.assertRaises(tom.Stop) as caught:
            tom.compare(letters("C A"), letters("A B C"))
        self.assertEqual(caught.exception.reason, "ambiguous_order")
        self.assertEqual(tom.compare(letters("A D"), letters("A B C")),
                         tom.Classified("not-ordered-omission", 2, 3))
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


TIMELINE_ID_PATH = "/repositories/1482206844/issues/185/timeline"
TIMELINE = f"https://api.github.com{TIMELINE_ID_PATH}?per_page=100&page="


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

    def test_rest_page_count_cannot_hide_a_skipped_page_or_changed_last(self):
        skipped = rest_pages(100, 5)
        skipped[0] = (link(next=3, last=2), skipped[0][1])
        contradicted = rest_pages(100, 100, 5)
        contradicted[1] = (link(next=3, last=4), contradicted[1][1])
        for pages in (skipped, contradicted):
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

    def test_repeated_rest_page_content_without_ids(self):
        body = [{"event": "commented"}, {"event": "committed", "sha": "f" * 40}]
        pages = [(link(next=2, last=3), body), (link(next=3, last=3), [{"event": "renamed"}]),
                 (None, json.loads(json.dumps(body)))]
        self.assertStops("repeated_page", lambda: tom.check_rest_pages(pages))
        self.assertStops("repeated_page", lambda: tom.check_rest_pages(pages))

    def test_distinct_rest_pages_without_ids_are_complete(self):
        pages = [(link(next=2, last=2), [{"event": "commented", "created_at": "2026-01-01T00:00:01Z"}]),
                 (None, [{"event": "commented", "created_at": "2026-01-01T00:00:02Z"}])]
        self.assertEqual(len(tom.check_rest_pages(pages)), 2)
        self.assertEqual(len(tom.check_rest_pages(pages)), 2)

    def test_repeated_graphql_page_content(self):
        pages = graphql_pages(2, 2)
        for page in pages:
            page["nodes"] = [{"__typename": "Other"}, {"__typename": "Another"}]
        self.assertStops("repeated_page", lambda: tom.check_graphql_pages(pages))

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

    def test_graphql_terminal_cursor_must_also_be_new(self):
        pages = graphql_pages(100, 19)
        pages[-1]["pageInfo"]["endCursor"] = "c1"
        self.assertStops("repeated_page", lambda: tom.check_graphql_pages(pages))
        pages[-1]["pageInfo"]["endCursor"] = "c2"
        self.assertEqual(len(tom.check_graphql_pages(pages)), 119)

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


def known_budget(clock=None, remaining=4990, limit=5000):
    """A budget after the `GET /rate_limit` baselines reported both APIs."""
    budget = tom.Budget(clock or Clock())
    for api in tom.APIS:
        budget.record(api, remaining, limit)
    return budget


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.budget = known_budget(self.clock, remaining=5000)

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

    def test_a_later_low_report_refuses_immediately_for_both_apis(self):
        self.budget.request("rest")
        self.budget.record("rest", 2501, 5000)
        self.budget.request("rest")
        self.assertRefuses("rate_reserve", lambda: self.budget.record("rest", 2499, 5000))
        self.assertRefuses("rate_reserve", lambda: self.budget.request("graphql"))

    def test_a_request_that_would_spend_the_reserve_is_refused_for_each_api(self):
        for api in tom.APIS:
            for limit, keeps, spends in ((5000, 2501, 2500), (4999, 2501, 2500)):
                with self.subTest(api=api, limit=limit):
                    self.budget = known_budget(self.clock, remaining=keeps, limit=limit)
                    self.budget.request(api)
                    self.budget.record(api, spends, limit)
                    self.assertRefuses("rate_reserve", lambda: self.budget.request(api))

    def test_an_unknown_allowance_is_refused(self):
        for api in tom.APIS:
            with self.subTest(api=api):
                self.budget = tom.Budget(self.clock)
                self.assertRefuses("rate_reserve", lambda: self.budget.request(api, history=False))
        self.budget = tom.Budget(self.clock)
        self.budget.record("rest", 5000, 5000)
        self.assertRefuses("rate_reserve", lambda: self.budget.request("graphql"))

    def test_the_baseline_read_counts_toward_the_total_only(self):
        budget = tom.Budget(self.clock)
        budget.baseline()
        self.assertEqual((budget.history, budget.total), (0, 1))
        with self.assertRaises(ValueError):
            budget.baseline()

    def test_a_graphql_cost_above_the_declared_charge_stops(self):
        self.budget.request("graphql")
        self.budget.record("graphql", 4999, 5000)
        self.budget.charged("graphql", 1)
        for cost in (2, None, "1", True, -1):
            with self.subTest(cost=cost):
                budget = known_budget(self.clock)
                budget.request("graphql")
                budget.record("graphql", 4989, 5000)
                with self.assertRaises(tom.Stop) as caught:
                    budget.charged("graphql", cost)
                self.assertEqual(caught.exception.reason, "rate_reserve")

    def test_only_a_usable_cost_above_the_charge_is_overcharged(self):
        for cost in (None, "2", True, 2.5, -1, 0, 1):
            with self.subTest(cost=cost):
                self.budget.overcharged("graphql", cost)
                self.assertIsNone(self.budget.refused)
        with self.assertRaises(tom.Stop) as caught:
            self.budget.overcharged("graphql", 2)
        self.assertEqual((caught.exception.reason, self.budget.refused), ("rate_reserve", "rate_reserve"))
        with self.assertRaises(ValueError):
            tom.Budget(self.clock).overcharged("search", 2)

    def test_the_first_report_of_each_api_is_checked_at_once(self):
        self.budget.request("graphql")
        with self.assertRaises(tom.Stop) as caught:
            self.budget.record("graphql", 2499, 5000)
        self.assertEqual(caught.exception.reason, "rate_reserve")

    def test_invalid_rate_reports(self):
        for remaining, limit in ((None, 5000), ("2500", "5000"), (1, 0), (-1, 5000), (6000, 5000),
                                 (True, 5000)):
            with self.subTest(remaining=remaining, limit=limit):
                budget = known_budget(self.clock)
                budget.request("rest")
                with self.assertRaises(tom.Stop) as caught:
                    budget.record("rest", remaining, limit)
                self.assertEqual(caught.exception.reason, "source_unavailable")

    def test_unknown_api(self):
        with self.assertRaises(ValueError):
            self.budget.request("other")


HEAD = "a" * 40
REST_RATE = {"x-ratelimit-remaining": "4990", "x-ratelimit-limit": "5000"}
GRAPHQL_RATE = {"cost": 1, "remaining": 4990, "limit": 5000}
RATE_LIMIT_URL = "https://api.github.com/rate_limit"
REPO_PATH = f"/repos/{tom.REPOSITORY}"


def respond(data, status=200, headers=None, raw=None):
    body = raw if raw is not None else json.dumps(data).encode()
    return tom.Response(status, dict(REST_RATE if headers is None else headers), body)


def pad(response):
    """The same response with a valid JSON body one byte over `MAX_BODY`."""
    return replace(response, body=response.body + b" " * (tom.MAX_BODY + 1 - len(response.body)))


def timeline_events(starts, others=0):
    """`starts` REST lock starts, one second apart, after `others` unrelated events."""
    events = [{"event": "commented", "node_id": f"IC_{i}"} for i in range(others)]
    return events + [rest_event(node=f"LE_{i}", when=f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}Z")
                     for i in range(1, starts + 1)]


def history_nodes(starts):
    return [graphql_node(node=f"LE_{i}", when=f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}Z")
            for i in range(1, starts + 1)]


REVISION = "c" * 40
MAINTAINER = {"login": "maintainer", "id": 501, "type": "User"}
ISSUE_URL = f"https://api.github.com/repos/{tom.REPOSITORY}/issues/185"
HOLD_URL = f"https://github.com/{tom.REPOSITORY}/pull/185#issuecomment-900"
ENV = {"AUTHORIZATION": "1001", "GITHUB_RUN_ID": "77", "GITHUB_SHA": REVISION,
       "GITHUB_RUN_NUMBER": "12", "GITHUB_REF": "refs/heads/main",
       "GITHUB_WORKFLOW_REF": f"{tom.REPOSITORY}/{tom.WORKFLOW}@refs/heads/main"}


def authorization_block(**changes):
    fields = {"repository": tom.REPOSITORY, "pull_request": "185", "head": HEAD,
              "workflow": tom.WORKFLOW, "revision": REVISION, "run_number": "12",
              "hold_amendment": HOLD_URL}
    fields.update(changes)
    lines = "\n".join(f"{key}: {value}" for key, value in fields.items() if value is not None)
    return f"```timeline-omission-authorization\n{lines}\n```"


def authorization_comment(body=None, **changes):
    comment = {"id": 1001, "node_id": "IC_auth", "issue_url": ISSUE_URL,
               "created_at": "2026-12-23T10:00:00Z", "user": dict(MAINTAINER),
               "body": "I authorize one run.\n\n" + authorization_block() if body is None else body}
    comment.update(changes)
    return comment


def hold_comment(**changes):
    comment = {"id": 900, "node_id": "IC_hold", "issue_url": ISSUE_URL,
               "created_at": "2026-12-23T09:00:00Z", "user": dict(MAINTAINER), "body": HOSTILE}
    comment.update(changes)
    return comment


class FakeGitHub:
    """An in-memory GitHub: REST GETs and GraphQL queries only, every call recorded."""

    def __init__(self, timeline=(), history=(), head=HEAD):
        self.timeline, self.history, self.head = list(timeline), list(history), head
        self.calls = []
        self.patch = {}
        self.comments = {"1001": authorization_comment(), "900": hold_comment()}
        self.run_started = "2026-12-23T10:05:00Z"
        self.permissions = {"maintainer": {"permission": "admin", "role_name": "admin",
                                           "user": dict(MAINTAINER)}}
        self.edited = {"IC_auth": {"__typename": "IssueComment", "lastEditedAt": None,
                                   "includesCreatedEdit": False}}
        self.rates = {"core": {"remaining": 4990, "limit": 5000},
                      "graphql": {"remaining": 4990, "limit": 5000}}

    def send(self, method, url, body, timeout):
        self.calls.append((method, url, body, timeout))
        if method == "POST" and url == tom.GRAPHQL_URL:
            payload = json.loads(body)
            route = "labels" if "timelineItems" in payload["query"] else "edits"
        elif method == "GET":
            payload = None
            route = self.route(urlsplit(url).path)
        else:
            raise AssertionError(f"unexpected {method} {url}")
        default = getattr(self, route)
        hook = self.patch.get(route)
        return hook(self, url, payload, default) if hook else default(url, payload)

    def route(self, path):
        if path == "/rate_limit":
            return "rate_limit"
        if path == f"{REPO_PATH}/pulls/185":
            return "pull"
        if path in (f"{REPO_PATH}/issues/185/timeline", TIMELINE_ID_PATH):
            return "timeline_page"
        for prefix, route in ((f"{REPO_PATH}/issues/comments/", "comment"),
                              (f"{REPO_PATH}/actions/runs/", "run"),
                              (f"{REPO_PATH}/collaborators/", "permission")):
            if path.startswith(prefix):
                return route
        raise AssertionError(f"unexpected GET {path}")

    def rate_limit(self, url, payload):
        return respond({"resources": self.rates})

    def pull(self, url, payload):
        return respond({"number": 185, "head": {"sha": self.head}})

    def timeline_page(self, url, payload):
        page = int(parse_qs(urlsplit(url).query).get("page", ["1"])[0])
        count = max(1, -(-len(self.timeline) // 100))
        rels = []
        if page < count:
            rels += [f'<{TIMELINE}{page + 1}>; rel="next"', f'<{TIMELINE}{count}>; rel="last"']
        if page > 1:
            rels += [f'<{TIMELINE}{page - 1}>; rel="prev"', f'<{TIMELINE}1>; rel="first"']
        headers = dict(REST_RATE, **({"link": ", ".join(rels)} if rels else {}))
        return respond(self.timeline[(page - 1) * 100:page * 100], headers=headers)

    def history_page(self, cursor):
        start = int(cursor[1:]) if cursor else 0
        nodes = self.history[start:start + 100]
        more = start + 100 < len(self.history)
        return {"totalCount": len(self.history), "nodes": nodes,
                "pageInfo": {"hasNextPage": more, "endCursor": f"c{start + 100}" if more else None}}

    def labels(self, url, payload):
        connection = self.history_page(payload["variables"]["cursor"])
        return respond({"data": {"rateLimit": GRAPHQL_RATE, "repository": {"pullRequest": {
            "headRefOid": self.head, "timelineItems": connection}}}})

    def comment(self, url, payload):
        found = self.comments.get(urlsplit(url).path.rsplit("/", 1)[1])
        return respond(found) if found else respond({"message": "Not Found"}, status=404)

    def run(self, url, payload):
        return respond({"id": 77, "run_started_at": self.run_started})

    def permission(self, url, payload):
        login = urlsplit(url).path.split("/")[-2]
        found = self.permissions.get(login)
        return respond(found) if found else respond({"message": "Not Found"}, status=404)

    def edits(self, url, payload):
        node = self.edited.get(payload["variables"]["id"])
        return respond({"data": {"rateLimit": GRAPHQL_RATE, "node": node}})

    def methods(self):
        return {(method, url if method == "POST" else "GET") for method, url, _, _ in self.calls}


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.github = FakeGitHub(timeline_events(12, others=600), history_nodes(19))
        self.budget = known_budget()
        self.reader = tom.Reader(self.github, self.budget)

    def assertStops(self, reason, make):
        with self.assertRaises(tom.Stop) as caught:
            make()
        self.assertEqual(caught.exception.reason, reason)

    def test_reads_the_earlier_sizes(self):
        timeline, _ = tom.read_timeline(self.reader)
        history, _ = tom.read_history(self.reader, HEAD)
        self.assertEqual((len(timeline), len(history)), (12, 19))
        self.assertEqual(timeline[0], start(node="LE_1"))
        self.assertEqual(history[0], start(node="LE_1"))
        self.assertEqual((self.budget.history, self.budget.total), (8, 8))

    def test_history_paging(self):
        self.github.history = history_nodes(119)
        history, _ = tom.read_history(self.reader, HEAD)
        self.assertEqual(len(history), 119)
        self.assertEqual(self.budget.history, 2)

    def test_head(self):
        self.assertEqual(tom.read_head(self.reader), HEAD)
        self.assertEqual(tom.read_head(self.reader, history=False), HEAD)
        self.assertEqual((self.budget.history, self.budget.total), (1, 2))
        for head in (None, "A" * 40, "a" * 39, HOSTILE):
            with self.subTest(head=head):
                self.github.head = head
                self.assertStops("source_unavailable", lambda: tom.read_head(self.reader))

    def test_only_get_and_the_graphql_query_endpoint(self):
        tom.read_head(self.reader)
        tom.read_timeline(self.reader)
        tom.read_history(self.reader, HEAD)
        self.assertEqual(self.github.methods(), {("GET", "GET"), ("POST", tom.GRAPHQL_URL)})
        for method, url, body, _ in self.github.calls:
            self.assertTrue(url.startswith("https://api.github.com/"))
            if method == "POST":
                query = json.loads(body)["query"]
                self.assertTrue(query.lstrip().startswith("query"))
                self.assertNotIn("mutation", query)
        for text in (tom.HISTORY_QUERY, tom.EDITS_QUERY):
            self.assertIn("rateLimit { cost remaining limit }", text)
            self.assertNotIn("mutation", text)
        for field in ("totalCount", "pageInfo", "headRefOid",
                      "actor { __typename ... on Bot { databaseId } }"):
            self.assertIn(field, tom.HISTORY_QUERY)

    def test_head_changes_on_a_graphql_page(self):
        self.github.history = history_nodes(150)

        def move(github, url, payload, default):
            response = default(url, payload)
            github.head = "b" * 40
            return response

        self.github.patch["labels"] = move
        self.assertStops("head_changed", lambda: tom.read_history(self.reader, HEAD))
        self.assertEqual(self.budget.history, 2)

    def test_failures_are_source_unavailable(self):
        failures = {
            "status": lambda g, u, p, d: respond({}, status=502),
            "redirect": lambda g, u, p, d: respond({}, status=301),
            "json": lambda g, u, p, d: respond(None, raw=b"<html>" + HOSTILE.encode()),
            "bytes": lambda g, u, p, d: respond(None, raw=b"\xff\xfe"),
            "error": lambda g, u, p, d: (_ for _ in ()).throw(OSError(HOSTILE)),
            "not a response": lambda g, u, p, d: {"status": 200},
            "rate headers": lambda g, u, p, d: respond({}, headers={}),
        }
        for name, hook in failures.items():
            for route, read in (("timeline_page", lambda r: tom.read_timeline(r)),
                                ("pull", lambda r: tom.read_head(r))):
                with self.subTest(name=name, route=route):
                    github = FakeGitHub(timeline_events(3), history_nodes(3))
                    github.patch[route] = hook
                    reader = tom.Reader(github, known_budget())
                    self.assertStops("source_unavailable", lambda: read(reader))

    def test_graphql_failures_are_source_unavailable(self):
        bodies = [{"errors": [{"message": HOSTILE}]}, {"data": None}, [],
                  {"data": {"rateLimit": GRAPHQL_RATE, "repository": None}},
                  {"data": {"rateLimit": GRAPHQL_RATE,
                            "repository": {"pullRequest": {"headRefOid": HEAD}}}},
                  {"data": {"repository": {"pullRequest": {"headRefOid": HEAD}}}},
                  {"data": {"rateLimit": {"remaining": "1"},
                            "repository": {"pullRequest": {"headRefOid": HEAD}}}}]
        for body in bodies:
            with self.subTest(body=body):
                github = FakeGitHub(history=history_nodes(3))
                github.patch["labels"] = lambda g, u, p, d, body=body: respond(body)
                reader = tom.Reader(github, known_budget())
                self.assertStops("source_unavailable", lambda: tom.read_history(reader, HEAD))

    def test_an_error_response_below_the_reserve_stops_with_no_later_request(self):
        low = {"x-ratelimit-remaining": "10", "x-ratelimit-limit": "5000", "x-hostile": HOSTILE}
        low_rate = {"cost": 1, "remaining": 10, "limit": 5000}
        cases = (
            ("rest 403", "pull", lambda r: tom.read_head(r),
             lambda g, u, p, d: respond({"message": HOSTILE}, status=403, headers=low)),
            ("rest 502 page", "timeline_page", lambda r: tom.read_timeline(r),
             lambda g, u, p, d: respond({}, status=502, headers=low)),
            ("rest invalid json", "pull", lambda r: tom.read_head(r),
             lambda g, u, p, d: respond(None, raw=HOSTILE.encode(), headers=low)),
            ("graphql errors", "labels", lambda r: tom.read_history(r, HEAD),
             lambda g, u, p, d: respond({"errors": [{"message": HOSTILE}],
                                         "data": {"rateLimit": low_rate, "repository": None}})),
            ("graphql 502", "labels", lambda r: tom.read_history(r, HEAD),
             lambda g, u, p, d: respond({}, status=502, headers=low)),
        )
        for name, route, read, hook in cases:
            with self.subTest(name=name):
                github = FakeGitHub(timeline_events(3), history_nodes(3))
                github.patch[route] = hook
                reader = tom.Reader(github, known_budget())
                self.assertStops("rate_reserve", lambda: read(reader))
                self.assertEqual(len(github.calls), 1)
                self.assertStops("rate_reserve", lambda: tom.read_head(reader))
                self.assertStops("rate_reserve", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 1)

    def test_an_error_response_without_usable_rate_information_is_source_unavailable(self):
        cases = {
            "rest no headers": ("pull", lambda r: tom.read_head(r),
                                lambda g, u, p, d: respond({}, status=403, headers={})),
            "rest one header": ("pull", lambda r: tom.read_head(r),
                                lambda g, u, p, d: respond({}, status=403,
                                                           headers={"x-ratelimit-remaining": "10"})),
            "rest hostile headers": ("timeline_page", lambda r: tom.read_timeline(r),
                                     lambda g, u, p, d: respond({}, status=403, headers={
                                         "x-ratelimit-remaining": HOSTILE, "x-ratelimit-limit": "5000"})),
            "rest allowance above limit": ("pull", lambda r: tom.read_head(r),
                                           lambda g, u, p, d: respond({}, status=403, headers={
                                               "x-ratelimit-remaining": "6000", "x-ratelimit-limit": "5000"})),
            "rest above the reserve": ("pull", lambda r: tom.read_head(r),
                                       lambda g, u, p, d: respond({}, status=403)),
            "graphql errors only": ("labels", lambda r: tom.read_history(r, HEAD),
                                    lambda g, u, p, d: respond({"errors": [{"message": HOSTILE}], "data": None})),
            "graphql malformed rate": ("labels", lambda r: tom.read_history(r, HEAD),
                                       lambda g, u, p, d: respond({"errors": [{}], "data": {
                                           "rateLimit": {"remaining": "10", "limit": 5000}}})),
            "graphql above the reserve": ("labels", lambda r: tom.read_history(r, HEAD),
                                          lambda g, u, p, d: respond({"errors": [{}], "data": {
                                              "rateLimit": GRAPHQL_RATE}})),
            "graphql 502 no headers": ("labels", lambda r: tom.read_history(r, HEAD),
                                       lambda g, u, p, d: respond({}, status=502, headers={})),
        }
        for name, (route, read, hook) in cases.items():
            with self.subTest(name=name):
                github = FakeGitHub(timeline_events(3), history_nodes(3))
                github.patch[route] = hook
                reader = tom.Reader(github, known_budget())
                self.assertStops("source_unavailable", lambda: read(reader))
                self.assertEqual(len(github.calls), 1)

    def test_every_reported_allowance_below_the_reserve_stops_with_no_later_request(self):
        low = {"x-ratelimit-remaining": "10", "x-ratelimit-limit": "5000", "x-hostile": HOSTILE}
        low_rate = {"cost": 1, "remaining": 10, "limit": 5000}
        history = {"repository": {"pullRequest": {"headRefOid": HEAD, "timelineItems": {
            "totalCount": 0, "nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}}}}
        baseline = lambda r: r.baselines()  # noqa: E731
        labels = lambda r: tom.read_history(r, HEAD)  # noqa: E731
        cases = {
            "rest 200 too large": ("pull", lambda r: tom.read_head(r),
                                   lambda g, u, p, d: replace(pad(d(u, p)), headers=low)),
            "baseline 200 invalid body": ("rate_limit", baseline,
                                          lambda g, u, p, d: respond(None, raw=HOSTILE.encode(), headers=low)),
            "baseline 200 body above, headers below": ("rate_limit", baseline,
                                                       lambda g, u, p, d: respond({"resources": g.rates},
                                                                                  headers=low)),
            "graphql 200 errors without rateLimit": ("labels", labels, lambda g, u, p, d: respond(
                {"errors": [{"message": HOSTILE}], "data": None}, headers=low)),
            "graphql 200 errors with malformed rateLimit": ("labels", labels, lambda g, u, p, d: respond(
                {"errors": [{}], "data": {"rateLimit": {"remaining": "10", "limit": 5000}}}, headers=low)),
            "graphql 200 unreadable body": ("labels", labels,
                                            lambda g, u, p, d: respond(None, raw=b"\xff" + HOSTILE.encode(),
                                                                       headers=low)),
            "graphql 200 too large": ("labels", labels,
                                      lambda g, u, p, d: replace(pad(d(u, p)), headers=low)),
            "graphql 200 errors, rateLimit above, headers below": ("labels", labels, lambda g, u, p, d: respond(
                {"errors": [{}], "data": dict(history, rateLimit=GRAPHQL_RATE)}, headers=low)),
            "graphql 200 rateLimit above, headers below": ("labels", labels, lambda g, u, p, d: respond(
                {"data": dict(history, rateLimit=GRAPHQL_RATE)}, headers=low)),
            "graphql 502 readable body with low rateLimit": ("labels", labels, lambda g, u, p, d: respond(
                {"data": {"rateLimit": low_rate}}, status=502)),
            "graphql 502 readable body, no headers": ("labels", labels, lambda g, u, p, d: respond(
                {"errors": [{}], "data": {"rateLimit": low_rate}}, status=502, headers={})),
        }
        for name, (route, read, hook) in cases.items():
            with self.subTest(name=name):
                github = FakeGitHub(timeline_events(3), history_nodes(3))
                github.patch[route] = hook
                reader = tom.Reader(github, tom.Budget(Clock()) if route == "rate_limit" else known_budget())
                self.assertStops("rate_reserve", lambda: read(reader))
                self.assertEqual(len(github.calls), 1)
                self.assertStops("rate_reserve", lambda: tom.read_head(reader))
                self.assertStops("rate_reserve", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 1)

    def test_failures_without_any_usable_reported_allowance_are_source_unavailable(self):
        partial = {"x-ratelimit-remaining": "10"}
        malformed = {"x-ratelimit-remaining": "10", "x-ratelimit-limit": "0"}
        baseline = lambda r: r.baselines()  # noqa: E731
        labels = lambda r: tom.read_history(r, HEAD)  # noqa: E731
        cases = {
            "rest 200 too large, headers above": ("pull", lambda r: tom.read_head(r),
                                                  lambda g, u, p, d: pad(d(u, p))),
            "rest 200 too large, no headers": ("pull", lambda r: tom.read_head(r),
                                               lambda g, u, p, d: replace(pad(d(u, p)), headers={})),
            "baseline 200 invalid body, no headers": ("rate_limit", baseline,
                                                      lambda g, u, p, d: respond(None, raw=b"x", headers={})),
            "baseline 200 invalid body, partial headers": ("rate_limit", baseline,
                                                           lambda g, u, p, d: respond(None, raw=b"x",
                                                                                      headers=partial)),
            "baseline 503 malformed": ("rate_limit", baseline, lambda g, u, p, d: respond(
                {"resources": {"core": {"remaining": -1, "limit": 5000}}}, status=503, headers=malformed)),
            "graphql 200 errors, nothing usable": ("labels", labels, lambda g, u, p, d: respond(
                {"errors": [{}], "data": {"rateLimit": {"remaining": 10, "limit": True}}}, headers=malformed)),
            "graphql 200 unreadable, no headers": ("labels", labels,
                                                   lambda g, u, p, d: respond(None, raw=b"\xff", headers={})),
            "graphql 200 too large, headers above": ("labels", labels, lambda g, u, p, d: pad(d(u, p))),
            "graphql 502 malformed body and headers": ("labels", labels, lambda g, u, p, d: respond(
                {"data": {"rateLimit": {"remaining": 6000, "limit": 5000}}}, status=502, headers=partial)),
        }
        for name, (route, read, hook) in cases.items():
            with self.subTest(name=name):
                github = FakeGitHub(timeline_events(3), history_nodes(3))
                github.patch[route] = hook
                reader = tom.Reader(github, tom.Budget(Clock()) if route == "rate_limit" else known_budget())
                self.assertStops("source_unavailable", lambda: read(reader))
                self.assertEqual(len(github.calls), 1)

    def test_usable_reports_above_the_reserve_continue(self):
        above = {"x-ratelimit-remaining": "4000", "x-ratelimit-limit": "5000"}
        self.github.patch["labels"] = lambda g, u, p, d: replace(d(u, p), headers=above)
        history, _ = tom.read_history(self.reader, HEAD)
        self.assertEqual(len(history), 19)
        self.assertEqual(self.budget.reserve["graphql"], (4000, 5000))
        budget = tom.Budget(Clock())
        self.github.patch["rate_limit"] = lambda g, u, p, d: replace(d(u, p), headers=above)
        tom.Reader(self.github, budget).baselines()
        self.assertEqual(budget.reserve, {"rest": (4000, 5000), "graphql": (4990, 5000)})
        self.github.patch["rate_limit"] = lambda g, u, p, d: replace(d(u, p), headers={})
        budget = tom.Budget(Clock())
        tom.Reader(self.github, budget).baselines()
        self.assertEqual(budget.reserve, {"rest": (4990, 5000), "graphql": (4990, 5000)})

    def test_the_most_cautious_of_two_reports_refuses_the_next_request(self):
        at_reserve = {"x-ratelimit-remaining": "2500", "x-ratelimit-limit": "5000"}
        rate_at_reserve = {"cost": 1, "remaining": 2500, "limit": 5000}

        def headers_low(github, url, payload, default):
            return replace(default(url, payload), headers=at_reserve)

        def body_low(github, url, payload, default):
            response = default(url, payload)
            data = json.loads(response.body)
            data["data"]["rateLimit"] = rate_at_reserve
            return replace(response, body=json.dumps(data).encode())

        for name, hook in (("headers", headers_low), ("body", body_low)):
            with self.subTest(name=name):
                github = FakeGitHub(history=history_nodes(150))
                github.patch["labels"] = hook
                budget = known_budget()
                self.assertStops("rate_reserve", lambda: tom.read_history(tom.Reader(github, budget), HEAD))
                self.assertEqual(len(github.calls), 1)
                self.assertEqual(budget.reserve["graphql"], (2500, 5000))
        for name, headers, rates in (
                ("baseline headers", at_reserve, None),
                ("baseline body", None, {"core": {"remaining": 2500, "limit": 5000},
                                         "graphql": {"remaining": 4990, "limit": 5000}})):
            with self.subTest(name=name):
                github = FakeGitHub()
                if rates:
                    github.rates = rates
                github.patch["rate_limit"] = lambda g, u, p, d, h=headers: replace(
                    d(u, p), headers=h if h is not None else d(u, p).headers)
                reader = tom.Reader(github, tom.Budget(Clock()))
                reader.baselines()
                self.assertEqual(reader.budget.reserve["rest"], (2500, 5000))
                self.assertStops("rate_reserve", lambda: tom.read_head(reader))
                self.assertEqual(len(github.calls), 1)

    def test_low_reserve_on_the_first_response(self):
        self.github.patch["pull"] = lambda g, u, p, d: respond(
            {"head": {"sha": HEAD}}, headers={"x-ratelimit-remaining": "10", "x-ratelimit-limit": "5000"})
        self.assertStops("rate_reserve", lambda: tom.read_head(self.reader))
        self.assertStops("rate_reserve", lambda: tom.read_timeline(self.reader))
        self.assertEqual(len(self.github.calls), 1)

    def test_a_request_that_would_spend_the_reserve_is_never_sent(self):
        for api, read in (("rest", lambda r: tom.read_head(r)),
                          ("graphql", lambda r: tom.read_history(r, HEAD))):
            with self.subTest(api=api):
                self.github.calls.clear()
                reader = tom.Reader(self.github, known_budget(remaining=2500))
                self.assertStops("rate_reserve", lambda: read(reader))
                self.assertEqual(self.github.calls, [])

    def test_a_graphql_cost_above_the_declared_charge_stops(self):
        for cost in (2, None):
            with self.subTest(cost=cost):
                self.github.calls.clear()
                self.github.patch["labels"] = lambda g, u, p, d: respond(dict(
                    json.loads(d(u, p).body), data=dict(
                        json.loads(d(u, p).body)["data"], rateLimit=dict(GRAPHQL_RATE, cost=cost))))
                reader = tom.Reader(self.github, known_budget())
                self.assertStops("rate_reserve", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(self.github.calls), 1)

    def history_body(self, rate, errors=False):
        data = {"rateLimit": rate, "repository": {"pullRequest": {"headRefOid": HEAD, "timelineItems": {
            "totalCount": 0, "nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}}}}
        return dict({"data": data}, **({"errors": [{"message": HOSTILE}]} if errors else {}))

    def test_every_reported_cost_above_the_charge_stops_with_no_later_request(self):
        cost_2 = dict(GRAPHQL_RATE, cost=2)
        cases = {
            "200 errors, allowance above": (self.history_body(cost_2, errors=True), 200, None),
            "502 readable body, allowance above": (self.history_body(cost_2), 502, None),
            "200 errors, no usable allowance": (self.history_body({"cost": 2}, errors=True), 200, {}),
            "502 readable body, no usable allowance": ({"errors": [{}], "data": {"rateLimit": {"cost": 2}}},
                                                       502, {}),
            "200 without errors, no usable allowance": (self.history_body({"cost": 2}), 200, {}),
            "200 without errors, unusable allowance": (self.history_body(
                {"cost": 2, "remaining": 6000, "limit": 5000}), 200, {"x-ratelimit-remaining": "1"}),
        }
        for name, (body, status, headers) in cases.items():
            with self.subTest(name=name):
                github = FakeGitHub(timeline_events(3), history_nodes(3))
                github.patch["labels"] = lambda g, u, p, d, b=body, s=status, h=headers: respond(
                    b, status=s, headers=h)
                reader = tom.Reader(github, known_budget())
                self.assertStops("rate_reserve", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 1)
                self.assertStops("rate_reserve", lambda: tom.read_head(reader))
                self.assertStops("rate_reserve", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 1)

    def test_a_failed_response_with_cost_2_and_a_low_allowance_stops_with_rate_reserve(self):
        low = {"x-ratelimit-remaining": "10", "x-ratelimit-limit": "5000"}
        for status, headers, rate in ((200, low, {"cost": 2}), (502, None, {"cost": 2, "remaining": 10,
                                                                             "limit": 5000})):
            with self.subTest(status=status):
                github = FakeGitHub(history=history_nodes(3))
                github.patch["labels"] = lambda g, u, p, d, s=status, h=headers, r=rate: respond(
                    self.history_body(r, errors=True), status=s, headers=h)
                reader = tom.Reader(github, known_budget())
                self.assertStops("rate_reserve", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 1)

    def test_responses_without_a_usable_cost_above_the_charge_keep_their_stop(self):
        unusable = {"missing": None, "string": "2", "boolean": True, "fraction": 2.5,
                    "negative": -1, "zero": 0, "one": 1}
        cases = {}
        for name, cost in unusable.items():
            bare = {} if cost is None else {"cost": cost}
            rate = dict({"remaining": 4990, "limit": 5000}, **bare)
            cases[f"200 errors, allowance above, cost {name}"] = (
                lambda g, u, p, d, r=rate: respond(self.history_body(r, errors=True)))
            cases[f"502 readable body, allowance above, cost {name}"] = (
                lambda g, u, p, d, r=rate: respond(self.history_body(r), status=502))
            if cost in (None, 1):
                cases[f"200 errors, no usable allowance, cost {name}"] = (
                    lambda g, u, p, d, r=bare: respond(self.history_body(r, errors=True), headers={}))
                cases[f"502, no usable allowance, cost {name}"] = (
                    lambda g, u, p, d, r=bare: respond(self.history_body(r), status=502, headers={}))
                cases[f"200 without errors, no usable allowance, cost {name}"] = (
                    lambda g, u, p, d, r=bare: respond(self.history_body(r), headers={}))
        cases["502 too large, allowance above, cost 2"] = lambda g, u, p, d: pad(respond(
            self.history_body(dict(GRAPHQL_RATE, cost=2), errors=True), status=502))
        cases["200 too large, allowance above, cost 2"] = lambda g, u, p, d: pad(respond(
            self.history_body(dict(GRAPHQL_RATE, cost=2))))
        cases["502 not JSON, allowance above"] = lambda g, u, p, d: respond(
            None, raw=b'{"data": {"rateLimit": {"cost": 2}}' + HOSTILE.encode(), status=502)
        for name, hook in cases.items():
            with self.subTest(name=name):
                github = FakeGitHub(history=history_nodes(3))
                github.patch["labels"] = hook
                reader = tom.Reader(github, known_budget())
                self.assertStops("source_unavailable", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 1)

    def test_a_successful_cost_within_the_charge_continues(self):
        for cost in (0, 1):
            with self.subTest(cost=cost):
                github = FakeGitHub(history=history_nodes(3))
                github.patch["labels"] = lambda g, u, p, d, c=cost: respond(self.history_body(
                    dict(GRAPHQL_RATE, cost=c)))
                history, _ = tom.read_history(tom.Reader(github, known_budget()), HEAD)
                self.assertEqual(history, ())

    def test_the_baselines_come_from_one_rate_limit_read(self):
        budget = tom.Budget(Clock())
        tom.Reader(self.github, budget).baselines()
        self.assertEqual([url for _, url, _, _ in self.github.calls], [tom.RATE_LIMIT_URL])
        self.assertEqual(budget.reserve, {"rest": (4990, 5000), "graphql": (4990, 5000)})
        self.assertEqual((budget.history, budget.total), (0, 1))
        for name, rates in (("missing", {"core": {"remaining": 4990, "limit": 5000}}),
                            ("not a number", {"core": {"remaining": "4990", "limit": 5000},
                                              "graphql": {"remaining": 4990, "limit": 5000}})):
            with self.subTest(name=name):
                self.github.rates = rates
                reader = tom.Reader(self.github, tom.Budget(Clock()))
                self.assertStops("source_unavailable", reader.baselines)

    def test_too_many_pages_stops_after_the_first(self):
        self.github.timeline = timeline_events(5, others=1100)
        self.assertStops("page_limit", lambda: tom.read_timeline(self.reader))
        self.assertEqual(len(self.github.calls), 1)

    def test_pagination_links_are_bound_to_the_target_repository(self):
        for path in ("/repos/example/fixture/issues/185/timeline", "/repositories/1/issues/185/timeline"):
            for rel in ("next", "last"):
                with self.subTest(path=path, rel=rel):
                    github = FakeGitHub(timeline_events(5, others=100))
                    header = link(next=2, last=2).replace(
                        f'{TIMELINE}2>; rel="{rel}"',
                        f'https://api.github.com{path}?per_page=100&page=2>; rel="{rel}"',
                    )
                    github.patch["timeline_page"] = lambda g, u, p, d: respond(
                        g.timeline[:100], headers=dict(REST_RATE, link=header),
                    )
                    reader = tom.Reader(github, known_budget())
                    self.assertStops("incomplete_read", lambda: tom.read_timeline(reader))
                    self.assertEqual(len(github.calls), 1)

    def test_named_pagination_links_are_accepted(self):
        def named(github, url, payload, default):
            response = default(url, payload)
            header = response.headers["link"].replace(TIMELINE_ID_PATH, f"{REPO_PATH}/issues/185/timeline")
            return tom.Response(200, dict(response.headers, link=header), response.body)

        self.github.patch["timeline_page"] = named
        timeline, _ = tom.read_timeline(self.reader)
        self.assertEqual(len(timeline), 12)
        self.assertEqual(len(self.github.calls), 7)

    def test_noncontiguous_or_repaginated_next_link_stops_before_request(self):
        for next_query in ("per_page=100&page=3", "per_page=50&page=2", "per_page=100&page=2&page="):
            with self.subTest(next_query=next_query):
                github = FakeGitHub(timeline_events(5, others=100))
                next_url = f"https://api.github.com{TIMELINE_ID_PATH}?{next_query}"
                header = f'<{next_url}>; rel="next", <{TIMELINE}2>; rel="last"'
                github.patch["timeline_page"] = lambda g, u, p, d: respond(
                    g.timeline[:100], headers=dict(REST_RATE, link=header),
                )
                reader = tom.Reader(github, known_budget())
                self.assertStops("incomplete_read", lambda: tom.read_timeline(reader))
                self.assertEqual(len(github.calls), 1)

    def test_next_links_stay_on_the_api_and_never_repeat(self):
        self.github.timeline = timeline_events(5, others=300)

        def elsewhere(github, url, payload, default):
            response = default(url, payload)
            link = response.headers["link"].replace("https://api.github.com/", "https://example.test/")
            return tom.Response(200, dict(response.headers, link=link), response.body)

        def same(github, url, payload, default):
            response = default(url, payload)
            if "page=2" in url:
                link = response.headers["link"].replace("page=3>", "page=2>")
                return tom.Response(200, dict(response.headers, link=link), response.body)
            return response

        for hook, reason, calls in ((elsewhere, "incomplete_read", 1), (same, "repeated_page", 2)):
            with self.subTest(reason=reason):
                github = FakeGitHub(self.github.timeline)
                github.patch["timeline_page"] = hook
                reader = tom.Reader(github, known_budget())
                self.assertStops(reason, lambda: tom.read_timeline(reader))
                self.assertEqual(len(github.calls), calls)

    def test_repeated_graphql_cursor(self):
        self.github.history = history_nodes(250)

        def stuck(github, url, payload, default):
            payload["variables"]["cursor"] = None
            return default(url, payload)

        self.github.patch["labels"] = stuck
        self.assertStops("repeated_page", lambda: tom.read_history(self.reader, HEAD))
        self.assertEqual(self.budget.history, 2)

    def test_a_repeated_page_stops_before_the_next_page_is_requested(self):
        rest_pages = {"without ids": [{"event": "commented", "created_at": "2026-01-01T00:00:00Z"}] * 100,
                      "with ids": [{"event": "commented", "node_id": f"IC_{i}"} for i in range(100)]}
        for name, page in rest_pages.items():
            with self.subTest(api="rest", name=name):
                github = FakeGitHub(page + list(page) + timeline_events(12))
                reader = tom.Reader(github, known_budget())
                self.assertStops("repeated_page", lambda: tom.read_timeline(reader))
                self.assertEqual(len(github.calls), 2)
        unrelated = {"__typename": "LabeledEvent", "label": {"name": "bug"},
                     "createdAt": "2026-01-01T00:00:00Z"}
        graphql_pages = {"without ids": [unrelated] * 100,
                         "with ids": [dict(unrelated, id=f"LE_bug_{i}") for i in range(100)]}
        for name, page in graphql_pages.items():
            with self.subTest(api="graphql", name=name):
                github = FakeGitHub(history=page + list(page) + history_nodes(19))
                reader = tom.Reader(github, known_budget())
                self.assertStops("repeated_page", lambda: tom.read_history(reader, HEAD))
                self.assertEqual(len(github.calls), 2)

    def test_distinct_pages_without_ids_are_read_in_full(self):
        when = [f"2025-01-01T00:{i // 60:02d}:{i % 60:02d}Z" for i in range(200)]
        github = FakeGitHub([{"event": "commented", "created_at": t} for t in when] + timeline_events(12),
                            [{"__typename": "LabeledEvent", "label": {"name": "bug"}, "createdAt": t}
                             for t in when] + history_nodes(19))
        reader = tom.Reader(github, known_budget())
        timeline, _ = tom.read_timeline(reader)
        history, _ = tom.read_history(reader, HEAD)
        self.assertEqual((len(timeline), len(history)), (12, 19))
        self.assertEqual(len(github.calls), 6)


def broken_authorizations():
    """One change per authorization rule (contracts/authorization.md checks 2-8)."""
    def body(text):
        return lambda g: g.comments.update({"1001": authorization_comment(body=text)})

    def comment(**changes):
        return lambda g: g.comments.update({"1001": authorization_comment(**changes)})

    def field(**changes):
        return body(authorization_block(**changes))

    def edit(**changes):
        return lambda g: g.edited["IC_auth"].update(changes)

    def permission(**changes):
        return lambda g: g.permissions["maintainer"].update(changes)

    block = authorization_block()
    return {
        "another issue": comment(issue_url=ISSUE_URL.replace("/185", "/186")),
        "another id": comment(id=1002),
        "created after the run started": comment(created_at="2026-12-23T10:06:00Z"),
        "created as the run started": comment(created_at="2026-12-23T10:05:00Z"),
        "malformed creation time": comment(created_at=HOSTILE),
        "calendar-invalid authorization time": comment(created_at="2026-12-23T09:60:00Z"),
        "calendar-invalid run start time": lambda g: setattr(g, "run_started", "2026-12-23T10:60:00Z"),
        "edited": edit(lastEditedAt="2026-12-23T10:01:00Z"),
        "created edit": edit(includesCreatedEdit=True),
        "not a comment": edit(__typename="PullRequest"),
        "edits unreadable": lambda g: g.edited.clear(),
        "malformed node id": comment(node_id=HOSTILE),
        "no block": body(HOSTILE),
        "two blocks": body(block + "\n\n" + block),
        "unclosed second block": body(block + "\n```timeline-omission-authorization\n"),
        "missing key": field(run_number=None),
        "extra key": body(block.replace("\n```", "\nnote: x\n```")),
        "repeated key": body(block.replace("\n```", f"\nhead: {HEAD}\n```")),
        "blank line": body(block.replace("\nhead:", "\n\nhead:")),
        "hostile value": field(head=HOSTILE),
        "wrong repository": field(repository="octocat/agentic-engineering"),
        "wrong pull request": field(pull_request="186"),
        "wrong workflow": field(workflow=".github/workflows/sdd-gates.yml"),
        "wrong revision": field(revision="d" * 40),
        "wrong run number": field(run_number="13"),
        "hold on another pull request": field(hold_amendment=HOLD_URL.replace("/185#", "/186#")),
        "hold not a comment URL": field(hold_amendment=HOLD_URL.replace("issuecomment-", "")),
        "hold unreadable": lambda g: g.comments.pop("900"),
        "hold on another issue": lambda g: g.comments.update(
            {"900": hold_comment(issue_url=ISSUE_URL.replace("/185", "/186"))}),
        "hold after the authorization": lambda g: g.comments.update(
            {"900": hold_comment(created_at="2026-12-23T10:00:01Z")}),
        "calendar-invalid hold time": lambda g: g.comments.update(
            {"900": hold_comment(created_at="2026-00-00T00:00:00Z")}),
        "author not listed": comment(user=dict(MAINTAINER, login="octocat")),
        "author is a bot": comment(user=dict(MAINTAINER, type="Bot")),
        "author without an id": comment(user=dict(MAINTAINER, id="501")),
        "hostile author login": comment(user=dict(MAINTAINER, login=HOSTILE)),
        "permission unreadable": lambda g: g.permissions.clear(),
        "permission for another account": permission(user=dict(MAINTAINER, id=502)),
        "permission for another login": permission(user=dict(MAINTAINER, login="other")),
        "read permission": permission(permission="read", role_name="read"),
        "declared head differs from the live head": lambda g: setattr(g, "head", "e" * 40),
    }


class AuthorizationTest(unittest.TestCase):
    def authorize(self, github, env=ENV, maintainers=("maintainer",)):
        budget = known_budget()
        reader = tom.Reader(github, budget)
        try:
            return tom.authorize(reader, env, list(maintainers))
        finally:
            self.assertEqual(budget.history, 0)

    def assertStops(self, reason, make):
        with self.assertRaises(tom.Stop) as caught:
            make()
        self.assertEqual(caught.exception.reason, reason)

    def test_a_valid_authorization(self):
        github = FakeGitHub()
        self.assertEqual(self.authorize(github), HEAD)
        self.assertEqual(len(github.calls), 6)
        self.assertEqual(github.methods(), {("GET", "GET"), ("POST", tom.GRAPHQL_URL)})

    def test_hostile_text_around_the_block_is_ignored(self):
        github = FakeGitHub()
        github.comments["1001"] = authorization_comment(
            body=f"{HOSTILE}\n\n{authorization_block()}\n\n{HOSTILE}")
        self.assertEqual(self.authorize(github), HEAD)

    def test_windows_line_endings(self):
        github = FakeGitHub()
        body = authorization_comment()["body"].replace("\n", "\r\n")
        github.comments["1001"] = authorization_comment(body=body)
        self.assertEqual(self.authorize(github), HEAD)

    def test_listed_maintainers(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(tom.listed_maintainers({"SDD_MAINTAINERS": "@alice, bob"}, root),
                             ["alice", "bob"])
            self.assertEqual(tom.listed_maintainers({}, root), [])
            (Path(root) / ".github").mkdir()
            (Path(root) / ".github/CODEOWNERS").write_text("* @carol @org/team\n")
            self.assertEqual(tom.listed_maintainers({}, root), ["carol"])

    def test_maintainer_logins_match_without_case(self):
        self.assertEqual(self.authorize(FakeGitHub(), maintainers=("Maintainer",)), HEAD)

    def test_missing_authorizations(self):
        for value in (None, "", "abc", "1" * 21, " 1001", "1001\n", HOSTILE, "١٠٠١"):
            with self.subTest(value=value):
                github = FakeGitHub()
                env = {k: v for k, v in ENV.items() if k != "AUTHORIZATION"}
                if value is not None:
                    env["AUTHORIZATION"] = value
                self.assertStops("authorization_missing", lambda: self.authorize(github, env))
                self.assertEqual(github.calls, [])
        github = FakeGitHub()
        github.comments.pop("1001")
        self.assertStops("authorization_missing", lambda: self.authorize(github))

    def test_each_broken_rule_stops(self):
        for name, change in broken_authorizations().items():
            with self.subTest(name=name):
                github = FakeGitHub()
                change(github)
                self.assertStops("authorization_mismatch", lambda: self.authorize(github))

    def test_wrong_run_environment(self):
        for key, value in (("GITHUB_SHA", "d" * 40), ("GITHUB_RUN_NUMBER", "13"),
                           ("GITHUB_RUN_ID", HOSTILE), ("GITHUB_WORKFLOW_REF",
                            f"{tom.REPOSITORY}/.github/workflows/ci.yml@refs/heads/main")):
            with self.subTest(key=key):
                env = dict(ENV, **{key: value})
                self.assertStops("authorization_mismatch", lambda: self.authorize(FakeGitHub(), env))

    def test_maintainers_must_be_listed(self):
        self.assertStops("authorization_mismatch", lambda: self.authorize(FakeGitHub(), maintainers=()))

    def test_the_authorization_head_read(self):
        github = FakeGitHub()
        github.patch["pull"] = lambda g, u, p, d: respond({}, status=502)
        self.assertStops("source_unavailable", lambda: self.authorize(github))


class TickingClock(Clock):
    """Advances `step` seconds every time it is read."""

    def __init__(self, step):
        super().__init__()
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


def is_history(call):
    method, url, body, _ = call
    if method == "POST":
        return "timelineItems" in json.loads(body)["query"]
    return url.split("?")[0].endswith(("/issues/185/timeline", "/pulls/185"))


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        event = Path(self.tmp.name) / "event.json"
        event.write_text(json.dumps({"repository": {"default_branch": "main"}}))
        self.env = dict(ENV, GITHUB_EVENT_PATH=str(event), GITHUB_RUN_ATTEMPT="1",
                        GITHUB_REPOSITORY=tom.REPOSITORY, SDD_MAINTAINERS="maintainer")
        self.github = FakeGitHub(timeline_events(12, others=600), history_nodes(19))

    def outcome(self, env=None, clock=None):
        try:
            return tom.run(self.env if env is None else env, self.github, clock or Clock())
        except tom.Stop as stop:
            return tom.Stopped(stop.reason)

    def history_calls(self):
        return [call for call in self.github.calls if is_history(call)]

    def assertStopsBeforeHistory(self, reason, env=None):
        self.assertEqual(self.outcome(env), tom.Stopped(reason))
        self.assertEqual([c for c in self.github.calls[:-1] if is_history(c)], [])
        self.assertNotIn("timeline", "".join(url for _, url, _, _ in self.github.calls))

    def test_scenario_1_the_earlier_sizes_classify_within_the_limits(self):
        self.assertEqual(self.outcome(), tom.Classified("ordered-omission", 12, 19, "end"))
        # The rate baselines, 6 authorization requests, then 7 + 1 + 7 + 1 pages and the
        # five head samples: 21 of the 40 history requests.
        self.assertEqual((len(self.github.calls), len(self.history_calls()) - 1), (28, 21))
        self.assertEqual(self.github.calls[0][1], tom.RATE_LIMIT_URL)
        self.assertEqual(self.github.methods(), {("GET", "GET"), ("POST", tom.GRAPHQL_URL)})

    def test_scenario_1_agreement_and_an_internal_omission(self):
        self.github.timeline = timeline_events(19)
        self.assertEqual(self.outcome(), tom.Classified("agreement", 19, 19))
        self.github = FakeGitHub([e for e in timeline_events(19) if e["node_id"] != "LE_4"],
                                 history_nodes(19))
        self.assertEqual(self.outcome(), tom.Classified("ordered-omission", 18, 19, "internal"))

    def test_same_id_with_a_different_action_or_label_is_not_an_omission(self):
        for field, value in (("event", "unlabeled"), ("label", {"name": "bug"})):
            with self.subTest(field=field):
                self.github = FakeGitHub(timeline_events(3), history_nodes(3))
                self.github.timeline[1][field] = value
                self.assertEqual(self.outcome(), tom.Classified("not-ordered-omission", 2, 3))

    def test_a_conflict_that_appears_only_in_the_second_pass_stops(self):
        cases = (
            ("timeline_page", "timeline", timeline_events(2), history_nodes(3), rest_event,
             tom.Classified("ordered-omission", 2, 3, "end")),
            ("labels", "history", timeline_events(3), history_nodes(2), graphql_node,
             tom.Classified("not-ordered-omission", 3, 2)),
        )
        for route, source, timeline, history, event, unchanged in cases:
            for node_id, expected in (("LE_unrelated", unchanged), ("LE_3", tom.Stopped("passes_differ"))):
                with self.subTest(source=source, node_id=node_id):
                    self.github = FakeGitHub(timeline, history)
                    reads = 0

                    def read(github, url, payload, default):
                        nonlocal reads
                        reads += 1
                        if reads == 2:
                            getattr(github, source).append(event(node=node_id, label="bug"))
                        return default(url, payload)

                    self.github.patch[route] = read
                    self.assertEqual(self.outcome(), expected)

    def test_a_repeated_page_without_ids_stops_even_when_both_passes_repeat_it(self):
        page = [{"event": "commented", "created_at": "2026-01-01T00:00:00Z"}] * 100
        self.github = FakeGitHub(page + list(page) + timeline_events(12), history_nodes(19))
        self.assertEqual(self.outcome(), tom.Stopped("repeated_page"))
        self.assertEqual(len([c for c in self.github.calls if "timeline" in c[1]]), 2)

    def test_distinct_pages_of_unrelated_events_without_ids_classify(self):
        others = [{"event": "commented", "created_at": f"2025-01-01T00:{i // 60:02d}:{i % 60:02d}Z"}
                  for i in range(200)]
        self.github = FakeGitHub(others + timeline_events(12), history_nodes(19))
        self.assertEqual(self.outcome(), tom.Classified("ordered-omission", 12, 19, "end"))

    def test_scenario_2_invalid_authorizations_stop_before_history(self):
        self.assertStopsBeforeHistory("authorization_missing",
                                      {k: v for k, v in self.env.items() if k != "AUTHORIZATION"})
        self.assertEqual([url for _, url, _, _ in self.github.calls], [tom.RATE_LIMIT_URL])
        for name, change in broken_authorizations().items():
            with self.subTest(name=name):
                self.github = FakeGitHub(timeline_events(12), history_nodes(19))
                change(self.github)
                self.assertStopsBeforeHistory("authorization_mismatch")
        self.github = FakeGitHub(timeline_events(12), history_nodes(19))
        self.assertStopsBeforeHistory("authorization_mismatch", dict(self.env, SDD_MAINTAINERS="octocat"))

    def test_scenario_3_head_changes(self):
        # The authorization read is 1; head0 to head4 are reads 2 to 6. A change that
        # returns before the next sample still stops when a sample sees it.
        for changed_on in (2, 3, 4, 5, 6):
            for returns in (False, True):
                with self.subTest(changed_on=changed_on, returns=returns):
                    self.github = FakeGitHub(timeline_events(12), history_nodes(19))
                    reads = []

                    def pull(github, url, payload, default, changed_on=changed_on,
                             returns=returns):
                        reads.append(url)
                        changed = len(reads) == changed_on if returns else len(reads) >= changed_on
                        return respond({"number": 185, "head": {"sha": "e" * 40 if changed else HEAD}})

                    self.github.patch["pull"] = pull
                    self.assertEqual(self.outcome(), tom.Stopped("head_changed"))
                    self.assertEqual(len(reads), changed_on)
        self.github = FakeGitHub(timeline_events(12), history_nodes(19))
        self.github.patch["labels"] = lambda g, u, p, d: respond({"data": {
            "rateLimit": GRAPHQL_RATE, "repository": {"pullRequest": {
                "headRefOid": "e" * 40, "timelineItems": g.history_page(None)}}}})
        self.assertEqual(self.outcome(), tom.Stopped("head_changed"))

    def test_a_failed_head_sample_stops(self):
        for failed_on in (2, 3, 4, 5, 6):
            with self.subTest(failed_on=failed_on):
                self.github = FakeGitHub(timeline_events(12), history_nodes(19))
                reads = []

                def pull(github, url, payload, default, failed_on=failed_on):
                    reads.append(url)
                    if len(reads) == failed_on:
                        return respond({"message": "Bad Gateway"}, status=502)
                    return default(url, payload)

                self.github.patch["pull"] = pull
                self.assertEqual(self.outcome(), tom.Stopped("source_unavailable"))
                self.assertEqual(len(reads), failed_on)

    def test_head_samples_bracket_every_read(self):
        self.assertEqual(self.outcome(), tom.Classified("ordered-omission", 12, 19, "end"))
        kinds = []
        for call in self.github.calls[7:]:  # after the baselines and the authorization
            method, url = call[0], call[1].split("?")[0]
            kind = "graphql" if method == "POST" else "head" if url.endswith("/pulls/185") else "rest"
            if not kinds or kinds[-1][0] != kind or kind == "head":
                kinds.append([kind, 0])
            kinds[-1][1] += 1
        self.assertEqual(kinds, [["head", 1], ["rest", 7], ["head", 1], ["graphql", 1], ["head", 1],
                                 ["rest", 7], ["head", 1], ["graphql", 1], ["head", 1]])

    def test_passes_differ(self):
        def labels(github, url, payload, default):
            if len([c for c in github.calls if c[0] == "POST"]) > 2:
                github.history = history_nodes(18)
            return default(url, payload)

        self.github.patch["labels"] = labels
        self.assertEqual(self.outcome(), tom.Stopped("passes_differ"))

    def test_scenario_4_page_limit(self):
        self.github.timeline = timeline_events(12, others=1000)
        self.assertEqual(self.outcome(), tom.Stopped("page_limit"))
        # The first page's Link header already shows 11 pages, so no second page is requested.
        self.assertEqual(len([c for c in self.github.calls if "timeline" in c[1]]), 1)

    def test_scenario_4_request_limit(self):
        self.github = FakeGitHub(timeline_events(1000), history_nodes(1000))
        self.assertEqual(self.outcome(), tom.Stopped("request_limit"))
        self.assertEqual(len(self.history_calls()), 41)  # the authorization head read and 40

    def test_scenario_4_time_limit(self):
        self.assertEqual(self.outcome(clock=TickingClock(10)), tom.Stopped("time_limit"))

    def test_final_head_response_crossing_history_deadline_is_not_accepted(self):
        clock = Clock()

        def finish_late(github, url, payload, default):
            if len(github.calls) == 28:  # head4 in the seven-page fixture
                clock.now += 181
            return default(url, payload)

        self.github.patch["pull"] = finish_late
        self.assertEqual(self.outcome(clock=clock), tom.Stopped("time_limit"))
        self.assertEqual(len(self.github.calls), 28)

    def test_scenario_4_rate_reserve(self):
        low = {"x-ratelimit-remaining": "2499", "x-ratelimit-limit": "5000"}
        self.github.patch["timeline_page"] = lambda g, u, p, d: replace(d(u, p), headers=dict(d(u, p).headers, **low))
        self.assertEqual(self.outcome(), tom.Stopped("rate_reserve"))

    def test_an_error_response_below_the_reserve_prints_only_the_fixed_line(self):
        low = {"x-ratelimit-remaining": "2499", "x-ratelimit-limit": "5000", "x-hostile": HOSTILE}
        self.github.patch["timeline_page"] = lambda g, u, p, d: respond({"message": HOSTILE}, status=403,
                                                                         headers=low)
        outcome = self.outcome()
        self.assertEqual(tom.render(outcome), "stopped=rate_reserve")
        self.assertIn("timeline", self.github.calls[-1][1])
        self.assertEqual(len([c for c in self.github.calls if "timeline" in c[1]]), 1)

    def test_a_successful_graphql_response_with_low_headers_prints_only_the_fixed_line(self):
        low = {"x-ratelimit-remaining": "2499", "x-ratelimit-limit": "5000", "x-hostile": HOSTILE}
        self.github.patch["labels"] = lambda g, u, p, d: respond(
            {"errors": [{"message": HOSTILE}], "data": None}, headers=low)
        outcome = self.outcome()
        self.assertEqual(tom.render(outcome), "stopped=rate_reserve")
        self.assertEqual(self.github.calls[-1][1], tom.GRAPHQL_URL)
        self.assertEqual(len([c for c in self.github.calls if c[1] == tom.GRAPHQL_URL and
                              "timelineItems" in json.loads(c[2])["query"]]), 1)

    def test_a_failed_graphql_cost_above_the_charge_prints_only_the_fixed_line(self):
        self.github.patch["labels"] = lambda g, u, p, d: respond(
            {"errors": [{"message": HOSTILE}], "data": {"rateLimit": {"cost": 2}}}, status=502,
            headers={"x-hostile": HOSTILE})
        outcome = self.outcome()
        self.assertEqual(tom.render(outcome), "stopped=rate_reserve")
        self.assertEqual(self.github.calls[-1][1], tom.GRAPHQL_URL)
        self.assertEqual(len([c for c in self.github.calls if c[1] == tom.GRAPHQL_URL and
                              "timelineItems" in json.loads(c[2])["query"]]), 1)

    def test_a_baseline_without_room_for_a_request_stops_before_any_other_read(self):
        for resource in ("core", "graphql"):
            with self.subTest(resource=resource):
                self.github = FakeGitHub(timeline_events(12), history_nodes(19))
                self.github.rates[resource] = {"remaining": 2500, "limit": 5000}
                self.assertEqual(self.outcome(), tom.Stopped("rate_reserve"))
                calls = [url for _, url, _, _ in self.github.calls]
                self.assertEqual(calls[0], tom.RATE_LIMIT_URL)
                self.assertEqual([c for c in self.github.calls if is_history(c)], [])

    def test_final_rest_response_below_reserve_stops(self):
        def low_on_final_head(github, url, payload, default):
            response = default(url, payload)
            if len(github.calls) == 28:
                return replace(response, headers=dict(REST_RATE, **{"x-ratelimit-remaining": "2499"}))
            return response

        self.github.patch["pull"] = low_on_final_head
        self.assertEqual(self.outcome(), tom.Stopped("rate_reserve"))
        self.assertEqual(len(self.github.calls), 28)

    def test_final_graphql_page_below_reserve_stops_before_final_head_check(self):
        def low_on_final_page(github, url, payload, default):
            data = json.loads(default(url, payload).body)
            if len(github.calls) == 27:
                data["data"]["rateLimit"] = dict(GRAPHQL_RATE, remaining=2499)
            return respond(data)

        self.github.patch["labels"] = low_on_final_page
        self.assertEqual(self.outcome(), tom.Stopped("rate_reserve"))
        self.assertEqual(len(self.github.calls), 27)

    def test_scenario_5_a_second_attempt(self):
        self.assertStopsBeforeHistory("not_first_attempt", dict(self.env, GITHUB_RUN_ATTEMPT="2"))
        self.assertEqual(self.github.calls, [])

    def test_not_default_branch(self):
        event = Path(self.tmp.name) / "other.json"
        for env in (dict(self.env, GITHUB_REF="refs/heads/feature"),
                    dict(self.env, GITHUB_REF="refs/pull/282/merge"),
                    {k: v for k, v in self.env.items() if k != "GITHUB_EVENT_PATH"},
                    dict(self.env, GITHUB_EVENT_PATH=str(event))):
            with self.subTest(env=env.get("GITHUB_REF")):
                self.assertStopsBeforeHistory("not_default_branch", env)
        event.write_text(HOSTILE)
        self.assertStopsBeforeHistory("not_default_branch", dict(self.env, GITHUB_EVENT_PATH=str(event)))
        self.assertEqual(self.github.calls, [])

    def test_wrong_repository(self):
        for value in ("octocat/agentic-engineering", ""):
            self.assertStopsBeforeHistory("wrong_repository", dict(self.env, GITHUB_REPOSITORY=value))
        self.assertEqual(self.github.calls, [])

    def test_the_cli_prints_one_line(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = tom.main(runner=lambda: tom.run(self.env, self.github, Clock()), env={})
        self.assertEqual((code, out.getvalue()),
                         (0, "classification=ordered-omission timeline=12 history=19 omission=end\n"))


class WorkflowTest(unittest.TestCase):
    """contracts/workflow.md, checked as text."""

    def setUp(self):
        self.text = (ROOT / tom.WORKFLOW).read_text(encoding="utf-8")
        self.lines = [line for line in self.text.splitlines() if not line.lstrip().startswith("#")]

    def block(self, key, indent=""):
        """The lines nested under `key:` at `indent`."""
        start = self.lines.index(f"{indent}{key}:")
        out = []
        for line in self.lines[start + 1:]:
            if line.strip() and not line.startswith(indent + " "):
                break
            if line.strip():
                out.append(line)
        return out

    def test_only_a_manual_trigger_with_one_required_input(self):
        self.assertEqual([line.strip() for line in self.block("on")],
                         ["workflow_dispatch:", "inputs:", "authorization:",
                          "description: The ID of the authorization comment on #185",
                          "required: true", "type: string"])

    def test_exactly_the_four_read_permissions(self):
        self.assertEqual(self.block("permissions"),
                         ["  actions: read", "  contents: read", "  issues: read",
                          "  pull-requests: read"])
        self.assertEqual(self.text.count("permissions:"), 1)
        self.assertNotIn("write", "\n".join(self.lines))

    def test_default_branch_first_attempt_and_limits(self):
        self.assertIn("    if: github.ref == format('refs/heads/{0}', "
                      "github.event.repository.default_branch) && github.run_attempt == 1\n",
                      self.text)
        for line in ("    timeout-minutes: 5", "      group: timeline-omission-check",
                     "      cancel-in-progress: false", "          persist-credentials: false"):
            self.assertIn(line, self.lines)

    def test_checkout_is_pinned(self):
        uses = [line.strip() for line in self.lines if line.strip().startswith(("uses:", "- uses:"))]
        self.assertEqual(uses, ["uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"])

    def test_the_input_reaches_the_script_only_through_env(self):
        expressions = [line.strip() for line in self.lines if "${{" in line]
        self.assertEqual(expressions, ["GH_TOKEN: ${{ github.token }}",
                                       "AUTHORIZATION: ${{ inputs.authorization }}",
                                       "SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}"])
        self.assertIn("        run: python3 tooling/ci/timeline_omission.py", self.lines)
        self.assertEqual(self.text.count("run:"), 1)

    def test_no_side_effects(self):
        for word in ("upload-artifact", "cache", "secrets.", "gh ", "curl", "pull_request", "schedule"):
            self.assertNotIn(word, "\n".join(self.lines))


class DocumentationTest(unittest.TestCase):
    """docs/timeline-omission-check.md covers every output line (FR-016, FR-017)."""

    def setUp(self):
        self.text = (ROOT / "docs/timeline-omission-check.md").read_text(encoding="utf-8")

    def test_every_stop_reason_is_documented(self):
        for reason in tom.STOP_REASONS:
            with self.subTest(reason=reason):
                self.assertIn(f"`stopped={reason}`", self.text)

    def test_every_classification_is_documented(self):
        for kind in tom.KINDS:
            self.assertIn(f"classification={kind}", self.text)
        for position in tom.POSITIONS:
            self.assertIn(f"omission={position}", self.text)

    def test_the_authorization_block_and_workflow(self):
        for key in tom.AUTHORIZATION_KEYS:
            self.assertRegex(self.text, rf"\n *{key}: ")
        self.assertRegex(self.text, r"\n *```timeline-omission-authorization\n")
        self.assertIn(tom.WORKFLOW, self.text)

    def test_what_remains_for_people(self):
        for phrase in ("outstanding", "reproducible", "#241", "hold"):
            self.assertIn(phrase, self.text)

    def test_the_blocker_comes_before_the_authorization_steps(self):
        blocker = self.text.find("**Status: the hosted run is blocked (FR-010).**")
        self.assertNotEqual(blocker, -1)
        statement = self.text[blocker:self.text.index("\n>\n", blocker)]
        statement = " ".join(statement.replace("\n>", "\n").split())
        for phrase in ("must not be dispatched", "no run's result counts",
                       "separate human decision lifts the block"):
            self.assertIn(phrase, statement)
        for step in ("## Run it once on GitHub", "**Amend the hold.**",
                     "**Post the authorization**", "**Dispatch the workflow**"):
            with self.subTest(step=step):
                self.assertLess(blocker, self.text.index(step))

    def test_the_revised_reader_guarantees(self):
        text = " ".join(self.text.split())
        for phrase in ("head₀", "head₁", "head₂", "head₃", "head₄",
                       "a change and return between two samples can go undetected",
                       "a REST timeline page carries no revision of its own",
                       "same content as an earlier page of the same read",
                       "even when its events have no IDs",
                       "before the next page is requested",
                       "Every allowance a response reports is checked, whatever its status",
                       "A body that is too large or isn't JSON still has its headers checked",
                       "the more cautious one decides the next request",
                       "no allowance its response reported, in its headers or body, was below 50%",
                       "any allowance a response reported in its headers or body was below 50%",
                       "Before each request", "After each response",
                       "`GET /rate_limit`"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        self.assertLess(self.text.index("**Status: the hosted run is blocked (FR-010).**"),
                        self.text.index("head₀"))


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.requests = response, error, []

    def open(self, request, timeout):
        self.requests.append((request, timeout))
        if self.error:
            raise self.error
        return self.response


class FakeHTTPResponse(io.BytesIO):
    status = 200
    headers = {"X-RateLimit-Remaining": "4990", "Link": "<x>"}


class UrllibTransportTest(unittest.TestCase):
    def test_get_and_graphql_post(self):
        opener = FakeOpener(FakeHTTPResponse(b"{}"))
        transport = tom.UrllibTransport("token-value", opener=opener)
        response = transport.send("GET", "https://api.github.com/repos/x", None, 7)
        self.assertEqual((response.status, response.body), (200, b"{}"))
        self.assertEqual(response.headers, {"x-ratelimit-remaining": "4990", "link": "<x>"})
        request, timeout = opener.requests[0]
        self.assertEqual((request.get_method(), timeout), ("GET", 7))
        self.assertEqual(request.get_header("Authorization"), "Bearer " + "token-value")
        opener.response = FakeHTTPResponse(b"{}")
        body = json.dumps({"query": tom.HISTORY_QUERY, "variables": {}}).encode()
        transport.send("POST", tom.GRAPHQL_URL, body, 7)
        self.assertEqual(opener.requests[1][0].get_method(), "POST")

    def test_refuses_anything_else_before_sending(self):
        opener = FakeOpener(FakeHTTPResponse(b"{}"))
        transport = tom.UrllibTransport("token-value", opener=opener)
        mutation = json.dumps({"query": "mutation { x }"}).encode()
        for method, url, body in (("DELETE", "https://api.github.com/repos/x", None),
                                  ("PATCH", "https://api.github.com/repos/x", b"{}"),
                                  ("POST", "https://api.github.com/repos/x", b"{}"),
                                  ("GET", "https://example.test/repos/x", None),
                                  ("GET", "http://api.github.com/repos/x", None),
                                  ("GET", "https://api.github.com.example.test/x", None),
                                  ("GET", "https://api.github.com/repos/x", b"{}"),
                                  ("POST", tom.GRAPHQL_URL, mutation),
                                  ("POST", tom.GRAPHQL_URL, b"not json")):
            with self.subTest(method=method, url=url, body=body):
                with self.assertRaises(tom.Stop) as caught:
                    transport.send(method, url, body, 7)
                self.assertEqual(caught.exception.reason, "source_unavailable")
        self.assertEqual(opener.requests, [])

    def test_http_errors_become_responses_with_bounded_bodies(self):
        too_large = b"{}" + b" " * tom.MAX_BODY + b"tail"
        for raw, expected in ((b"x", b"x"), (too_large, too_large[:tom.MAX_BODY + 1]), (None, b"")):
            with self.subTest(size=None if raw is None else len(raw)):
                error = tom.urllib.error.HTTPError("https://api.github.com/x", 404, HOSTILE, {},
                                                   None if raw is None else io.BytesIO(raw))
                transport = tom.UrllibTransport("t", opener=FakeOpener(error=error))
                response = transport.send("GET", "https://api.github.com/repos/x", None, 7)
                self.assertEqual((response.status, response.body), (404, expected))
                self.assertEqual(len(response.body), min(len(raw or b""), tom.MAX_BODY + 1))

    def test_http_errors_keep_their_headers(self):
        headers = {"X-RateLimit-Remaining": "10", "X-RateLimit-Limit": "5000"}
        for hdrs, expected in ((headers, {"x-ratelimit-remaining": "10", "x-ratelimit-limit": "5000"}),
                               (None, {})):
            with self.subTest(hdrs=hdrs):
                error = tom.urllib.error.HTTPError("https://api.github.com/x", 403, HOSTILE, hdrs,
                                                   io.BytesIO(HOSTILE.encode()))
                transport = tom.UrllibTransport("t", opener=FakeOpener(error=error))
                response = transport.send("GET", "https://api.github.com/repos/x", None, 7)
                self.assertEqual((response.status, response.headers, response.body),
                                 (403, expected, HOSTILE.encode()))

    def test_oversized_bodies_come_back_bounded_with_their_headers(self):
        opener = FakeOpener(FakeHTTPResponse(b" " * (tom.MAX_BODY + 100)))
        transport = tom.UrllibTransport("t", opener=opener)
        response = transport.send("GET", "https://api.github.com/repos/x", None, 7)
        self.assertEqual((response.status, len(response.body)), (200, tom.MAX_BODY + 1))
        self.assertEqual(response.headers, {"x-ratelimit-remaining": "4990", "link": "<x>"})

    def test_an_oversized_error_body_with_low_headers_stops_with_rate_reserve(self):
        low = {"X-RateLimit-Remaining": "10", "X-RateLimit-Limit": "5000"}
        for name, opener in (
                ("200", FakeOpener(type("Low", (FakeHTTPResponse,), {"headers": low})(
                    b" " * (tom.MAX_BODY + 1)))),
                ("403", FakeOpener(error=tom.urllib.error.HTTPError(
                    "https://api.github.com/x", 403, HOSTILE, low, io.BytesIO(b" " * (tom.MAX_BODY + 1)))))):
            with self.subTest(name=name):
                reader = tom.Reader(tom.UrllibTransport("t", opener=opener), known_budget())
                with self.assertRaises(tom.Stop) as caught:
                    tom.read_head(reader)
                self.assertEqual(caught.exception.reason, "rate_reserve")
                self.assertEqual(len(opener.requests), 1)

    def test_a_graphql_error_body_reports_its_allowance(self):
        body = json.dumps({"errors": [{"message": HOSTILE}],
                           "data": {"rateLimit": {"cost": 1, "remaining": 10, "limit": 5000}}}).encode()
        error = tom.urllib.error.HTTPError(tom.GRAPHQL_URL, 502, HOSTILE, {}, io.BytesIO(body))
        opener = FakeOpener(error=error)
        reader = tom.Reader(tom.UrllibTransport("t", opener=opener), known_budget())
        with self.assertRaises(tom.Stop) as caught:
            tom.read_history(reader, HEAD)
        self.assertEqual(caught.exception.reason, "rate_reserve")
        self.assertEqual(len(opener.requests), 1)

    def test_wall_clock_timer_can_interrupt_the_response_body_read(self):
        class ExpiringResponse(FakeHTTPResponse):
            def read(self, size):
                handler = signal.getsignal(signal.SIGALRM)
                if callable(handler):
                    handler(signal.SIGALRM, None)
                return super().read(size)

        response = ExpiringResponse(b"{}")
        transport = tom.UrllibTransport("t", opener=FakeOpener(response))
        previous = signal.getsignal(signal.SIGALRM)
        with patch.object(signal, "setitimer") as timer, self.assertRaises(TimeoutError):
            transport.send("GET", "https://api.github.com/repos/x", None, 7)
        self.assertEqual(timer.call_args_list, [call(signal.ITIMER_REAL, 7), call(signal.ITIMER_REAL, 0)])
        self.assertEqual(signal.getsignal(signal.SIGALRM), previous)
        self.assertTrue(response.closed)

    def test_redirects_are_not_followed(self):
        handler = tom._NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://example.test/"))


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
            with self.subTest(runner=runner), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "summary.md"
                code, out, err = self.run_main(runner, str(path))
                self.assertEqual((code, out, err), (1, "stopped=internal_error\n", ""))
                self.assertEqual(path.read_text(), out)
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

"""Offline tests for the SDLC duration report."""

import json
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from tooling.repo import sdlc_github as github


class TransportTest(unittest.TestCase):
    def setUp(self):
        runner = patch("tooling.repo.sdlc_github.subprocess.run")
        self.run = runner.start()
        self.addCleanup(runner.stop)

    def respond(self, *pages):
        self.run.side_effect = [
            subprocess.CompletedProcess([], 0, json.dumps(page).encode()) for page in pages
        ]

    def test_rest_get_pins_host_and_encodes_parameters(self):
        self.respond({"id": 42})
        result = github.get("repos/org/project/issues/42", ref="topic&other=1")
        self.assertEqual(result, {"id": 42})
        args, options = self.run.call_args
        self.assertEqual(args[0], ["gh", "api", "--hostname", "github.com", "--method", "GET",
                                   "repos/org/project/issues/42?ref=topic%26other%3D1"])
        self.assertFalse(options.get("shell"))
        self.assertGreater(options["timeout"], 0)
        self.assertTrue(options["check"])
        self.assertEqual(options["stdout"], subprocess.PIPE)
        self.assertEqual(options["stderr"], subprocess.DEVNULL)

    def test_rejects_non_repository_paths_and_arbitrary_queries_before_io(self):
        for path in ("https://example.org/repos/o/r", "//example.org", "--method", "graphql",
                     "repos/o/r/../other", "repos/o/r/%2e%2e", "repos/o/r\n", "repos/o/r?arg=1"):
            with self.subTest(path=path), self.assertRaises(github.Unavailable):
                github.get(path)
        for operation in ("mutation { change }", "query { viewer { login } }"):
            with self.assertRaises(github.Unavailable):
                github.graphql(operation)
        self.run.assert_not_called()

    def test_rest_lists_page_by_number_not_by_returned_url(self):
        first = [{"id": i} for i in range(1, 101)]
        last = [{"id": 101, "url": "https://example.org/other"}]
        self.respond(first, last)
        path = "repos/org/project/issues/42/comments"
        self.assertEqual(github.pages(path), first + last)
        self.assertEqual([call.args[0][-1] for call in self.run.call_args_list],
                         [path + "?per_page=100&page=1", path + "?per_page=100&page=2"])

    def test_counted_pages_check_completeness_and_progress(self):
        path = "repos/org/project/actions/runs/2/attempts/1/jobs"
        first = [{"id": i} for i in range(1, 101)]
        self.respond({"jobs": first, "total_count": 101}, {"jobs": [{"id": 101}], "total_count": 101})
        self.assertEqual(github.pages(path, key="jobs"), first + [{"id": 101}])
        for pages in [
            [{"jobs": [1], "total_count": 1}],
            [{"jobs": [], "total_count": 2}],
            [{"jobs": first, "total_count": 101}, {"jobs": [], "total_count": 100}],
            [{"jobs": first, "total_count": 200}] * 2,
            [{"jobs": [], "total_count": False}],
            [{"jobs": []}],
        ]:
            with self.subTest(pages=len(pages)), self.assertRaises(github.Unavailable):
                self.respond(*pages)
                github.pages(path, key="jobs")

    def test_graphql_uses_fixed_queries_and_separate_variables(self):
        cursor = '@file") { mutation }'
        self.respond({"data": {"repository": {"id": "R"}}})
        data = github.graphql(github.Query.CLOSING_ISSUES, owner="org", name="repo", pr=7, after=cursor)
        self.assertEqual(data, {"repository": {"id": "R"}})
        args, options = self.run.call_args
        self.assertEqual(args[0], ["gh", "api", "--hostname", "github.com", "--method", "POST",
                                   "graphql", "--input", "-"])
        body = json.loads(options["input"])
        self.assertEqual(body["variables"], {"owner": "org", "name": "repo", "pr": 7, "after": cursor})
        self.assertEqual(body["query"], github.Query.CLOSING_ISSUES.value)
        self.assertNotIn(cursor, body["query"])
        for query in github.Query:
            self.assertTrue(query.value.startswith("query"))
            self.assertNotIn("mutation", query.value)

    def test_graphql_connections_reject_missing_or_repeating_cursors_and_count_drift(self):
        first = {"nodes": [{"id": "a"}], "totalCount": 2,
                 "pageInfo": {"hasNextPage": True, "endCursor": "next"}}
        last = {"nodes": [{"id": "b"}], "totalCount": 2, "pageInfo": {"hasNextPage": False}}
        pages = {None: first, "next": last}
        self.assertEqual(github.connection(pages.get), [{"id": "a"}, {"id": "b"}])
        for bad in (None, {}, first, dict(last, totalCount=3), dict(last, nodes=[]),
                    {"nodes": last["nodes"], "pageInfo": last["pageInfo"]},
                    dict(last, pageInfo={"hasNextPage": True, "endCursor": None})):
            with self.subTest(page=bad), self.assertRaises(github.Unavailable):
                github.connection({None: first, "next": bad}.get)

    def test_paging_stops_at_declared_count_or_page_limit(self):
        def load(cursor):
            self.assertIsNone(cursor, "should stop before requesting another page")
            return {"nodes": [{"id": 1}], "totalCount": 1,
                    "pageInfo": {"hasNextPage": True, "endCursor": "more"}}

        with self.assertRaises(github.Unavailable):
            github.connection(load)
        with patch.object(github, "MAX_PAGES", 1):
            with self.assertRaises(github.Unavailable):
                github.connection(lambda cursor: {"nodes": [{"id": 1}],
                                                 "pageInfo": {"hasNextPage": True, "endCursor": "more"}})
            self.respond([{"id": i} for i in range(1, 101)])
            with self.assertRaises(github.Unavailable):
                github.pages("repos/org/project/events")
            self.run.assert_called_once()

    def test_failures_are_sanitized_and_do_not_retry(self):
        private = "private sample conversation"
        output = StringIO()
        for failure in (OSError(private), subprocess.TimeoutExpired(private, 1),
                        subprocess.CalledProcessError(1, private, stderr=private),
                        subprocess.CompletedProcess([], 0, private.encode()),
                        subprocess.CompletedProcess([], 0, b"\xff"),
                        subprocess.CompletedProcess([], 0, b"null")):
            self.run.reset_mock()
            self.run.side_effect = [failure]
            with redirect_stdout(output), redirect_stderr(output), self.assertRaises(github.Unavailable) as error:
                github.get("agents/repos/org/project/tasks/42")
            self.assertNotIn(private, str(error.exception))
            self.run.assert_called_once()
        self.respond({"data": {"repository": None}, "errors": [{"message": private}]})
        with self.assertRaises(github.Unavailable) as error:
            github.graphql(github.Query.CLOSING_ISSUES)
        self.assertNotIn(private, str(error.exception))
        self.assertEqual(output.getvalue(), "")

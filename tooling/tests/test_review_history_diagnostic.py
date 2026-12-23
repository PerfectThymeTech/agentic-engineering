"""Offline tests for the read-only review-history diagnostic (specs/254-review-history-diagnostic)."""
import contextlib
import copy
import functools
import hashlib
import importlib.util
import inspect
import io
import json
import os
import re
import select
import shlex
import shutil
import signal
import socket
import unittest
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tooling/tests/fixtures/review_history_diagnostic"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


triage_sweep = load("triage_sweep", ROOT / "tooling/ci/triage_sweep.py")
diagnostic = load("review_history_diagnostic", ROOT / "tooling/ci/review_history_diagnostic.py")
API = diagnostic.API_URL


def control():
    return json.loads((FIXTURES / "control.json").read_text(encoding="utf-8"))


def control_gh(data, calls):
    """Serve the control the way `gh` would, for the unchanged reader."""
    repo, pr = data["repository"], data["pr"]

    def gh_text(args, **kwargs):
        calls.append(args)
        if args == ["api", "--paginate", "--slurp", f"repos/{repo}/issues/{pr}/timeline?per_page=100"]:
            return json.dumps(data["rest_timeline_pages"])
        if args == ["api", f"repos/{repo}/pulls/{pr}", "--jq", ".head.sha"]:
            return data["head"] + "\n"
        prefix = f"repos/{repo}/collaborators/"
        if len(args) == 2 and args[1].startswith(prefix) and args[1].endswith("/permission"):
            return json.dumps(data["collaborator_permissions"][args[1][len(prefix):-len("/permission")]])
        assert args[:2] == ["api", "graphql"], args
        fields = dict(arg.split("=", 1) for arg in args if "=" in arg)
        if "IssueComment" in fields["query"]:
            return json.dumps({"data": {"node": data["issue_comment_nodes"][fields["id"]]}})
        pull = {"headRefOid": data["head"]}
        if "reviewThreads" in fields["query"]:
            pull["reviewThreads"] = {"nodes": data["review_threads"],
                                     "pageInfo": {"hasNextPage": False, "endCursor": "R1"}}
        if "timelineItems" in fields["query"]:
            pages = data["graphql_label_pages"]
            index = 0 if "after" not in fields else 1 + [p["pageInfo"]["endCursor"] for p in pages].index(fields["after"])
            pull["timelineItems"] = pages[index]
        return json.dumps({"data": {"repository": {"pullRequest": pull}}})
    return gh_text


class ControlFixtureTest(unittest.TestCase):
    """T001: the synthetic control holds 19 starts and 7 boundaries in both views for the unchanged reader."""

    def test_control_has_nineteen_starts_and_seven_boundaries_in_both_views(self):
        data = control()
        repo, lock = data["repository"], data["lock_label"]
        calls = []
        env = {"BLOCKED_USERS": "", "GITHUB_SERVER_URL": "https://github.com", "HARNESS_SHA": ""}
        with patch.object(triage_sweep, "gh_text", side_effect=control_gh(data, calls)), \
                patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()) as out:
            decides = triage_sweep.decision_checker(repo)
            timeline, threads = triage_sweep.verified_review_history(repo, data["pr"], decides, head=data["head"])
            rest = triage_sweep._label_locks((e for e in timeline if e["event"] == "labeled"), "created_at")
            nodes = [node for page in data["graphql_label_pages"] for node in page["nodes"]]
            graphql = triage_sweep._label_locks(iter(json.loads(json.dumps(nodes))), "createdAt")
            boundaries = {view: triage_sweep.decisive_boundaries(threads, decides, locks)
                          for view, locks in (("rest", rest), ("graphql", graphql))}

        self.assertEqual((len(rest), len(graphql)), (data["expected"]["starts"],) * 2)
        self.assertEqual(sum(e["event"] == "labeled" and e["label"]["name"] == lock for e in timeline), 19)
        self.assertEqual(sum(n["label"]["name"] == lock for n in nodes), 19)
        self.assertEqual(boundaries["rest"], boundaries["graphql"])
        self.assertEqual(len(boundaries["rest"]), data["expected"]["boundaries"])
        # Both views give every boundary the same round start, so the reader read both and completed.
        report = json.loads(out.getvalue().split("Review history: ", 1)[1])
        self.assertEqual(report["coverage"], "complete")
        self.assertEqual(report["labels"]["locks"], 19)
        self.assertEqual(report["timeline"]["locks"], 19)
        self.assertEqual(report["labels"]["pages"], len(data["graphql_label_pages"]))
        self.assertEqual(report["timeline"]["pages"], len(data["rest_timeline_pages"]))
        # The grouped-decision completion is read through the auxiliary reads (Q54) and retires its thread.
        grouped = next(t for t in threads if t["id"] == "PRRT_T08")
        self.assertIn("grouped_completed", grouped)
        self.assertTrue(any("IssueComment" in arg for args in calls for arg in args))
        self.assertTrue(any(args[1].endswith("/permission") for args in calls if len(args) == 2))

    def test_control_uses_synthetic_identities_only(self):
        text = (FIXTURES / "control.json").read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertEqual(data["repository"], "octo/repo")
        self.assertNotIn("PerfectThymeTech", text)
        self.assertNotIn("marvinbuss", text)

    def test_accepted_permissions_table_lists_each_rest_endpoint_once(self):
        table = json.loads((FIXTURES / "accepted_permissions.json").read_text(encoding="utf-8"))
        paths = [entry["path"] for entry in table["endpoints"]]
        self.assertEqual(len(paths), len(set(paths)))
        accepted = {entry["path"]: entry["accepted"] for entry in table["endpoints"]}
        self.assertEqual(accepted["/repos/{owner}/{repo}/collaborators/{username}/permission"], "metadata=read")
        for value in accepted.values():
            for permission_set in value.split(";"):
                for pair in permission_set.split(","):
                    name, level = pair.strip().split("=")
                    self.assertRegex(name, r"^[a-z_]+$")
                    self.assertEqual(level, "read")



def accepted(path):
    """GitHub's documented accepted permission sets for a REST path (fixtures/accepted_permissions.json)."""
    table = json.loads((FIXTURES / "accepted_permissions.json").read_text(encoding="utf-8"))["endpoints"]
    for entry in table:
        pattern = re.sub(r"\\\{[a-z_]+\\\}", "[^/]+", re.escape(entry["path"]))
        if re.fullmatch(pattern, path):
            return entry["accepted"]
    return None


def response(status, data, **headers):
    body = data if isinstance(data, bytes) else json.dumps(data).encode()
    return diagnostic.Response(status, {k.replace("_", "-"): v for k, v in headers.items()}, body)


def control_opener(data, calls):
    """Serve the control over HTTP the way GitHub would, for the transport."""
    repo, pr = data["repository"], data["pr"]

    def opener(method, url, headers, body, timeout):
        calls.append((method, url))
        parts = urlsplit(url)
        path, query = parts.path, dict(parse_qsl(parts.query))
        extra = {"x_accepted_github_permissions": accepted(path)} if accepted(path) else {}
        if method == "GET" and path == f"/repos/{repo}/issues/{pr}/timeline":
            pages = data["rest_timeline_pages"]
            index = int(query.get("page", "1")) - 1
            if index + 1 < len(pages):
                extra["link"] = f'<{parts.scheme}://{parts.netloc}{path}?per_page=100&page={index + 2}>; rel="next"'
            return response(200, pages[index], **extra)
        if method == "GET" and path == f"/repos/{repo}/pulls/{pr}":
            return response(200, data["pull"], **extra)
        prefix = f"/repos/{repo}/collaborators/"
        if method == "GET" and path.startswith(prefix) and path.endswith("/permission"):
            login = path[len(prefix):-len("/permission")]
            permission = data["collaborator_permissions"].get(login)
            return response(200, permission, **extra) if permission else response(404, {"message": "Not Found"})
        assert (method, path) == ("POST", "/graphql"), (method, url)
        request = json.loads(body)
        query, variables = request["query"], request.get("variables", {})
        if "IssueComment" in query:
            return response(200, {"data": {"node": data["issue_comment_nodes"][variables["id"]]}})
        pull = {"headRefOid": data["head"]}
        if "reviewThreads" in query:
            pull["reviewThreads"] = {"nodes": data["review_threads"],
                                     "pageInfo": {"hasNextPage": False, "endCursor": "R1"}}
        if "timelineItems" in query:
            pages = data["graphql_label_pages"]
            after = variables.get("after")
            index = 0 if after is None else 1 + [p["pageInfo"]["endCursor"] for p in pages].index(after)
            pull["timelineItems"] = pages[index]
        return response(200, {"data": {"repository": {"pullRequest": pull}}})
    return opener


class RefusingOpener:
    """Fails the test if the transport sends anything."""

    def __init__(self, test):
        self.test, self.calls = test, []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append((method, url))
        self.test.fail(f"sent a refused request: {method} {url}")


def run_reader(transport, data, stage="sweep"):
    """Run the unchanged sweep reader against the transport; return its timeline, threads and report."""
    transport.begin_stage(stage)
    env = {"BLOCKED_USERS": "", "GITHUB_SERVER_URL": "https://github.com", "HARNESS_SHA": ""}
    with patch.object(triage_sweep, "gh_text", side_effect=transport.gh_text), patch.dict(os.environ, env), \
            contextlib.redirect_stdout(io.StringIO()) as out:
        decides = triage_sweep.decision_checker(data["repository"])
        timeline, threads = triage_sweep.verified_review_history(data["repository"], data["pr"], decides,
                                                                 head=data["head"])
    return timeline, threads, json.loads(out.getvalue().split("Review history: ", 1)[1])


# The variables the unchanged readers send for the test repository and PR (E5033014454).
BOUND = {"owner": "octo", "name": "repo", "pr": 14}
# The IssueComment lookup `original_response` sends for a grouped decision (E5033704716).
ISSUE_COMMENT_QUERY = re.search(r'query = """(.*?)"""', inspect.getsource(triage_sweep.original_response), re.S)[1]


def precheck_queries():
    """Every GraphQL document in the pre-check script, with its `COMMENT_FIELDS` filled in (E5033704716)."""
    script = diagnostic.step_script((ROOT / diagnostic.PRECHECK_LOCK).read_text(encoding="utf-8"))
    fields = re.search(r'const COMMENT_FIELDS = "([^"]*)";', script)[1]
    return [document.replace("${COMMENT_FIELDS}", fields) for document in re.findall(r"`(query\(.*?)`", script, re.S)]


class TransportTest(unittest.TestCase):
    """T002: the read-only transport (contracts/transport.md)."""

    REPO, PR = "octo/repo", 14

    def transport(self, opener=None):
        return diagnostic.Transport(self.REPO, self.PR, opener=opener or RefusingOpener(self))

    def test_unchanged_reader_reads_the_control_through_the_transport(self):
        data, calls = control(), []
        transport = self.transport(control_opener(data, calls))
        timeline, threads, report = run_reader(transport, data)
        self.assertEqual(report["coverage"], "complete")
        self.assertEqual((report["timeline"]["locks"], report["labels"]["locks"]), (19, 19))
        rest, graphql = transport.views["sweep", "rest"], transport.views["sweep", "graphql"]
        self.assertEqual((rest.read, rest.pages, rest.complete, rest.faults), (True, 2, True, set()))
        self.assertEqual((graphql.read, graphql.pages, graphql.complete, graphql.faults), (True, 2, True, set()))
        self.assertEqual(transport.faults, [])
        tags = {(r.stage, r.view, r.purpose) for r in transport.records}
        self.assertIn(("sweep", "rest", "reader"), tags)
        self.assertIn(("sweep", "graphql", "reader"), tags)
        self.assertIn(("sweep", None, "auxiliary"), tags)
        self.assertEqual([r.page for r in transport.records if r.view == "rest"], [1, 2])
        self.assertTrue(all(method in ("GET", "POST") for method, _ in calls))
        self.assertIn("grouped_completed", next(t for t in threads if t["id"] == "PRRT_T08"))

    def test_state_changing_and_off_list_requests_are_refused_before_sending(self):
        opener = RefusingOpener(self)
        transport = self.transport(opener)
        timeline = f"{API}/repos/{self.REPO}/issues/{self.PR}/timeline"
        query = json.dumps({"query": "query { viewer { login } }"}).encode()
        cases = [
            ("PUT", f"{API}/repos/{self.REPO}/pulls/{self.PR}/merge", None),
            ("PATCH", f"{API}/repos/{self.REPO}/pulls/{self.PR}", b"{}"),
            ("DELETE", f"{API}/repos/{self.REPO}/issues/{self.PR}/labels/x", None),
            ("POST", f"{API}/repos/{self.REPO}/issues/{self.PR}/comments", b"{}"),
            ("POST", f"{API}/repos/{self.REPO}/dispatches", b"{}"),
            ("GET", f"{API}/repos/{self.REPO}/contents/README.md", None),
            ("GET", f"{API}/repos/other/repo/issues/{self.PR}/timeline", None),
            ("GET", f"{API}/repos/{self.REPO}/issues/15/timeline", None),
            ("GET", timeline, b"{}"),
            ("GET", timeline.replace("https://api.github.com", "https://evil.example"), None),
            ("GET", timeline.replace("https://", "http://"), None),
            ("GET", timeline.replace("api.github.com", "api.github.com:8443"), None),
            ("GET", timeline.replace("https://", "https://user:pw@"), None),
            ("POST", f"{API}/graphql?x=1", query),
        ]
        documents = [
            "mutation { addComment(input: {}) { clientMutationId } }",
            "subscription { x }",
            "query A { a } query B { b }",
            "query A { a } mutation B { b }",
            "{ a } fragment F on X { y }",
            'query { a(note: "mutation") } # a mutation in a comment is fine\n',
            "query { a",
            "",
        ]
        for method, url, body in cases:
            with self.subTest(method=method, url=url), self.assertRaises(diagnostic.Refused):
                transport.send(method, url, body, purpose="reader")
        for document in documents:
            body = json.dumps({"query": document}).encode()
            if "fine" in document:
                self.assertEqual(diagnostic.check_graphql(body)["query"], document)
                continue
            with self.subTest(document=document), self.assertRaises(diagnostic.Refused):
                transport.send("POST", f"{API}/graphql", body, purpose="reader")
        for body in (b"not json", b"[]", json.dumps({"query": "{ a }", "operationName": "x"}).encode(),
                     json.dumps({"query": "{ a }", "variables": []}).encode()):
            with self.subTest(body=body), self.assertRaises(diagnostic.Refused):
                transport.send("POST", f"{API}/graphql", body, purpose="reader")
        self.assertEqual(opener.calls, [])

    def test_gh_non_api_subcommands_and_write_flags_are_refused(self):
        opener = RefusingOpener(self)
        transport = self.transport(opener)
        path = f"repos/{self.REPO}/pulls/{self.PR}"
        for args in (["pr", "merge", "14"], ["label", "add"], ["workflow", "run", "x"], [],
                     ["api", "-X", "POST", path], ["api", "--method", "PATCH", path], ["api", "--input", "f", path],
                     ["api", "-f", "title=x", path], ["api", "-F", "draft=true", path], ["api", "--hostname", "h", path],
                     ["api", "-H", "X: y", path], ["api", path, "--jq", ".title"], ["api", path, "--jq", ".head.sha", "--paginate"],
                     ["api", f"repos/{self.REPO}/issues/15", "--jq", ".head.sha"], ["api", "--slurp", path],
                     ["api", "graphql", "-F", "query=@file"], ["api", "graphql", "-f", "query=mutation { a }"],
                     ["api", path, "extra"]):
            with self.subTest(args=args), self.assertRaises(diagnostic.Refused):
                transport.gh_text(args)
        self.assertEqual(opener.calls, [])

    def test_an_explicit_method_on_graphql_is_refused_before_sending(self):
        # E5033496920: GraphQL goes only as POST, so `-X`/`--method` on it would be silently ignored otherwise.
        fields = ["-f", f"query={triage_sweep.LABELS_QUERY}", "-f", "owner=octo", "-f", "name=repo", "-F", "pr=14"]
        for flag in ("-X", "--method"):
            for value in ("GET", "get", "POST"):
                for where, args in (("first", ["api", "graphql", flag, value, *fields]),
                                    ("last", ["api", "graphql", *fields, flag, value])):
                    opener = RefusingOpener(self)
                    transport = self.transport(opener)
                    transport.begin_stage("gates")
                    with self.subTest(flag=flag, value=value, where=where):
                        with self.assertRaises(diagnostic.Refused):
                            transport.gh_text(args)
                        self.assertEqual((opener.calls, transport.records), ([], []))
        # Controls: implicit GraphQL is sent as POST, and an explicit GET still reads an allowed REST path.
        data, calls = control(), []
        transport = self.transport(control_opener(data, calls))
        transport.begin_stage("gates")
        labels = json.loads(transport.gh_text(["api", "graphql", *fields]))
        self.assertIn("timelineItems", labels["data"]["repository"]["pullRequest"])
        for flag in ("-X", "--method"):
            with self.subTest(control=flag):
                pull = json.loads(transport.gh_text(["api", flag, "GET", f"repos/{self.REPO}/pulls/{self.PR}"]))
                self.assertEqual(pull["head"]["sha"], data["head"])
                self.assertEqual(transport.gh_text(["api", flag, "GET", f"repos/{self.REPO}/pulls/{self.PR}",
                                                    "--jq", ".head.sha"]), data["head"] + "\n")
        self.assertEqual([method for method, _ in calls], ["POST", "GET", "GET", "GET", "GET"])

    def test_redirect_off_host_is_refused_before_the_second_send(self):
        calls = []

        def opener(method, url, headers, body, timeout):
            calls.append(url)
            return response(302, b"", location="https://evil.example/x")

        transport = self.transport(opener)
        with self.assertRaises(diagnostic.Refused):
            transport.send("GET", f"{API}/repos/{self.REPO}/pulls/{self.PR}", purpose="reader")
        self.assertEqual(len(calls), 1)

    def test_same_host_redirect_is_refused_without_resending(self):
        for status in (301, 302, 303, 307, 308):
            for location in (f"{API}/repos/{self.REPO}/pulls/{self.PR}/files", None):
                calls = []

                def opener(method, url, headers, body, timeout, location=location, status=status):
                    calls.append(url)
                    return response(status, b"", **({"location": location} if location else {}))

                transport = self.transport(opener)
                with self.subTest(status=status, location=location), self.assertRaises(diagnostic.Refused):
                    transport.send("GET", f"{API}/repos/{self.REPO}/pulls/{self.PR}", purpose="reader")
                self.assertEqual(calls, [f"{API}/repos/{self.REPO}/pulls/{self.PR}"])

    def test_jq_head_sha_returns_the_raw_sha(self):
        data, calls = control(), []
        transport = self.transport(control_opener(data, calls))
        transport.begin_stage("gates")
        self.assertEqual(transport.gh_text(["api", f"repos/{self.REPO}/pulls/{self.PR}", "--jq", ".head.sha"]),
                         data["head"] + "\n")

    def label_pages(self, *pages):
        served = iter(pages)

        def opener(method, url, headers, body, timeout):
            nodes, more, cursor = next(served)
            info = {"hasNextPage": more}
            if cursor is not ...:
                info["endCursor"] = cursor
            page = {"nodes": nodes, "pageInfo": info}
            return response(200, {"data": {"repository": {"pullRequest": {"headRefOid": "a" * 40,
                                                                         "timelineItems": page}}}})
        transport = self.transport(opener)
        transport.begin_stage("gates")
        for _ in pages:
            transport.graphql(triage_sweep.LABELS_QUERY, BOUND, purpose="reader", view="graphql")
        return transport.views["gates", "graphql"]

    def test_graphql_label_pages_complete_and_partial(self):
        node = {"id": "LE_1", "createdAt": "2000-01-01T00:00:00Z", "label": {"name": "x"}}
        empty = self.label_pages(([], False, ...))
        self.assertEqual((empty.complete, empty.faults), (True, set()))
        cases = {
            "missing cursor with another page": [([node], True, ...)],
            "empty cursor with another page": [([node], True, "")],
            "repeated cursor with another page": [([node], True, "c1"), ([node], True, "c1")],
            "repeated cursor on the last page": [([node], True, "c1"), ([node], False, "c1")],
            "empty page after another": [([node], True, "c1"), ([], False, "c2")],
        }
        for name, pages in cases.items():
            with self.subTest(name):
                view = self.label_pages(*pages)
                self.assertIn("partial", view.faults)
                self.assertFalse(view.complete)
        two = self.label_pages(([node], True, "c1"), ([node], False, None))
        self.assertEqual((two.complete, two.pages), (True, 2))

    def test_malformed_graphql_cursors_never_raise(self):
        # A cursor that isn't a string is a partial page when another page exists; the last page ends the view
        # whatever its cursor, which can't repeat an earlier one (Q34, Q40).
        node = {"id": "LE_1", "createdAt": "2000-01-01T00:00:00Z", "label": {"name": "x"}}
        for cursor in (["c1"], {"c": 1}, 5, True):
            for pages in ([([node], True, cursor)], [([node], True, "c1"), ([node], True, cursor)]):
                with self.subTest(cursor=cursor, pages=len(pages), more=True):
                    view = self.label_pages(*pages)
                    self.assertIn("partial", view.faults)
                    self.assertFalse(view.complete)
            for pages in ([([node], False, cursor)], [([node], True, "c1"), ([node], False, cursor)]):
                with self.subTest(cursor=cursor, pages=len(pages), more=False):
                    view = self.label_pages(*pages)
                    self.assertEqual((view.complete, view.faults), (True, set()))

    def test_graphql_requests_name_this_repository_and_pr_or_refuse_before_sending(self):
        # E5033014454: the operation kind isn't enough; a reader query must read this repository's PR.
        pull = "query($owner: String!, $name: String!, $pr: Int!) { repository(owner: $owner, name: $name) { %s } }"
        # A reviewed reader shape (E5033704716), so only the target decides these cases.
        head = " ".join(triage_sweep.LABELS_QUERY.split())
        node = "query($id: ID!) { node(id: $id) { %s } }"
        cases = {
            "another owner": (triage_sweep.LABELS_QUERY, dict(BOUND, owner="other")),
            "another repository": (triage_sweep.THREADS_QUERY, dict(BOUND, name="other")),
            "another PR": (triage_sweep.LOCK_EVENTS_QUERY, dict(BOUND, pr=15)),
            "PR as a string": (triage_sweep.LABELS_QUERY, dict(BOUND, pr="14")),
            "PR as a boolean": (head, dict(BOUND, pr=True)),
            "PR as a float": (head, dict(BOUND, pr=14.0)),
            "owner in another case": (head, dict(BOUND, owner="Octo")),
            "missing PR": (head, {"owner": "octo", "name": "repo"}),
            "no variables": (head, None),
            "an extra variable": (head, dict(BOUND, other="x")),
            "a cursor that isn't a string": (triage_sweep.LABELS_QUERY, dict(BOUND, after=5)),
            "literal target": ('query { repository(owner: "octo", name: "repo") { pullRequest(number: 14) '
                               '{ headRefOid } } }', None),
            "literal PR": (pull % "pullRequest(number: 15) { headRefOid }", BOUND),
            "swapped variables": (head.replace("owner: $owner, name: $name", "owner: $name, name: $owner"), BOUND),
            "aliased root": (head.replace("{ repository", "{ r: repository"), BOUND),
            "a second root field": (head[:-1] + "viewer { login } }", BOUND),
            "a foreign second root": (head[:-1] + 'o: repository(owner: "x", name: "y") { id } }', BOUND),
            "viewer only": ("query { viewer { login } }", None),
            "a second PR": (pull % "pullRequest(number: $pr) { id } o: pullRequest(number: 15) { id }", BOUND),
            "a repository field beside the PR": (pull % "pullRequest(number: $pr) { id } issues(first: 1) { totalCount }",
                                                 BOUND),
            "a nested PR lookup": (pull % "pullRequest(number: $pr) { repository { pullRequest(number: 15) { id } } }",
                                   BOUND),
            "a foreign fragment": (pull % "pullRequest(number: $pr) { timelineItems(first: 1) { nodes { "
                                   "... on CrossReferencedEvent { source { ... on PullRequest { body } } } } } }", BOUND),
            "a directive": (pull % "pullRequest(number: $pr) @include(if: true) { id }", BOUND),
            "a fragment spread": (pull % "pullRequest(number: $pr) { ...F }", BOUND),
            "an unread thread": (triage_sweep.COMMENTS_QUERY, {"id": "PRRT_other"}),
            "an unread comment": (ISSUE_COMMENT_QUERY, {"id": "IC_other"}),
            "a node of another type": (node % "... on PullRequest { body }", {"id": "PR_other"}),
            "a node without a fragment": (node % "id", {"id": "PRRT_other"}),
            "a literal node": ('query { node(id: "PRRT_other") { ... on PullRequestReviewThread { id } } }', None),
            "unread actors": (diagnostic.ACTOR_QUERY, {"ids": ["LE_other"]}),
            "a changed actor query": (diagnostic.ACTOR_QUERY.replace("{ id }", "{ id login }"), {"ids": ["LE_other"]}),
        }
        for name, (document, variables) in cases.items():
            with self.subTest(name):
                opener = RefusingOpener(self)
                transport = self.transport(opener)
                transport.begin_stage("gates")
                with self.assertRaises(diagnostic.Refused):
                    transport.graphql(document, variables, purpose="reader", view="graphql")
                self.assertEqual((opener.calls, transport.records), ([], []))

    def test_node_lookups_take_only_ids_this_stage_read(self):
        # E5033014454: the readers' node lookups and the actor query stay within what the stage already read.
        data = control()
        transport = self.transport(control_opener(data, []))
        _, threads, report = run_reader(transport, data)
        self.assertEqual(report["coverage"], "complete")
        url = f"{API}/graphql"
        labels = sorted(label_actors(data))
        read = [
            (triage_sweep.COMMENTS_QUERY, {"id": threads[0]["id"], "after": "c1"}),
            (ISSUE_COMMENT_QUERY, {"id": "IC_9401"}),
            (diagnostic.ACTOR_QUERY, {"ids": labels}),
            (triage_sweep.LOCK_EVENTS_QUERY, BOUND),
        ]
        for document, variables in read:
            body = json.dumps({"query": document, "variables": variables}).encode()
            with self.subTest(document=document[:40], stage="sweep"):
                self.assertEqual(transport.route("POST", url, body), "/graphql")
        too_many = {"ids": [f"LE_{n}" for n in range(diagnostic.ACTOR_BATCH + 1)]}
        for variables in ({"ids": []}, {"ids": labels[:1] * 2}, {"ids": [labels[0], 5]}, too_many,
                          {"ids": labels[:1], "after": "c1"}, {"ids": labels[0]}):
            body = json.dumps({"query": diagnostic.ACTOR_QUERY, "variables": variables}).encode()
            with self.subTest(actors=variables), self.assertRaises(diagnostic.Refused):
                transport.route("POST", url, body)
        # Another stage hasn't read those IDs yet, so the same lookups refuse there.
        transport.begin_stage("gates")
        for document, variables in read[:3]:
            body = json.dumps({"query": document, "variables": variables}).encode()
            with self.subTest(document=document[:40], stage="gates"), self.assertRaises(diagnostic.Refused):
                transport.route("POST", url, body)

    def test_reviewed_shapes_are_exactly_the_readers_queries(self):
        # E5033704716: the reviewed shapes stay in step with what the unchanged readers send, and nothing more.
        sweep = [triage_sweep.THREADS_QUERY, triage_sweep.COMMENTS_QUERY, triage_sweep.LABELS_QUERY,
                 triage_sweep.LOCK_EVENTS_QUERY, ISSUE_COMMENT_QUERY]
        precheck = precheck_queries()
        self.assertEqual(len(precheck), 4)
        shapes = [diagnostic.graphql_root(document) for document in sweep + precheck]
        for shape in shapes:
            self.assertIn(shape, diagnostic.READER_SHAPES)
        for shape in diagnostic.READER_SHAPES:
            self.assertIn(shape, shapes)

    def test_graphql_requests_outside_the_reviewed_shapes_refuse_before_sending(self):
        # E5033704716: a bound target isn't enough; fields, arguments and fragments must be a reader's own.
        data, calls = control(), []
        transport = self.transport(control_opener(data, calls))
        _, threads, report = run_reader(transport, data)
        self.assertEqual(report["coverage"], "complete")
        thread = {"id": threads[0]["id"]}
        comment = {"id": "IC_9401"}

        def variables(document):
            if "$owner" in document:
                return BOUND
            return thread if "PullRequestReviewThread" in document else comment
        # Positive controls: every reader's own document, with this stage's IDs, still passes.
        readers = [triage_sweep.THREADS_QUERY, triage_sweep.COMMENTS_QUERY, triage_sweep.LABELS_QUERY,
                   triage_sweep.LOCK_EVENTS_QUERY, ISSUE_COMMENT_QUERY, *precheck_queries()]
        for document in readers:
            with self.subTest(control=" ".join(document.split())[:60]):
                body = json.dumps({"query": document, "variables": variables(document)}).encode()
                self.assertEqual(transport.route("POST", f"{API}/graphql", body), "/graphql")
        labels, locks = triage_sweep.LABELS_QUERY, triage_sweep.LOCK_EVENTS_QUERY
        threads_query, comments = triage_sweep.THREADS_QUERY, triage_sweep.COMMENTS_QUERY
        cases = {
            "an unrelated PR field": (labels, "headRefOid", "headRefOid body"),
            "a related object": (labels, "headRefOid", "headRefOid headRepository { nameWithOwner }"),
            "the PR's own comments": (labels, "headRefOid", "headRefOid comments(first: 100) { nodes { body } }"),
            "another event type": (labels, "[LABELED_EVENT]", "[CROSS_REFERENCED_EVENT]"),
            "an added event type": (labels, "[LABELED_EVENT]", "[LABELED_EVENT, CLOSED_EVENT]"),
            "no event filter": (labels, "itemTypes: [LABELED_EVENT], ", ""),
            "another page size": (labels, "first: 100", "first: 1"),
            "from the end": (labels, "first: 100", "last: 100"),
            "an extra connection argument": (labels, "after: $after)", 'after: $after, since: "2000-01-01T00:00:00Z")'),
            "a literal cursor": (labels, "after: $after)", 'after: "c1")'),
            "another fragment": (locks, "... on UnlabeledEvent", "... on ClosedEvent"),
            "a fragment field": (locks, "__typename", "__typename ... on CrossReferencedEvent { id }"),
            "another thread page size": (threads_query, "reviewThreads(first: 50", "reviewThreads(first: 100"),
            "a thread's PR": (threads_query, "path isResolved", "path pullRequest { body } isResolved"),
            "a comment field": (threads_query, "isMinimized body", "isMinimized body minimizedReason"),
            "a changed alias": (threads_query, "databaseId: fullDatabaseId", "databaseId: id"),
            "a later comment page from the end": (comments, "first: 100, after: $after", "last: 100, after: $after"),
            "a comment's issue": (ISSUE_COMMENT_QUERY, "body author", "body issue { title } author"),
            "comment reactions": (ISSUE_COMMENT_QUERY, "body author", "body reactions(first: 1) { totalCount } author"),
        }
        for name, (document, old, new) in cases.items():
            with self.subTest(name):
                changed = document.replace(old, new)
                self.assertNotEqual(changed, document)
                sent, records = len(calls), len(transport.records)
                with self.assertRaises(diagnostic.Refused):
                    transport.graphql(changed, variables(document), purpose="reader", view="graphql")
                self.assertEqual((len(calls), len(transport.records)), (sent, records))

    def rest_transport(self, pages):
        served = iter(pages)

        def opener(method, url, headers, body, timeout):
            data, following = next(served)
            extra = {"link": f'<{following}>; rel="next"'} if following else {}
            return response(200, data, **extra)
        transport = self.transport(opener)
        transport.begin_stage("gates")
        return transport

    def test_rest_partial_pages_are_faults(self):
        url = f"{API}/repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"
        event = {"id": 1, "event": "labeled"}
        cases = {
            "repeated next URL": [([event], url + "&page=2"), ([event], url + "&page=2")],
            "non-list page": [({"message": "x"}, None)],
            "empty page followed by another": [([], url + "&page=2")],
            "next link on another path": [([event], f"{API}/repos/{self.REPO}/issues/{self.PR}/comments")],
            # A continuation keeps the requested query and only advances `page` by one (R8).
            "next link adding a filter": [([event], url + "&page=2&event=labeled")],
            "next link changing the page size": [([event], url.replace("per_page=100", "per_page=1") + "&page=2")],
            "next link dropping the query": [([event], url.split("?")[0] + "?page=2")],
            "next link skipping a page": [([event], url + "&page=3")],
            "next link going back a page": [([event], url + "&page=2"), ([event], url + "&page=1")],
            "next link with a repeated page": [([event], url + "&page=2&page=2")],
            "next link with a non-numeric page": [([event], url + "&page=two")],
            "next link with a padded page": [([event], url + "&page=02")],
            "next link with a fragment": [([event], url + "&page=2#x")],
        }
        for name, pages in cases.items():
            with self.subTest(name):
                transport = self.rest_transport(pages)
                with self.assertRaises(subprocess.CalledProcessError):
                    transport.gh_text(["api", "--paginate", "--slurp", f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"])
                view = transport.views["gates", "rest"]
                self.assertIn("partial", view.faults)
                self.assertFalse(view.complete)
        for name, links in {"appended page": (url + "&page=2", url + "&page=3"),
                            "reordered query": (url.split("?")[0] + "?page=2&per_page=100", url + "&page=3"),
                            "relative link": (f"/repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100&page=2",
                                              url + "&page=3")}.items():
            with self.subTest(name):
                transport = self.rest_transport([([event], links[0]), ([dict(event, id=2)], links[1]),
                                                 ([dict(event, id=3)], None)])
                pages = json.loads(transport.gh_text(["api", "--paginate", "--slurp", f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"]))
                self.assertEqual(len(pages), 3)
                self.assertTrue(transport.views["gates", "rest"].complete)

    def test_an_advertised_later_page_without_a_usable_next_link_is_partial(self):
        # E5031496334: only a `Link` header with no `next` in any form and no `last` page beyond this one is exhaustion.
        url = f"{API}/repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"
        endpoint = f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"
        event = {"id": 1, "event": "labeled"}

        def served(*links):
            pages = iter(links)

            def opener(method, url, headers, body, timeout):
                link = next(pages)
                return response(200, [event], **({"link": link} if link else {}))
            transport = self.transport(opener)
            transport.begin_stage("gates")
            return transport
        partial = {"last page later": (f'<{url}&page=3>; rel="last"',),
                   "last page later after a next": (f'<{url}&page=2>; rel="next"', f'<{url}&page=3>; rel="last"'),
                   "unreadable last page": (f'<{url}&page=02>; rel="last"',),
                   "last page without a target": ('rel="last"',),
                   "unquoted next": (f'<{url}&page=2>; rel=next',),
                   "next among other relations": (f'<{url}&page=2>; rel="next last"',),
                   "upper-case next": (f'<{url}&page=2>; rel="NEXT"',)}
        for name, links in partial.items():
            with self.subTest(name):
                transport = served(*links)
                with self.assertRaises(subprocess.CalledProcessError):
                    transport.gh_text(["api", "--paginate", "--slurp", endpoint])
                view = transport.views["gates", "rest"]
                self.assertIn("partial", view.faults)
                self.assertFalse(view.complete)
                self.assertEqual(view.pages, len(links) - 1)
        exhausted = {"no link": (None,),
                     "first and prev only": (f'<{url}&page=2>; rel="next"', f'<{url}&page=1>; rel="prev", <{url}&page=1>; rel="first"'),
                     "last is this page": (f'<{url}&page=2>; rel="next", <{url}&page=2>; rel="last"',
                                           f'<{url}&page=1>; rel="prev", <{url}&page=2>; rel="last"'),
                     "last without a page": (f'<{url}>; rel="last"',)}
        for name, links in exhausted.items():
            with self.subTest(name):
                transport = served(*links)
                pages = json.loads(transport.gh_text(["api", "--paginate", "--slurp", endpoint]))
                view = transport.views["gates", "rest"]
                self.assertEqual((len(pages), view.pages, view.complete, view.faults), (len(links), len(links), True, set()))

    def test_an_unparseable_link_target_is_partial_and_sends_nothing_more(self):
        # E5037302323: a `next` or `last` target the URL parser rejects is an unusable continuation, never an error.
        endpoint = f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"
        path = f"/repos/{self.REPO}/issues/{self.PR}/timeline"
        for target in UNPARSEABLE_TARGETS:
            for rel, recorded in (("next", 1), ("last", 0)):
                with self.subTest(target=target, rel=rel):
                    sent = []

                    def opener(method, url, headers, body, timeout, rel=rel, target=target):
                        sent.append(url)
                        return response(200, [{"id": 1, "event": "labeled"}], link=f'<{target}>; rel="{rel}"')
                    transport = self.transport(opener)
                    transport.begin_stage("gates")
                    with self.assertRaises(subprocess.CalledProcessError):
                        transport.gh_text(["api", "--paginate", "--slurp", endpoint])
                    view = transport.views["gates", "rest"]
                    self.assertEqual((view.faults, view.complete, view.pages), ({"partial"}, False, recorded))
                    self.assertEqual(sent, [f"{API}/{endpoint}"])
                    self.assertEqual([f["path"] for f in transport.faults if f["kind"] == "partial"], [path])

    def test_every_link_field_on_the_wire_counts_toward_the_continuation(self):
        # E5038142910: HTTP lets a `Link` list span several field lines; an unrelated relation in a later line can't
        # hide an earlier `next`, so the listing is read on, and a fault on that page leaves the view incomplete.
        endpoint = f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"
        url = f"{API}/{endpoint}"
        event = {"id": 1, "event": "labeled"}
        following, first, prev = (f'<{url}&page=2>; rel="next"', f'<{url}&page=1>; rel="first"',
                                  f'<{url}&page=1>; rel="prev"')

        def served(*pages):
            sent, fields = [], iter(pages)

            def opener(method, url, headers, body, timeout):
                sent.append(url)
                found = next(fields)
                if found is None:
                    return wire(502, {"message": "bad gateway"})
                return wire(200, [dict(event, id=len(sent))], *(("Link", value) for value in found))
            transport = self.transport(opener)
            transport.begin_stage("gates")
            return transport, sent
        read_on = {"next, then an unrelated field": ((following, first), ()),
                   "an unrelated field, then next": ((first, following), ()),
                   "next and last in separate fields": ((following, f'<{url}&page=2>; rel="last"'), ()),
                   "one field": ((f"{following}, {first}",), ()),
                   "exhausted across two fields": ((following,), (prev, first))}
        for name, pages in read_on.items():
            with self.subTest(name):
                transport, sent = served(*pages)
                listed = json.loads(transport.gh_text(["api", "--paginate", "--slurp", endpoint]))
                view = transport.views["gates", "rest"]
                self.assertEqual((len(listed), view.pages, view.complete, view.faults), (2, 2, True, set()))
                self.assertEqual(sent, [url, f"{url}&page=2"])
        for name, fields in {"next, then an unrelated field": (following, first),
                             "an unrelated field, then next": (first, following)}.items():
            with self.subTest(name, page2="fault"):
                transport, sent = served(fields, None)
                with self.assertRaises(subprocess.CalledProcessError):
                    transport.gh_text(["api", "--paginate", "--slurp", endpoint])
                view = transport.views["gates", "rest"]
                self.assertFalse(view.complete)
                self.assertEqual((view.pages, view.faults, sent), (1, {"unavailable"}, [url, f"{url}&page=2"]))
        with self.subTest("a later page in a separate field without a usable next"):
            transport, sent = served((first, f'<{url}&page=3>; rel="last"'))
            with self.assertRaises(subprocess.CalledProcessError):
                transport.gh_text(["api", "--paginate", "--slurp", endpoint])
            view = transport.views["gates", "rest"]
            self.assertEqual((view.complete, view.pages, view.faults, sent), (False, 0, {"partial"}, [url]))

    def test_http_errors_reach_the_reader_as_gh_failures_and_are_recorded(self):
        transport = self.transport(lambda *a: response(404, {"message": "Not Found"}))
        transport.begin_stage("gates")
        with self.assertRaises(subprocess.CalledProcessError):
            transport.gh_text(["api", f"repos/{self.REPO}/collaborators/someone/permission"])
        self.assertEqual([(f["purpose"], f["kind"]) for f in transport.faults], [("auxiliary", "access")])



NOW = 946_900_000.0  # 2000-01-03T11:46:40Z; any fixed time works with the fake clock.


def utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Clock:
    def __init__(self, now=NOW):
        self.now = now

    def __call__(self):
        return self.now


class CapOpener:
    """Serves the opening reads and a paged timeline, with rate-limit headers that fall by `step` per call."""

    def __init__(self, *, created=NOW, limits=(5000, 5000), remaining=None, step=(1, 1), pages=1, slow=False,
                 rate_status=200, rate_body=None, run_body=None, headers=True):
        self.calls, self.created, self.slow, self.pages, self.step = [], created, slow, pages, dict(zip(("core", "graphql"), step))
        self.limit = dict(zip(("core", "graphql"), limits))
        self.remaining = dict(zip(("core", "graphql"), remaining or limits))
        self.rate_status, self.rate_body, self.run_body, self.headers = rate_status, rate_body, run_body, headers

    def rate(self, api):
        self.remaining[api] -= self.step[api]
        if not self.headers:
            return {}
        return {"x_ratelimit_remaining": str(self.remaining[api]), "x_ratelimit_limit": str(self.limit[api])}

    def __call__(self, method, url, headers, body, timeout):
        parts = urlsplit(url)
        self.calls.append((parts.path, timeout))
        if parts.path == "/rate_limit":
            body = self.rate_body or {"resources": {api: {"remaining": self.remaining[api], "limit": self.limit[api]}
                                                    for api in ("core", "graphql")}}
            return response(self.rate_status, body)
        if parts.path == "/repos/octo/repo/actions/runs/7":
            body = self.run_body if self.run_body is not None else {"created_at": utc(self.created), "run_number": 3}
            return response(200, body, **self.rate("core"))
        if self.slow:
            raise TimeoutError
        if parts.path == "/graphql":
            return response(200, {"data": {"viewer": {"login": "x"}}}, **self.rate("graphql"))
        if parts.path.endswith("/timeline"):
            index = int(dict(parse_qsl(parts.query)).get("page", "1")) - 1
            extra = {"link": f'<{API}{parts.path}?per_page=100&page={index + 2}>; rel="next"'} if index + 1 < self.pages else {}
            return response(200, [{"id": index, "event": "subscribed"}], **extra, **self.rate("core"))
        return response(200, {"head": {"sha": "a" * 40}}, **self.rate("core"))


class CapsTest(unittest.TestCase):
    """T003: FR-006 caps, timeouts and the rate-limit reserve (contracts/transport.md, research.md R8)."""

    HEAD = ["api", "repos/octo/repo/pulls/14", "--jq", ".head.sha"]
    TIMELINE = ["api", "--paginate", "--slurp", "repos/octo/repo/issues/14/timeline?per_page=100"]

    def started(self, clock=None, **kwargs):
        opener = CapOpener(**kwargs)
        transport = diagnostic.Transport("octo/repo", 14, opener=opener, budget=diagnostic.Budget(clock or Clock()))
        transport.start_run(7)
        return transport, opener

    def sent(self, opener):
        return [path for path, _ in opener.calls[2:]]

    def test_rate_limit_and_run_record_are_the_first_two_requests(self):
        opener = CapOpener()
        transport = diagnostic.Transport("octo/repo", 14, opener=opener, budget=diagnostic.Budget(Clock()))
        for args in (self.HEAD, self.TIMELINE):
            with self.assertRaises(diagnostic.Refused):
                transport.gh_text(args)
        with self.assertRaises(diagnostic.Refused):
            transport.send("GET", f"{API}/repos/octo/repo/actions/runs/7", purpose="diagnostic")
        self.assertEqual(opener.calls, [])
        run = transport.start_run(7)
        self.assertEqual([path for path, _ in opener.calls], ["/rate_limit", "/repos/octo/repo/actions/runs/7"])
        self.assertEqual(run["run_number"], 3)
        transport.begin_stage("gates")
        self.assertEqual(transport.gh_text(self.HEAD), "a" * 40 + "\n")

    def test_unreadable_or_low_opening_reads_end_the_run(self):
        cases = [
            ({"rate_status": 404}, "visibility uncertain"),
            ({"rate_body": {"resources": {"core": {"remaining": 9, "limit": 10}}}}, "visibility uncertain"),
            ({"rate_body": {"resources": {"core": {"remaining": "x", "limit": 10}, "graphql": {}}}}, "visibility uncertain"),
            ({"limits": (5000, 5000), "remaining": (2000, 5000)}, "rate limit reserve"),
            ({"limits": (5000, 5000), "remaining": (5000, 2000)}, "rate limit reserve"),
            ({"run_body": {"run_number": 3}}, "run values missing"),
            ({"run_body": {"created_at": "yesterday"}}, "run values missing"),
            ({"headers": False}, "visibility uncertain"),
        ]
        for kwargs, reason in cases:
            with self.subTest(kwargs=kwargs):
                opener = CapOpener(**kwargs)
                transport = diagnostic.Transport("octo/repo", 14, opener=opener, budget=diagnostic.Budget(Clock()))
                with self.assertRaises(diagnostic.Stop) as stop:
                    transport.start_run(7)
                self.assertEqual((stop.exception.reason, stop.exception.scope), (reason, "run"))
                self.assertLessEqual(len(opener.calls), 2)

    def test_page_cap_stops_at_twenty_pages(self):
        transport, opener = self.started(pages=25)
        transport.begin_stage("gates")
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.TIMELINE)
        self.assertEqual(stop.exception.reason, "page cap")
        self.assertEqual(len(self.sent(opener)), diagnostic.PAGE_CAP)
        self.assertEqual(transport.views["gates", "rest"].pages, diagnostic.PAGE_CAP)

    def test_stage_request_cap_stops_at_sixty_requests(self):
        transport, opener = self.started()
        transport.begin_stage("gates")
        for _ in range(diagnostic.STAGE_REQUESTS):
            transport.gh_text(self.HEAD)
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("stage request cap", "stage"))
        self.assertEqual(len(self.sent(opener)), diagnostic.STAGE_REQUESTS)

    def test_run_request_cap_stops_at_two_hundred_requests(self):
        transport, opener = self.started()
        with self.assertRaises(diagnostic.Stop) as stop:
            for stage in ("gates", "sweep", "precheck", "extra"):
                transport.begin_stage(stage)
                for _ in range(diagnostic.STAGE_REQUESTS):
                    transport.gh_text(self.HEAD)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("run request cap", "run"))
        self.assertEqual(len(opener.calls), diagnostic.RUN_REQUESTS)

    def test_stage_and_run_time_caps_stop_before_sending(self):
        clock = Clock()
        transport, opener = self.started(clock)
        transport.begin_stage("gates")
        clock.now += diagnostic.STAGE_SECONDS
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("stage time cap", "stage"))
        clock = Clock()
        transport, opener = self.started(clock, created=NOW - diagnostic.RUN_SECONDS + 5)
        transport.begin_stage("gates")
        clock.now += 5
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("run time cap", "run"))
        self.assertEqual(self.sent(opener), [])

    def test_each_request_times_out_at_the_earlier_deadline(self):
        for created, expected in ((NOW, diagnostic.STAGE_SECONDS), (NOW - 500, diagnostic.RUN_SECONDS - 500)):
            with self.subTest(created=created):
                transport, opener = self.started(created=created)
                transport.begin_stage("gates")
                transport.gh_text(self.HEAD)
                self.assertEqual(opener.calls[-1][1], expected)

    def test_a_slow_request_ends_at_its_deadline(self):
        for created, reason, scope in ((NOW, "stage time cap", "stage"), (NOW - 500, "run time cap", "run")):
            with self.subTest(reason=reason):
                transport, opener = self.started(created=created, slow=True)
                transport.begin_stage("gates")
                with self.assertRaises(diagnostic.Stop) as stop:
                    transport.gh_text(self.HEAD)
                self.assertEqual((stop.exception.reason, stop.exception.scope), (reason, scope))

    def test_never_sends_when_the_last_observation_minus_cost_crosses_the_reserve(self):
        transport, opener = self.started(limits=(1000, 1000), step=(100, 1))
        transport.begin_stage("gates")
        with self.assertRaises(diagnostic.Stop) as stop:
            for _ in range(20):
                transport.gh_text(self.HEAD)
        self.assertEqual(stop.exception.reason, "rate limit reserve")
        core = transport.budget.rate["core"]
        self.assertLess(core["remaining"] - core["cost"], diagnostic.RESERVE * core["limit"])
        # Every request sent left room for one more of the same cost above the reserve.
        self.assertGreaterEqual(core["remaining"], diagnostic.RESERVE * core["limit"] - core["cost"])
        # GraphQL has its own headroom.
        transport.graphql(triage_sweep.LABELS_QUERY, BOUND, purpose="reader")

    def test_a_response_below_the_reserve_stops_before_the_next_send(self):
        transport, opener = self.started(limits=(1000, 1000), remaining=(1000, 1000))
        opener.step["core"] = 600
        transport.begin_stage("gates")
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
            transport.graphql(triage_sweep.LABELS_QUERY, BOUND, purpose="reader")
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("rate limit reserve", "stage"))
        self.assertLess(transport.budget.rate["core"]["remaining"], 500)
        self.assertEqual(self.sent(opener), ["/repos/octo/repo/pulls/14"])

    def test_missing_rate_limit_header_is_visibility_uncertain(self):
        transport, opener = self.started()
        opener.headers = False
        transport.begin_stage("gates")
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("visibility uncertain", "stage"))



def label_actors(data):
    return {n["id"]: "BOT_synthetic01" for page in data["graphql_label_pages"] for n in page["nodes"]}


def derived(data=None, mutate_records=None, stage="sweep"):
    data = data or control()
    transport = diagnostic.Transport("octo/repo", 14, opener=control_opener(data, []))
    run_reader(transport, data, stage)
    if mutate_records:
        mutate_records(transport.records)
    with patch.dict(os.environ, {"BLOCKED_USERS": ""}):
        return diagnostic.derive(transport, stage, triage_sweep, actors=label_actors(data))


def reference(**changes):
    view = {"start_digest": "1" * 64, "boundary_digest": "2" * 64, "boundary_id_digest": "3" * 64,
            "starts": 19, "boundaries": 7}
    data = {"schema": "review-history-digests/1", "algorithm": "sha256-canonical-v1", "repository": "octo/repo",
            "pr": 14, "incident": "185-locked-round", "incident_head": "e" * 40, "reference_version": "185-v2",
            "report": "report-1", "cutoff": "2000-01-04T00:00:00Z", "views": {"rest": view, "graphql": dict(view)}}
    data.update(changes)
    return data


class Peer:
    """A loopback peer on 127.0.0.1 that records connections and when it saw each one close."""

    def __init__(self, handler=None):
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port, self.handler, self.accepted, self.closed = self.server.getsockname()[1], handler, 0, threading.Event()
        self.server.settimeout(0.05)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.serve, name="test-peer", daemon=True)
        self.thread.start()

    def serve(self):
        while not self.stop.is_set():
            try:
                conn, _ = self.server.accept()
            except (TimeoutError, OSError):
                continue
            self.accepted += 1
            with conn:
                conn.settimeout(3)
                try:
                    if self.handler:
                        self.handler(conn)
                    while conn.recv(4096):
                        pass
                except OSError:
                    pass
                self.closed.set()

    def close(self):
        self.stop.set()
        self.thread.join()
        self.server.close()


def read_request(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            raise OSError("closed")
        data += chunk


def answer(raw):
    def handler(conn):
        read_request(conn)
        conn.sendall(raw)
        conn.shutdown(socket.SHUT_WR)
    return handler


def wire(status, data, *fields):
    """`data` as one HTTP response with its header `fields` in wire order, parsed by the real `deadline_opener`
    from a loopback peer (E5038142910)."""
    body = json.dumps(data).encode()
    head = [f"HTTP/1.1 {status} X", f"Content-Length: {len(body)}", *(f"{name}: {value}" for name, value in fields)]
    peer = Peer(answer(("\r\n".join(head) + "\r\n\r\n").encode("latin-1") + body))
    try:
        return diagnostic.deadline_opener("GET", f"{API}/wire", {}, None, 5, wrap=lambda sock, host: sock,
                                          resolver=lambda *a: [(socket.AF_INET, socket.SOCK_STREAM, 6, "",
                                                                ("127.0.0.1", peer.port))])
    finally:
        peer.close()


def slow_body(conn):
    read_request(conn)
    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\nx-ratelimit-remaining: 10\r\nx-ratelimit-limit: 10\r\n\r\n")
    while True:
        conn.sendall(b"x")
        if select.select([conn], [], [], 0.05)[0] and not conn.recv(4096):
            return


class DeadlineOpenerTest(unittest.TestCase):
    """T016: one end-to-end deadline per request, no proxy (research.md R8, contracts/transport.md)."""

    DEADLINE, TOLERANCE, TOKEN = 0.4, 0.5, "token-t016-secret"
    URL = f"{API}/repos/octo/repo/pulls/14"

    def setUp(self):
        self.before = set(threading.enumerate())

    def peer(self, handler=None):
        peer = Peer(handler)
        self.addCleanup(peer.close)
        return peer

    def resolver(self, port, gate=None, seen=None):
        def resolve(host, service, *args):
            if seen is not None:
                seen.append(threading.current_thread())
            if gate is not None:
                gate.wait(3)
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]
        return resolve

    def send(self, resolver, wrap=lambda sock, host: sock):
        budget = diagnostic.Budget(time.time)
        budget.ready, budget.stage_deadline = True, time.time() + self.DEADLINE
        tls = {} if wrap is None else {"wrap": wrap}
        opener = functools.partial(diagnostic.deadline_opener, resolver=resolver, **tls)
        transport = diagnostic.Transport("octo/repo", 14, token=self.TOKEN, opener=opener, budget=budget)
        started = time.monotonic()
        try:
            transport.send("GET", self.URL, purpose="diagnostic")
            stop = None
        except diagnostic.Stop as err:
            stop = err
        return stop, time.monotonic() - started, transport

    def leaked(self, allowed=()):
        return {t for t in set(threading.enumerate()) - self.before
                if t.name != "test-peer" and t not in allowed and t.is_alive()}

    def assert_cap(self, stop, elapsed, transport):
        self.assertIsNotNone(stop)
        self.assertEqual((stop.reason, stop.scope), ("stage time cap", "stage"))
        self.assertLess(elapsed, self.DEADLINE + self.TOLERANCE)
        self.assertEqual((transport.sent, transport.records), (0, []))

    def test_blocked_resolver_stops_at_the_deadline_and_its_late_result_opens_no_connection(self):
        peer, gate, seen = self.peer(answer(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")), threading.Event(), []
        stop, elapsed, transport = self.send(self.resolver(peer.port, gate, seen))
        self.assert_cap(stop, elapsed, transport)
        self.assertEqual(len(seen), 1)
        self.assertEqual(self.leaked(seen), set())
        gate.set()
        seen[0].join(2)
        time.sleep(0.2)
        self.assertEqual(peer.accepted, 0)

    def test_stalled_peers_are_cut_off_at_the_deadline(self):
        hello = []
        cases = {"tls handshake": (lambda conn: hello.append(conn.recv(1)), None), "headers": (None, lambda sock, host: sock),
                 "slow body": (slow_body, lambda sock, host: sock)}
        for name, (handler, wrap) in cases.items():
            with self.subTest(name):
                peer, seen = self.peer(handler), []
                stop, elapsed, transport = self.send(self.resolver(peer.port, seen=seen), wrap)
                self.assert_cap(stop, elapsed, transport)
                self.assertTrue(peer.closed.wait(self.TOLERANCE))
                self.assertEqual(peer.accepted, 1)
                self.assertEqual(self.leaked(), set())
        self.assertEqual(hello, [b"\x16"])

    def test_connection_failures_are_visibility_uncertain(self):
        def unresolvable(host, service, *args):
            raise socket.gaierror("no such host")

        closed = socket.create_server(("127.0.0.1", 0))
        refused = closed.getsockname()[1]
        closed.close()
        truncated = self.peer(answer(b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n"
                                     b"x-ratelimit-remaining: 10\r\nx-ratelimit-limit: 10\r\n\r\nabc"))
        for name, resolver in (("resolution", unresolvable), ("refused", self.resolver(refused)),
                               ("truncated", self.resolver(truncated.port))):
            with self.subTest(name):
                stop, elapsed, transport = self.send(resolver)
                self.assertEqual(getattr(stop, "reason", None), "visibility uncertain")
                self.assertEqual((transport.sent, transport.records), (0, []))
                self.assertEqual(self.leaked(), set())

    def test_whole_response_is_read_without_redirects_or_proxies(self):
        proxy = self.peer()
        peer = self.peer(answer(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nX-RateLimit-Remaining: 10\r\n"
                                b"x-ratelimit-limit: 10\r\n\r\n{}"))
        env = {"HTTPS_PROXY": f"http://127.0.0.1:{proxy.port}", "https_proxy": f"http://127.0.0.1:{proxy.port}"}
        with patch.dict(os.environ, env):
            response = diagnostic.deadline_opener("GET", self.URL, {}, None, self.DEADLINE,
                                                  resolver=self.resolver(peer.port), wrap=lambda sock, host: sock)
        self.assertEqual((response.status, response.body, response.headers["x-ratelimit-remaining"]), (200, b"{}", "10"))
        self.assertEqual((proxy.accepted, peer.accepted), (0, 1))
        moved = self.peer(answer(b"HTTP/1.1 302 Found\r\nLocation: https://example.com/\r\nContent-Length: 0\r\n\r\n"))
        response = diagnostic.deadline_opener("GET", self.URL, {}, None, self.DEADLINE,
                                              resolver=self.resolver(moved.port), wrap=lambda sock, host: sock)
        self.assertEqual((response.status, response.headers["location"]), (302, "https://example.com/"))
        self.assertEqual(self.leaked(), set())

    def test_token_never_reaches_the_lookup_or_watchdog_thread(self):
        seen, threads = [], []

        def handler(conn):
            read_request(conn)
            threads.extend(t for t in threading.enumerate() if t.name != "test-peer")
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nx-ratelimit-remaining: 10\r\nx-ratelimit-limit: 10\r\n\r\n")

        peer = self.peer(handler)
        stop, _, transport = self.send(self.resolver(peer.port, seen=seen))
        self.assertIsNone(stop)
        helpers = [t for t in threads + seen if t is not threading.main_thread()]
        self.assertGreaterEqual(len({id(t) for t in helpers}), 2)
        for thread in helpers:
            target = getattr(thread, "_target", None)
            parts = [target, getattr(thread, "_args", ()), getattr(thread, "_kwargs", {})]
            parts += [cell.cell_contents for cell in getattr(target, "__closure__", None) or ()]
            parts += [vars(arg) for arg in getattr(thread, "_args", ()) if hasattr(arg, "__dict__")]
            self.assertNotIn(self.TOKEN, repr(parts))
        self.assertEqual(self.leaked(), set())


class DerivationTest(unittest.TestCase):
    """T004: record derivation, sha256-canonical-v1, the reviewed digest loader and the actor query parser."""

    CUTOFF = "2000-01-04T00:00:00Z"

    def test_control_derives_nineteen_starts_and_seven_eligible_boundaries_per_view(self):
        derivation = derived()
        self.assertFalse(derivation.access)
        for source, view in derivation.views.items():
            with self.subTest(source):
                self.assertEqual(view.faults, set())
                self.assertEqual(len(view.starts), 19)
                self.assertTrue(all(s["label"] == "sdd:review-triage" and s["eligible"] for s in view.starts))
                self.assertEqual(len(view.boundaries), 7)
                self.assertTrue(all(b["eligible"] for b in view.boundaries))
                # The grouped completion (PRRT_T08) is read through the auxiliary reads and adds no boundary.
                self.assertNotIn("PRRT_T08", {b["thread_id"] for b in view.boundaries})
        rest = derivation.views["rest"].boundaries[0]
        self.assertEqual((rest["thread_id"], rest["instruction_id"], rest["reply_id"], rest["start_event_id"]),
                         ("PRRT_T01", "103", "104", "6002"))
        self.assertEqual(derivation.views["graphql"].boundaries[0]["start_event_id"], "LE_S02")

    def test_control_digests_are_stable(self):
        first = derived().views["rest"]
        again = derived().views["rest"]
        digest = diagnostic.digest_view(first.starts, first.boundaries, self.CUTOFF)
        self.assertEqual(digest, diagnostic.digest_view(again.starts, again.boundaries, self.CUTOFF))
        self.assertEqual(digest, {
            "start_digest": "9aa8cafe4e89c6581b35d7c1f870318a779e4df7cb1bc20454e4cbafcac59db7",
            "boundary_digest": "d473e6cac3934f360480f62023fca651986c859a5ec42d3b4557827bfb5433fa",
            "boundary_id_digest": "23f625e707620eeb6cc1d559ffa02bd6932f6d329002047c33b37f0b74aa7f52",
            "starts": 19, "boundaries": 7, "drift": False})
        self.assertEqual(diagnostic.canonical([]), hashlib.sha256(b"").hexdigest())

    def test_boundaries_at_equal_times_stay_distinct(self):
        data = control()
        threads = {t["id"]: t for t in data["review_threads"]}
        for one, two in zip(threads["PRRT_T01"]["comments"]["nodes"], threads["PRRT_T02"]["comments"]["nodes"]):
            two["createdAt"] = one["createdAt"]
        view = derived(data).views["rest"]
        self.assertEqual(len(view.boundaries), 7)
        same = [b for b in view.boundaries if b["thread_id"] in ("PRRT_T01", "PRRT_T02")]
        self.assertEqual(len({b["utc"] for b in same}), 1)
        self.assertEqual(len({(b["thread_id"], b["reply_id"]) for b in same}), 2)

    def test_an_escalation_specific_reply_is_its_own_boundary(self):
        data = control()
        data["issue_comment_nodes"]["IC_9401"]["lastEditedAt"] = "2000-01-03T04:35:00Z"
        derivation = derived(data)
        for view in derivation.views.values():
            escalation = [b for b in view.boundaries if b["thread_id"] == "PRRT_T08"]
            self.assertEqual([(b["instruction_id"], b["reply_id"], b["eligible"]) for b in escalation],
                             [("802", "803", True)])
            self.assertEqual(len(view.boundaries), 8)

    def test_a_newer_non_writer_does_not_replace_the_boundary_instruction(self):
        data = control()
        data["issue_comment_nodes"]["IC_9401"]["lastEditedAt"] = "2000-01-03T04:35:00Z"
        data["collaborator_permissions"]["reader-a"] = {"permission": "read", "role_name": "read"}
        threads = {t["id"]: t["comments"]["nodes"] for t in data["review_threads"]}
        for tid, index, cid, stamp in (("PRRT_T01", 3, 1101, "00:26:00"), ("PRRT_T08", 2, 1801, "04:31:30")):
            comments = threads[tid]
            comments.insert(index, dict(comments[index - 1], databaseId=str(cid),
                                        url=f"https://github.com/octo/repo/pull/14#discussion_r{cid}",
                                        createdAt=f"2000-01-03T{stamp}Z",
                                        author={"__typename": "User", "login": "reader-a"}))
        for source, view in derived(data).views.items():
            with self.subTest(source=source):
                found = {(b["thread_id"], b["instruction_id"], b["reply_id"], b["eligible"]) for b in view.boundaries
                         if b["thread_id"] in ("PRRT_T01", "PRRT_T08")}
                self.assertEqual(found, {("PRRT_T01", "103", "104", True), ("PRRT_T08", "802", "803", True)})

    def test_auxiliary_read_faults(self):
        data = control()
        data["issue_comment_nodes"]["IC_9401"]["body"] = 123
        rejected = data
        data = control()
        data["issue_comment_nodes"]["IC_9401"]["author"] = {"__typename": "User", "login": "maintainer-a", "x": 1}
        # A value the reader rejects without throwing: the source isn't credited and its escalation boundary stays.
        for data in (rejected, data):
            derivation = derived(data)
            self.assertFalse(derivation.access)
            for view in derivation.views.values():
                self.assertEqual(view.faults, set())
                self.assertEqual([(b["thread_id"], b["instruction_id"], b["reply_id"], b["eligible"])
                                  for b in view.boundaries if b["thread_id"] == "PRRT_T08"],
                                 [("PRRT_T08", "802", "803", True)])
        def missing_key(records):
            for record in records:
                if record.purpose == "auxiliary" and record.path == "/graphql":
                    del record.data["data"]["node"]["databaseId"]
        derivation = derived(mutate_records=missing_key)
        self.assertEqual(derivation.views["graphql"].faults, {"invalid"})
        self.assertEqual(derivation.views["rest"].faults, set())
        self.assertFalse(derivation.access)
        for envelope in ({"data": None}, {"data": {}}):
            def bare(records, envelope=envelope):
                for record in records:
                    if record.purpose == "auxiliary" and record.path == "/graphql":
                        record.data = envelope
            with self.subTest(envelope=envelope):
                derivation = derived(mutate_records=bare)
                self.assertEqual(derivation.views["graphql"].faults, {"invalid"})
                self.assertFalse(derivation.access)

        def malformed_comment(records):
            records.append(diagnostic.Record("sweep", None, 0, "auxiliary", "GET",
                                             "/repos/octo/repo/issues/comments/9401", None))
        derivation = derived(mutate_records=malformed_comment)
        self.assertEqual(derivation.views["rest"].faults, {"invalid"})
        self.assertEqual(derivation.views["graphql"].faults, set())

        def unclassifiable(records):
            for record in records:
                if record.path.endswith("/permission"):
                    record.data = {"permission": "admin", "role_name": "read"}
        self.assertTrue(derived(mutate_records=unclassifiable).access)

        def null_node(records):
            for record in records:
                if record.purpose == "auxiliary" and record.path == "/graphql":
                    record.data = {"data": {"node": None}}
        self.assertTrue(derived(mutate_records=null_node).access)

        for author in ({"login": "ghost"}, None):
            data = control()
            data["issue_comment_nodes"]["IC_9401"]["author"] = author
            with self.subTest(author=author):
                self.assertTrue(derived(data).access)

    def test_only_reader_accepted_starts_are_records(self):
        view = derived().views["graphql"]
        nodes = [n for page in control()["graphql_label_pages"] for n in page["nodes"]]
        self.assertEqual(len(nodes), 25)
        self.assertEqual({s["event_id"] for s in view.starts}, {n["id"] for n in nodes if n["label"]["name"] == "sdd:review-triage"})

    def test_flipping_one_eligibility_changes_only_the_boundary_digest(self):
        view = derived().views["rest"]
        flipped = [dict(b) for b in view.boundaries]
        flipped[3]["eligible"] = False
        before = diagnostic.digest_view(view.starts, view.boundaries, self.CUTOFF)
        after = diagnostic.digest_view(view.starts, flipped, self.CUTOFF)
        self.assertNotEqual(before["boundary_digest"], after["boundary_digest"])
        self.assertEqual(before["boundary_id_digest"], after["boundary_id_digest"])

    def test_equal_count_substitution_at_an_equal_second_changes_the_digest(self):
        view = derived().views["graphql"]
        substituted = [dict(s) for s in view.starts]
        substituted[5]["event_id"] = "LE_OTHER"
        before = diagnostic.digest_view(view.starts, view.boundaries, self.CUTOFF)
        after = diagnostic.digest_view(substituted, view.boundaries, self.CUTOFF)
        self.assertEqual(before["starts"], after["starts"])
        self.assertNotEqual(before["start_digest"], after["start_digest"])

    def test_records_after_the_cutoff_are_drift(self):
        view = derived().views["rest"]
        digest = diagnostic.digest_view(view.starts, view.boundaries, view.starts[-2]["utc"])
        self.assertTrue(digest["drift"])
        self.assertEqual(digest["starts"], 18)

    def test_two_starts_in_one_second_are_ambiguous(self):
        data = control()
        nodes = data["graphql_label_pages"][0]["nodes"]
        locks = [n for n in nodes if n["label"]["name"] == "sdd:review-triage"]
        locks[1]["createdAt"] = locks[0]["createdAt"]
        events = [e for e in data["rest_timeline_pages"][0] if e["event"] == "labeled"
                  and e["label"]["name"] == "sdd:review-triage"]
        events[1]["created_at"] = events[0]["created_at"]
        derivation = derived(data)
        for source in ("rest", "graphql"):
            self.assertIn("ambiguous", derivation.views[source].faults)

    def write(self, directory, name, data):
        text = data if isinstance(data, str) else json.dumps(data)
        (Path(directory) / f"{name}.json").write_text(text, encoding="utf-8")

    def test_reviewed_digest_loader_accepts_only_the_exact_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory, "185-v2", reference())
            loaded = diagnostic.load_reference(directory, "185-v2", repository="octo/repo", pr=14)
            # The incident head is no scope gate (Q17): a live head that differs is accepted here.
            self.assertEqual(loaded["incident_head"], "e" * 40)
            fixture = "d323106e281ca5a28ffdb02110defb2980f32fb6dd68170eb1b92259528c4756"
            hostile = {
                "extra field": reference(extra=1),
                "missing field": {k: v for k, v in reference().items() if k != "incident"},
                "schema": reference(schema="review-history-digests/2"),
                "algorithm": reference(algorithm="sha1"),
                "version": reference(reference_version="185-v3"),
                "repository": reference(repository="other/repo"),
                "pr": reference(pr=15),
                "pr type": reference(pr="14"),
                "non-hex digest": reference(views={"rest": dict(reference()["views"]["rest"], start_digest="x" * 64),
                                                   "graphql": reference()["views"]["graphql"]}),
                "negative count": reference(views={"rest": dict(reference()["views"]["rest"], starts=-1),
                                                   "graphql": reference()["views"]["graphql"]}),
                "bad cutoff": reference(cutoff="2000-13-40T00:00:00Z"),
                "missing incident head": {k: v for k, v in reference().items() if k != "incident_head"},
                "short incident head": reference(incident_head="e" * 39),
                "empty report": reference(report=" "),
                "fixture digest": reference(views={"rest": dict(reference()["views"]["rest"], start_digest=fixture),
                                                   "graphql": reference()["views"]["graphql"]}),
                "fixture report": reference(report=fixture),
                "extra view": reference(views=dict(reference()["views"], other=reference()["views"]["rest"])),
            }
            for name, data in hostile.items():
                with self.subTest(name):
                    self.write(directory, "185-v2", data)
                    with self.assertRaises(diagnostic.ReferenceRejected):
                        diagnostic.load_reference(directory, "185-v2", repository="octo/repo", pr=14)
            self.write(directory, "185-v2", '{"schema": "a", "schema": "b"}')
            with self.assertRaises(diagnostic.ReferenceRejected):
                diagnostic.load_reference(directory, "185-v2", repository="octo/repo", pr=14)
            self.write(directory, "185-replay-v1", reference(reference_version="185-replay-v1"))
            for name in ("185-replay-v1", "../185-v2", "missing", "UPPER"):
                with self.subTest(name), self.assertRaises(diagnostic.ReferenceRejected):
                    diagnostic.load_reference(directory, name, repository="octo/repo", pr=14)

    def test_actor_query_parser(self):
        ids = ["LE_1", "LE_2"]
        good = {"data": {"nodes": [{"id": "LE_1", "actor": {"id": "BOT_1"}}, {"id": "LE_2", "actor": {"id": "U_2"}}]}}
        self.assertEqual(diagnostic.parse_actors(good, ids), {"LE_1": "BOT_1", "LE_2": "U_2"})
        bad = {
            "missing node": {"data": {"nodes": [None, good["data"]["nodes"][1]]}},
            "null actor": {"data": {"nodes": [{"id": "LE_1", "actor": None}, good["data"]["nodes"][1]]}},
            "missing actor": {"data": {"nodes": [{"id": "LE_1"}, good["data"]["nodes"][1]]}},
            "unrequested ID": {"data": {"nodes": [{"id": "LE_9", "actor": {"id": "BOT_1"}}, good["data"]["nodes"][1]]}},
            "short": {"data": {"nodes": good["data"]["nodes"][:1]}},
            "errors": dict(good, errors=[{"message": "x"}]),
            "other shape": {"data": {"node": None}},
            "extra actor field": {"data": {"nodes": [{"id": "LE_1", "actor": {"id": "BOT_1", "login": "x"}},
                                                     good["data"]["nodes"][1]]}},
        }
        for name, data in bad.items():
            with self.subTest(name), self.assertRaises(diagnostic.InvalidRecord):
                diagnostic.parse_actors(data, ids)
        batches = diagnostic.actor_batches([f"LE_{i}" for i in range(101)])
        self.assertEqual([len(b) for b in batches], [100, 1])
        self.assertIn("nodes(ids: $ids)", diagnostic.ACTOR_QUERY)
        diagnostic.check_graphql(json.dumps({"query": diagnostic.ACTOR_QUERY, "variables": {"ids": ids}}).encode())



# SC-003: what must never appear in captured output. Planted values are matched literally, the rest by shape.
LEAK_SHAPES = [
    re.compile(r"\b[0-9a-f]{40}\b"),                      # full SHAs (the log prints 7 characters)
    re.compile(r"\b[0-9a-f]{64}\b"),                      # digests, observed or reviewed
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{8,}|github_pat_[A-Za-z0-9_]{8,})"),  # tokens
    re.compile(r"(?i)\b(?:authorization|bearer|x-ratelimit-[a-z]+|x-accepted-github-permissions|x-github-[a-z-]+)\b"),
    re.compile(r"https?://\S*\?\S*"),                     # URLs with queries
    re.compile(r"\b(?:LE|UE|IC|PRRT|SE|BOT|MDQ)_[A-Za-z0-9]+\b"),  # node IDs
    re.compile(r"Traceback|Exception|Error:(?!:)"),       # exception text
]


def leaks(text, planted=()):
    """Every SC-003 leak in captured output: planted secrets, identities and comment text, then known shapes."""
    found = [value for value in planted if value and value in text]
    found += [m.group(0) for shape in LEAK_SHAPES for m in shape.finditer(text)]
    return found


def control_secrets(data):
    """Identities and comment text in the control that the output must never contain."""
    values = {data["head"], "maintainer-a", "synthetic-triage[bot]", "watcher-b"}
    for page in data["rest_timeline_pages"]:
        for event in page:
            values.update({str(event["id"]), event.get("node_id", "")})
    for thread in data["review_threads"]:
        values.add(thread["id"])
        for comment in thread["comments"]["nodes"]:
            values.update({comment["body"].split("\n")[0][:30], comment["url"]})
    return sorted(v for v in values if len(v) >= 4)


STAGE_LINE = re.compile(
    r"review-history-diagnostic stage=(?P<stage>gates|sweep|precheck|snapshot|publication) level=(?P<level>[12]) "
    r"outcome=(?P<outcome>[a-z-]+) reason=(?P<reason>.+?) revision=(?:[0-9a-f]{7}|unknown) "
    r"reference=(?:[a-z0-9][a-z0-9.-]{0,63}|-) "
    r"rest=(?:\d+|-)/(?:\d+|-) starts,(?:\d+|-)/(?:\d+|-) boundaries "
    r"graphql=(?:\d+|-)/(?:\d+|-) starts,(?:\d+|-)/(?:\d+|-) boundaries "
    r"observed=(?:\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\.\.\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ|-) scope=present-agreement-only")
RUN_LINE = re.compile(r"review-history-diagnostic run=(?P<run>complete|refused|stopped) reason=(?P<reason>.+?) "
                      r"requests=\d+ elapsed=\d+ unblocks=none")


def contract_line(line):
    """Whether one output line matches contracts/outcome-log.md, with tokens from its fixed lists."""
    tokens = {o.replace(" ", "-") for o in diagnostic.OUTCOMES}
    match = STAGE_LINE.fullmatch(line)
    if match:
        return match["outcome"] in tokens and match["reason"] in diagnostic.REASONS
    match = RUN_LINE.fullmatch(line)
    if match:
        return match["reason"] in diagnostic.REASONS
    error = re.fullmatch(r"::error::review history diagnostic (refused|stopped): (.+)", line)
    return bool(error) and error[2] in diagnostic.REASONS


class OutputTest(unittest.TestCase):
    """T005: fixed outcome and run lines (contracts/outcome-log.md) and the SC-003 leak scan."""

    COUNTS = {"rest": (19, 19, 7, 7), "graphql": (19, 19, 7, 7)}
    WINDOW = ("2000-01-03T12:00:00Z", "2000-01-03T12:01:30Z")

    def test_outcome_tokens_are_the_spec_names_with_hyphens(self):
        self.assertEqual([diagnostic.outcome_token(o) for o in diagnostic.OUTCOMES],
                         ["agree", "rest-incomplete", "graphql-inconsistent", "source-skipped", "observation-changed",
                          "equivalence-not-established", "stopped", "unverified"])
        for bad in ("agreed", "rest-incomplete", "", "Agree"):
            with self.subTest(bad), self.assertRaises(ValueError):
                diagnostic.outcome_token(bad)

    def test_unknown_reasons_and_shapes_raise(self):
        for kwargs in ({"reason": "because"}, {"reason": "access-differs"}, {"outcome": "fine"},
                       {"revision": "xyz"}, {"reference": "../x"}, {"counts": {"rest": (1, 2, 3)}},
                       {"counts": {"rest": (-1, 0, 0, 0)}}, {"observed": ("now", "later")}):
            args = {"stage": "gates", "outcome": "agree", "reason": "none", **kwargs}
            with self.subTest(kwargs), self.assertRaises(ValueError):
                diagnostic.stage_line(args.pop("stage"), args.pop("outcome"), args.pop("reason"), **args)
        for args in (("other", "agree", "none"), ("snapshot", "agree", "none"), ("gates", "unverified", "none"),
                     ("publication", "unverified", "none")):
            with self.subTest(args), self.assertRaises(ValueError):
                diagnostic.stage_line(*args)
        for args in (("complete", "drift", 1, 1), ("refused", "none", 1, 1), ("done", "none", 1, 1),
                     ("stopped", "page cap", -1, 1)):
            with self.subTest(args), self.assertRaises(ValueError):
                diagnostic.run_line(*args)
        with self.assertRaises(ValueError):
            diagnostic.error_line("complete", "none")

    def test_new_reasons_are_accepted_and_access_reasons_stay_distinct(self):
        lines = [diagnostic.stage_line("sweep", outcome, reason, counts=self.COUNTS, observed=self.WINDOW)
                 for outcome, reason in (("observation changed", "input changed"),
                                         ("equivalence not established", "reader decision differs"),
                                         ("stopped", "diagnostic error"),
                                         ("equivalence not established", "access differs"),
                                         ("stopped", "visibility uncertain"))]
        self.assertIn("reason=access differs ", lines[3])
        self.assertIn("reason=visibility uncertain ", lines[4])
        self.assertNotEqual(lines[3].split("revision=")[0], lines[4].split("revision=")[0])
        for line in lines:
            self.assertTrue(contract_line(line), line)

    def test_every_rendered_line_matches_the_contract_grammar(self):
        full = "0123456789abcdef0123456789abcdef01234567"
        lines = [
            diagnostic.stage_line("gates", "agree", "none", revision=full, reference="185-v2", counts=self.COUNTS,
                                  observed=self.WINDOW),
            diagnostic.stage_line("precheck", "source skipped", "not read", revision="unknown", reference="185-v2",
                                  counts={"rest": (None, 19, None, 7), "graphql": (19, 19, 7, 7)}, observed=self.WINDOW),
            diagnostic.stage_line("sweep", "stopped", "approval mismatch"),
            diagnostic.stage_line("gates", "stopped", "reference rejected", reference=None),
            *diagnostic.level2_lines("185-v2"),
            diagnostic.run_line("complete", "none", 42, 37),
            diagnostic.run_line("refused", "approval edited", 4, 2),
            diagnostic.error_line("refused", "approval edited"),
        ]
        for line in lines:
            self.assertTrue(contract_line(line), line)
        self.assertIn("revision=0123456 ", lines[0])
        refused = lines[3]
        self.assertIn("reference=- rest=-/- starts,-/- boundaries graphql=-/- starts,-/- boundaries observed=-", refused)
        self.assertEqual([line.split()[1] for line in diagnostic.level2_lines()], ["stage=snapshot", "stage=publication"])
        self.assertTrue(all("outcome=unverified reason=needs controlled integration verification (#258)" in line
                            for line in diagnostic.level2_lines()))

    def test_leak_scanner_flags_planted_values_and_passes_clean_lines(self):
        data = control()
        planted = control_secrets(data)
        clean = "\n".join([diagnostic.stage_line("gates", "agree", "none", revision="a" * 40, reference="185-v2",
                                                 counts=self.COUNTS, observed=self.WINDOW),
                           *diagnostic.level2_lines("185-v2"), diagnostic.run_line("complete", "none", 42, 37)])
        self.assertEqual(leaks(clean, planted), [])
        for dirty in ("maintainer-a", "triage: apply D01", data["head"], "9aa8cafe4e89c6581b35d7c1f870318a779e4df7cb1bc20454e4cbafcac59db7",
                      "ghs_abcdefghijklmnop", "Authorization: Bearer x", "x-ratelimit-remaining: 5",
                      f"{API}/repos/octo/repo/issues/14/timeline?per_page=100", "LE_S01", "PRRT_T03",
                      "Traceback (most recent call last)"):
            with self.subTest(dirty):
                self.assertNotEqual(leaks(clean + "\n" + dirty, planted), [])


CUTOFF = "2000-01-04T00:00:00Z"
REVISION = "c" * 40
READER_DIGEST = hashlib.sha256((ROOT / "tooling/ci/triage_sweep.py").read_bytes()).hexdigest()
STAGE_ENV = {"BLOCKED_USERS": "", "GITHUB_SERVER_URL": "https://github.com", "HARNESS_SHA": ""}


def control_reference(data=None, **changes):
    """A reviewed digest set that encodes the (optionally mutated) control's verified 19/7 set in both views."""
    views = {}
    for source, view in derived(data).views.items():
        digest = diagnostic.digest_view(view.starts, view.boundaries, CUTOFF)
        digest.pop("drift")
        views[source] = digest
    return reference(views=views, **changes)


def stage_opener(data, calls, override=None):
    """The control served over HTTP plus the diagnostic's own reads: the PR's files and the actor query."""
    base = control_opener(data, [])
    repo, pr = data["repository"], data["pr"]

    def opener(method, url, headers, body, timeout):
        calls.append((method, url, body))
        path = urlsplit(url).path
        request = json.loads(body) if body else {}
        found = override(method, path, request) if override else None
        if found is not None:
            return found
        if (method, path) == ("GET", f"/repos/{repo}/pulls/{pr}/files"):
            return response(200, data.get("files", [{"filename": "docs/readme.md"}]),
                            x_accepted_github_permissions="pull_requests=read; contents=read")
        if method == "POST" and "nodes(ids:" in request.get("query", ""):
            actors = data.get("actors", {})
            return response(200, {"data": {"nodes": [{"id": i, "actor": {"id": actors.get(i, "BOT_synthetic01")}}
                                                     for i in request["variables"]["ids"]]}})
        return base(method, url, headers, body, timeout)
    return opener


def history_calls(calls):
    """Requests that read review history (anything but the diagnostic's own PR and file reads)."""
    return [c for c in calls if not re.search(r"/pulls/14(?:/files)?$", urlsplit(c[1]).path)]


# `Link` targets the URL parser rejects with ValueError: unbalanced IPv6 brackets, and a host that NFKC
# normalization turns into a path separator (E5037302323).
UNPARSEABLE_TARGETS = ("https://[api.github.com/repos/octo/repo?per_page=100&page=2", "//[::1/x?per_page=100&page=2",
                       "https://api.github.com\uff0f/x?per_page=100&page=2")


def budgeted(opener, clock, created=NOW):
    """A transport under a started run budget (run deadline `created` plus 10 minutes) whose responses carry rate
    headers, so the stage and run deadlines apply as in a hosted run."""
    def rated(*args):
        found = opener(*args)
        found.headers.setdefault("x-ratelimit-remaining", "4000")
        found.headers.setdefault("x-ratelimit-limit", "5000")
        return found
    budget = diagnostic.Budget(clock)
    budget.start(utc(created))
    return diagnostic.Transport("octo/repo", 14, opener=rated, budget=budget)


def late(clock, seconds, done, calls):
    """An `unchanged` check that runs after the stage's last response and takes `seconds`; `done` records how many
    requests were sent by then."""
    def unchanged():
        done.append(len(calls))
        clock.now += seconds
        return True
    return unchanged


VIEWS_ORDER = ("rest", "graphql")


def malformed_label_pages() -> dict:
    """Controls whose GraphQL label timeline has a malformed cursor or page envelope (E5021650601)."""
    cases = {}
    for name, page, value in (("unhashable cursor with another page", 0, ["L20"]),
                              ("unhashable cursor on the last page", 1, {"c": "L25"})):
        data = control()
        data["graphql_label_pages"][page]["pageInfo"]["endCursor"] = value
        cases[name] = data
    # The fixture's opener finds later pages by the earlier pages' cursors, so the envelope breaks on page one.
    for name, value in (("list envelope", [{"id": "LE_X"}]), ("string envelope", "timeline")):
        data = control()
        data["graphql_label_pages"][0] = value
        cases[name] = data
    data = control()
    data["graphql_label_pages"][0]["pageInfo"] = [False]
    cases["list page info"] = data
    return cases


MALFORMED_PAGINATION = {"unhashable cursor with another page": ("graphql inconsistent", "partial page"),
                        "list envelope": ("graphql inconsistent", "invalid record"),
                        "string envelope": ("graphql inconsistent", "invalid record"),
                        "list page info": ("graphql inconsistent", "invalid record")}


def comment_continuation(body=None):
    """The control with thread PRRT_T01's last comment on a second page, served as `body(page)` (E5024498959)."""
    data = control()
    thread = data["review_threads"][0]
    last = thread["comments"]["nodes"].pop()
    thread["comments"]["pageInfo"] = {"hasNextPage": True, "endCursor": "PRRT_T01-c1"}
    page = {"nodes": [last], "pageInfo": {"hasNextPage": False, "endCursor": "PRRT_T01-c2"}}
    served = {"data": {"node": {"comments": page}}} if body is None else body(page)

    def override(method, path, request):
        if "on PullRequestReviewThread" in request.get("query", ""):
            return response(200, served)
    return data, override


MALFORMED_CONTINUATIONS = {"number node": lambda page: {"data": {"node": 5}},
                           "string node": lambda page: {"data": {"node": "x"}},
                           "list node": lambda page: {"data": {"node": [{"comments": page}]}},
                           "true node": lambda page: {"data": {"node": True}},
                           "string data": lambda page: {"data": "x"},
                           "list data": lambda page: {"data": [{"node": {"comments": page}}]},
                           "number data": lambda page: {"data": 5},
                           "empty list data": lambda page: {"data": []},
                           "zero data": lambda page: {"data": 0},
                           "null data": lambda page: {"data": None},
                           "no data": lambda page: {},
                           "no node": lambda page: {"data": {}}}


def reader_connection(name, element=None):
    """The control with `element` in one of the readers' own GraphQL connections (E5038400414, Q21, Q24)."""
    if name == "continuation comment":
        return comment_continuation(lambda page: {"data": {"node": {"comments": dict(
            page, nodes=[element, *page["nodes"]])}}})
    data = control()
    nodes = {"label node": data["graphql_label_pages"][0]["nodes"], "review thread": data["review_threads"],
             "review comment": data["review_threads"][0]["comments"]["nodes"]}[name]
    nodes.insert(1, element)
    return data, None


READER_CONNECTIONS = ("label node", "review thread", "review comment", "continuation comment")


def without_enrichment(calls):
    """The requests other than the reviewed actor query, whose IDs follow the label events the reader returned."""
    return [call for call in calls if not (call[2] and b"nodes(ids:" in call[2])]


def missing_enrichment_node(method, path, request):
    """The reviewed actor query answering with a `null` node: enrichment's `graphql inconsistent` (Q24)."""
    if "nodes(ids:" in request.get("query", ""):
        ids = request["variables"]["ids"]
        return response(200, {"data": {"nodes": [None, *({"id": i, "actor": {"id": "BOT_x"}} for i in ids[1:])]}})


def malformed_envelope(query, body):
    """An override serving `body` for every GraphQL request whose query holds `query`."""
    def override(method, path, request):
        if query in request.get("query", ""):
            return response(200, body)
    return override


class StageRunnerTest(unittest.TestCase):
    """T006: the gates and sweep stage runners (research.md R1, R2, R5; data-model.md Stage binding)."""

    @classmethod
    def setUpClass(cls):
        cls.reference = control_reference()

    def run_stage(self, stage, data=None, override=None, ref=None, **changes):
        data = data or control()
        calls = []
        transport = diagnostic.Transport("octo/repo", 14, opener=stage_opener(data, calls, override))
        options = dict(approved_head=data["head"], revision=REVISION, pinned_digest=READER_DIGEST,
                       identify=lambda transport: True)
        options.update(changes)
        with patch.dict(os.environ, STAGE_ENV):
            result = diagnostic.run_python_stage(transport, stage, triage_sweep, ref or self.reference, **options)
        return result, transport, calls

    def assertOutcome(self, result, outcome, reason):
        self.assertEqual((result.outcome, result.reason), (outcome, reason))

    def test_control_agrees_for_gates_and_sweep_at_any_live_head(self):
        for stage in ("gates", "sweep"):
            for incident_head in ("e" * 40, control()["head"]):
                with self.subTest(stage=stage, incident_head=incident_head):
                    result, transport, _ = self.run_stage(stage, ref=control_reference(incident_head=incident_head))
                    self.assertOutcome(result, "agree", "none")
                    self.assertEqual(result.counts, {"rest": (19, 19, 7, 7), "graphql": (19, 19, 7, 7)})
                    self.assertEqual(result.binding, {"scope": "demonstrated", "revision": REVISION,
                                                      "reader_digest": "demonstrated", "identity": "demonstrated",
                                                      "access": "demonstrated", "decision": "demonstrated"})
                    self.assertTrue(all(UTC_TEXT.fullmatch(at) for at in result.observed))
                    line = diagnostic.stage_line(stage, result.outcome, result.reason, revision=REVISION,
                                                 reference="185-v2", counts=result.counts, observed=result.observed)
                    self.assertTrue(contract_line(line))
                    self.assertEqual(leaks(line, control_secrets(control())), [])

    def test_a_reader_query_for_another_pr_stops_the_stage_before_sending(self):
        # E5033014454: a reader whose GraphQL document names another PR never has that view recorded as this PR's.
        foreign = triage_sweep.LABELS_QUERY.replace("pullRequest(number: $pr)", "pullRequest(number: 15)")
        self.assertNotEqual(foreign, triage_sweep.LABELS_QUERY)
        for stage in ("gates", "sweep"):
            with self.subTest(stage=stage), patch.object(triage_sweep, "LABELS_QUERY", foreign):
                result, transport, calls = self.run_stage(stage)
                self.assertOutcome(result, "stopped", "refused request")
                self.assertEqual([r for r in transport.records if r.view == "graphql"], [])
                self.assertTrue(all("pullRequest(number: 15)" not in str(c) for c in calls))

    def test_every_reader_head_read_must_show_the_authorized_head(self):
        # E5033269766: the reader's own `--jq .head.sha` reads are head observations too, so a head that differs
        # only between the diagnostic's two equal outer samples is `head changed`, never `agree`.
        other, original = "b" * 40, triage_sweep._review_head

        def run(stage, shown, graphql=None):
            """`shown` maps the reader's nth own head read to the head it sees; every other read sees the control's."""
            reader_reads, outer = [], []

            def review_head(*args):
                reader_reads.append(1)
                try:
                    return original(*args)
                finally:
                    reader_reads.append(0)

            def override(method, path, request):
                if path == "/repos/octo/repo/pulls/14":
                    pull = control()["pull"]
                    if reader_reads and reader_reads[-1] == 1:
                        pull["head"]["sha"] = shown.get(reader_reads.count(1), pull["head"]["sha"])
                    else:
                        outer.append(pull["head"]["sha"])
                    return response(200, pull, x_accepted_github_permissions=accepted(path))
                if graphql and path == "/graphql" and "headRefOid" in request.get("query", ""):
                    data = control()
                    data["head"] = graphql
                    return control_opener(data, [])(method, f"{API}{path}", {}, json.dumps(request).encode(), None)
            with patch.object(triage_sweep, "_review_head", review_head):
                result, transport, _ = self.run_stage(stage, override=override)
            self.assertEqual(outer, [control()["head"]] * 2)
            return result, transport, reader_reads.count(1)
        # Gates reads the head itself at the start and at the end; the sweep binds the outer head and reads it
        # again only at the end.
        cases = {
            ("gates", "both reader reads"): ({1: other, 2: other}, None),
            ("gates", "both reader reads and GraphQL"): ({1: other, 2: other}, other),
            ("gates", "the reader's first read"): ({1: other}, None),
            ("gates", "the reader's last read"): ({2: other}, None),
            ("gates", "an unreadable reader head"): ({1: "not-a-sha"}, None),
            ("sweep", "the reader's last read"): ({1: other}, None),
            ("sweep", "an unreadable reader head"): ({1: "not-a-sha"}, None),
        }
        for (stage, name), (shown, graphql) in cases.items():
            with self.subTest(stage=stage, case=name):
                result, transport, _ = run(stage, shown, graphql)
                self.assertOutcome(result, "observation changed", "head changed")
                self.assertEqual(result.binding["decision"], "demonstrated")
                self.assertIn((stage, shown[min(shown)]), transport.heads)
        for stage, count in (("gates", 2), ("sweep", 1)):
            with self.subTest(stage=stage, case="every read shows the authorized head"):
                result, transport, reads = run(stage, {})
                self.assertOutcome(result, "agree", "none")
                self.assertEqual(reads, count)
                self.assertEqual(transport.heads, [(stage, control()["head"])] * count)

    def test_a_head_that_moved_before_bind_is_a_scope_mismatch_without_history_reads(self):
        def moved(method, path, request):
            if path == "/repos/octo/repo/pulls/14":
                pull = control()["pull"]
                pull["head"]["sha"] = "b" * 40
                return response(200, pull)
        for stage in ("gates", "sweep"):
            with self.subTest(stage):
                result, _, calls = self.run_stage(stage, override=moved)
                self.assertOutcome(result, "equivalence not established", "scope mismatch")
                self.assertEqual(result.binding["scope"], "unknown")
                self.assertEqual(history_calls(calls), [])

    def test_a_failed_first_read_is_reported_apart_from_a_skipped_source(self):
        def first_page(view, status):
            def override(method, path, request):
                if (view == "rest" and path == "/repos/octo/repo/issues/14/timeline") or \
                        (view == "graphql" and "timelineItems" in request.get("query", "")):
                    return response(status, {"message": "x"})
            return override
        quiet = control()
        for thread in quiet["review_threads"]:
            thread["isResolved"] = False
        skipped, transport, _ = self.run_stage("gates", quiet, ref=control_reference(quiet))
        self.assertOutcome(skipped, "source skipped", "not read")
        self.assertFalse(transport.views["gates", "graphql"].read)
        self.assertNotIn("graphql", skipped.counts)
        skip_line = diagnostic.stage_line("gates", skipped.outcome, skipped.reason, counts=skipped.counts)
        self.assertIn("graphql=-/- starts,-/- boundaries", skip_line)
        for view in VIEWS_ORDER:
            for status in (403, 502):
                for stage in ("gates", "sweep"):
                    with self.subTest(view=view, status=status, stage=stage):
                        result, transport, _ = self.run_stage(stage, override=first_page(view, status))
                        state = transport.views[stage, view]
                        self.assertTrue(state.read)
                        self.assertEqual(state.pages, 0)
                        self.assertNotEqual(result.outcome, "source skipped")
                        self.assertEqual(result.counts[view], (None, 19, None, 7))
                        line = diagnostic.stage_line(stage, result.outcome, result.reason, counts=result.counts)
                        self.assertIn(f"{view}=-/19 starts,-/7 boundaries", line)
                        self.assertTrue(contract_line(line))

    def test_malformed_graphql_pagination_is_a_graphql_fault(self):
        for name, data in malformed_label_pages().items():
            for stage in ("gates", "sweep"):
                with self.subTest(name=name, stage=stage):
                    result, transport, _ = self.run_stage(stage, data)
                    # The last page ends the view whatever its cursor (Q34); a reader that rejects that cursor
                    # anyway shows no matching fault, so equivalence isn't established.
                    self.assertOutcome(result, *MALFORMED_PAGINATION.get(
                        name, ("equivalence not established", "reader decision differs")))

    def test_actor_query_batches_of_one_hundred(self):
        data = control()
        first = data["graphql_label_pages"][0]["nodes"]
        extra = [{"id": f"LE_X{n:02d}", "createdAt": first[0]["createdAt"], "label": {"name": "docs"}} for n in range(76)]
        data["graphql_label_pages"][0]["nodes"] = extra + first
        result, transport, calls = self.run_stage("sweep", data)
        _, control_transport, _ = self.run_stage("sweep")
        self.assertOutcome(result, "agree", "none")
        batches = [json.loads(body)["variables"]["ids"] for _, _, body in calls if body and b"nodes(ids:" in body]
        self.assertEqual([len(b) for b in batches], [100, 1])
        self.assertEqual(len([r for r in transport.records if r.purpose == "enrichment"]), 2)
        self.assertEqual(transport.sent, len(calls))
        sequence = [(r.purpose, r.method, r.path, r.page) for r in transport.records if r.purpose != "enrichment"]
        self.assertEqual(sequence, [(r.purpose, r.method, r.path, r.page) for r in control_transport.records
                                    if r.purpose != "enrichment"])

    def test_actor_query_faults(self):
        def missing(method, path, request):
            if "nodes(ids:" in request.get("query", ""):
                ids = request["variables"]["ids"]
                return response(200, {"data": {"nodes": [{"id": i, "actor": None if i == ids[0] else {"id": "BOT_x"}}
                                                         for i in ids]}})
        result, _, _ = self.run_stage("sweep", override=missing)
        self.assertOutcome(result, "graphql inconsistent", "invalid record")
        for status in (403, 404):
            def denied(method, path, request, status=status):
                if "nodes(ids:" in request.get("query", ""):
                    return response(status, {"message": "x"})
            result, _, _ = self.run_stage("gates", override=denied)
            self.assertOutcome(result, "equivalence not established", "access differs")

    def test_actor_body_errors_are_a_graphql_fault_not_access(self):
        # E5024498939: an enrichment body fault is `invalid record` even with GraphQL `errors`; only the reader's
        # own GraphQL errors and enrichment 403/404 are `access differs` (contracts/transport.md).
        def errors(actors):
            def override(method, path, request):
                if "nodes(ids:" in request.get("query", ""):
                    ids = request["variables"]["ids"]
                    nodes = [{"id": i, "actor": {"id": "BOT_x"}} for i in ids] if actors == "complete" else \
                        [{"id": i, "actor": None if i == ids[0] else {"id": "BOT_x"}} for i in ids] \
                        if actors == "incomplete" else None
                    return response(200, {"data": {"nodes": nodes}, "errors": [{"type": "NOT_FOUND"}]})
            return override
        for actors in ("incomplete", "complete", "none"):
            for stage in ("gates", "sweep"):
                with self.subTest(actors=actors, stage=stage):
                    result, transport, _ = self.run_stage(stage, override=errors(actors))
                    self.assertOutcome(result, "graphql inconsistent", "invalid record")
                    self.assertFalse(any(f["kind"] == "access" for f in transport.faults))

        def reader_errors(method, path, request):
            if "reviewThreads" in request.get("query", ""):
                return response(200, {"data": None, "errors": [{"type": "FORBIDDEN"}]})
        for stage in ("gates", "sweep"):
            with self.subTest("reader errors", stage=stage):
                result, _, _ = self.run_stage(stage, override=reader_errors)
                self.assertOutcome(result, "equivalence not established", "access differs")

    def test_a_malformed_comment_continuation_is_a_stage_local_graphql_fault(self):
        # E5024498959: a non-object continuation node or envelope stops neither the stage nor the run.
        for stage in ("gates", "sweep"):
            data, override = comment_continuation()
            with self.subTest("well-formed", stage=stage):
                result, _, calls = self.run_stage(stage, data, override)
                self.assertOutcome(result, "agree", "none")
                self.assertTrue(any(b and b"on PullRequestReviewThread" in b for _, _, b in calls))
            for name, body in MALFORMED_CONTINUATIONS.items():
                data, override = comment_continuation(body)
                with self.subTest(name, stage=stage):
                    result, transport, _ = self.run_stage(stage, data, override)
                    self.assertOutcome(result, "graphql inconsistent", "invalid record")
                    self.assertFalse(any(f["kind"] == "access" for f in transport.faults))
            data, override = comment_continuation(lambda page: {"data": {"node": None}})
            with self.subTest("null node", stage=stage):
                # FR-002: a `null` node on a request the stage's reader made is an access difference.
                result, _, _ = self.run_stage(stage, data, override)
                self.assertOutcome(result, "equivalence not established", "access differs")

    def test_a_null_node_in_a_reader_connection_is_an_access_difference(self):
        # E5038400414, Q21, Q24: a `null` element in a connection the stage's reader read is `access differs`, as
        # a `null` node on a lookup is; any other malformed element and enrichment's missing node stay GraphQL faults.
        for stage in ("gates", "sweep"):
            for name in READER_CONNECTIONS:
                with self.subTest("null", stage=stage, connection=name):
                    _, _, control_calls = self.run_stage(stage, *(
                        comment_continuation() if name == "continuation comment" else (None, None)))
                    result, transport, calls = self.run_stage(stage, *reader_connection(name))
                    self.assertOutcome(result, "equivalence not established", "access differs")
                    self.assertEqual(result.binding["access"], "unknown")
                    # The reader saw the recorded responses unchanged and nothing was sent beyond the control's.
                    self.assertTrue(set(without_enrichment(calls)) <= set(without_enrichment(control_calls)))
                    self.assertLessEqual(len(calls), len(control_calls))
                    self.assertEqual(transport.sent, len(calls))
                for element in (5, "x", {}, []):
                    with self.subTest("non-null", stage=stage, connection=name, element=element):
                        result, transport, _ = self.run_stage(stage, *reader_connection(name, element))
                        self.assertOutcome(result, "graphql inconsistent", "invalid record")
                        self.assertFalse(any(f["kind"] == "access" for f in transport.faults))
            with self.subTest("normal connections", stage=stage):
                self.assertOutcome(self.run_stage(stage)[0], "agree", "none")
                self.assertOutcome(self.run_stage(stage, *comment_continuation())[0], "agree", "none")
            with self.subTest("missing enrichment node", stage=stage):
                result, _, _ = self.run_stage(stage, override=missing_enrichment_node)
                self.assertOutcome(result, "graphql inconsistent", "invalid record")

    def test_a_non_object_label_page_envelope_is_a_graphql_fault(self):
        for body in ({"data": "x"}, {"data": [1]}, {"data": 5}, {"data": {"repository": 5}}):
            for stage in ("gates", "sweep"):
                with self.subTest(body=body, stage=stage):
                    result, _, _ = self.run_stage(stage, override=malformed_envelope("timelineItems", body))
                    self.assertOutcome(result, "graphql inconsistent", "invalid record")

    def test_a_stage_stopped_after_a_read_keeps_which_views_it_requested(self):
        # E5024498948: the requested view keeps its reviewed counts with no observed ones; the untouched view stays `-`.
        def reserve(method, path, request):
            # The transport's own stop at this request (the rate-limit reserve), before any page is recorded.
            if path.endswith("/issues/14/timeline"):
                raise diagnostic.Stop("rate limit reserve")
        for stage in ("gates", "sweep"):
            with self.subTest(stage=stage):
                result, transport, _ = self.run_stage(stage, override=reserve)
                self.assertOutcome(result, "stopped", "rate limit reserve")
                self.assertTrue(transport.views[stage, "rest"].read)
                self.assertFalse(transport.views.get((stage, "graphql"), diagnostic.View("graphql")).read)
                self.assertEqual(result.counts, {"rest": (None, 19, None, 7)})
                line = diagnostic.stage_line(stage, result.outcome, result.reason, revision=REVISION,
                                             reference="185-v2", counts=result.counts, observed=result.observed)
                self.assertIn(" rest=-/19 starts,-/7 boundaries graphql=-/- starts,-/- boundaries ", line)

    def test_reader_digest_and_gates_code_source(self):
        result, _, calls = self.run_stage("sweep", pinned_digest="0" * 64)
        self.assertOutcome(result, "equivalence not established", "reader digest mismatch")
        self.assertEqual(history_calls(calls), [])
        result, _, _ = self.run_stage("gates", revision="unknown")
        self.assertOutcome(result, "equivalence not established", "reader digest mismatch")
        changed = control()
        changed["files"] = [{"filename": "docs/a.md"}, {"filename": "tooling/ci/triage_sweep.py"}]
        changed["pull"]["changed_files"] = 2
        renamed = control()
        renamed["files"] = [{"filename": "tooling/x.py", "previous_filename": "tooling/ci/x.py"}]
        truncated = control()
        truncated["files"] = [{"filename": f"docs/{n}.md"} for n in range(100)]
        truncated["pull"]["changed_files"] = diagnostic.FILES_LIMIT

        def unreadable(method, path, request):
            if path.endswith("/files"):
                return response(403, {"message": "x"})

        def many_pages(method, path, request, calls=[]):
            if path.endswith("/files"):
                calls.append(1)
                more = {"link": f'<{API}{path}?per_page=100&page={len(calls) + 1}>; rel="next"'} if len(calls) < 30 else {}
                return response(200, truncated["files"], **more)
        for data, override in ((changed, None), (renamed, None), (None, unreadable), (truncated, many_pages)):
            with self.subTest(override=override, data=bool(data)):
                result, _, calls = self.run_stage("gates", data, override)
                self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                self.assertEqual(result.binding["reader_digest"], "unknown")
                self.assertEqual(history_calls(calls), [])
        result, _, calls = self.run_stage("sweep", changed)
        self.assertOutcome(result, "agree", "none")
        self.assertFalse(any(urlsplit(c[1]).path.endswith("/files") for c in calls))

    def test_an_unreadable_file_list_entry_never_lets_gates_read_history(self):
        def entry(**fields):
            return {"filename": "docs/a.md", "status": "modified", **fields}
        unreadable = [entry(previous_filename=value)
                      for value in ({"path": "tooling/ci/x.py"}, ["tooling/ci/x.py"], 7, 0, True, False, None, "")]
        unreadable += [entry(status="renamed"), entry(filename=""), entry(filename=None), entry(filename={}),
                       {"status": "modified"}, None, "tooling/ci/x.py", ["docs/a.md"]]
        for bad in unreadable:
            for files in ([bad], [entry(filename="docs/z.md"), bad], [bad, entry(filename="docs/z.md")]):
                with self.subTest(files=files):
                    data = control()
                    data["files"] = files
                    data["pull"]["changed_files"] = len(files)
                    result, _, calls = self.run_stage("gates", data)
                    self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                    self.assertEqual(result.binding["reader_digest"], "unknown")
                    self.assertEqual(history_calls(calls), [])

        reads = []

        def later_page(method, path, request):
            if path.endswith("/files"):
                reads.append(path)
                if len(reads) == 2:
                    return response(200, [entry(filename="docs/b.md", previous_filename={})])
                return response(200, [entry()], link=f'<{API}{path}?per_page=100&page=2>; rel="next"')
        data = control()
        data["pull"]["changed_files"] = 2
        result, _, calls = self.run_stage("gates", data, later_page)
        self.assertEqual(len(reads), 2)
        self.assertOutcome(result, "equivalence not established", "gates ran PR code")
        self.assertEqual(history_calls(calls), [])

    def test_gates_needs_a_file_list_that_matches_the_pr_total(self):
        # aw_gatefiles: a short or long listing, or a bound `pulls/{pr}` without a readable `changed_files`, never
        # shows which code gates ran, so it fails closed before any history read (FR-002, research.md R1).
        listed = [{"filename": "docs/a.md"}]
        totals = {"missing": None, "null": "null", "string": "1", "float": 1.0, "boolean": True, "negative": -1,
                  "zero": 0, "one more": 2, "a full page more": 101, "short of the limit": diagnostic.FILES_LIMIT - 1}
        for name, total in totals.items():
            with self.subTest(name):
                data = control()
                data["files"] = listed
                if total is None:
                    del data["pull"]["changed_files"]
                else:
                    data["pull"]["changed_files"] = None if total == "null" else total
                result, _, calls = self.run_stage("gates", data)
                self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                self.assertEqual(result.binding["reader_digest"], "unknown")
                self.assertEqual(history_calls(calls), [])
                result, _, _ = self.run_stage("sweep", data)
                self.assertOutcome(result, "agree", "none")

        files = [{"filename": f"docs/{n}.md"} for n in range(150)]
        for total, served in ((150, files), (150, files[:130]), (130, files)):
            reads = []

            def paged(method, path, request, served=served):
                if path.endswith("/files"):
                    reads.append(path)
                    if len(reads) == 1:
                        return response(200, served[:100], link=f'<{API}{path}?per_page=100&page=2>; rel="next"')
                    return response(200, served[100:])
            with self.subTest(total=total, listed=len(served)):
                data = control()
                data["pull"]["changed_files"] = total
                result, _, calls = self.run_stage("gates", data, paged)
                self.assertEqual(len(reads), 2)
                if total == len(served):
                    self.assertOutcome(result, "agree", "none")
                else:
                    self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                    self.assertEqual(history_calls(calls), [])

    def test_gates_needs_a_file_list_without_repeated_filenames(self):
        # E5037231681, E5037302306: a repeated row can fill the PR total while another file goes unlisted, so a
        # matching count with a repeated current filename never shows the whole diff (FR-002, research.md R1).
        def entry(name, **fields):
            return {"filename": name, "status": "modified", **fields}
        within = {"repeated row": [entry("docs/a.md"), entry("docs/a.md")],
                  "repeated after another": [entry("docs/a.md"), entry("docs/b.md"), entry("docs/a.md")],
                  "repeated with another status": [entry("docs/a.md", status="added"), entry("docs/a.md", status="removed")],
                  "rename onto a listed name": [entry("docs/a.md"),
                                                entry("docs/a.md", status="renamed", previous_filename="docs/c.md")]}
        for name, files in within.items():
            with self.subTest(name):
                data = control()
                data["files"] = files
                data["pull"]["changed_files"] = len(files)
                result, _, calls = self.run_stage("gates", data)
                self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                self.assertEqual(result.binding["reader_digest"], "unknown")
                self.assertEqual(history_calls(calls), [])
                result, _, _ = self.run_stage("sweep", data)
                self.assertOutcome(result, "agree", "none")

        first = [entry(f"docs/{n}.md") for n in range(100)]
        for name, second in {"repeated across pages": [entry("docs/0.md"), entry("docs/100.md")],
                             "repeated last row": [entry("docs/100.md"), entry("docs/99.md")],
                             "distinct": [entry("docs/100.md"), entry("docs/101.md")]}.items():
            reads = []

            def paged(method, path, request, second=second):
                if path.endswith("/files"):
                    reads.append(path)
                    if len(reads) == 1:
                        return response(200, first, link=f'<{API}{path}?per_page=100&page=2>; rel="next"')
                    return response(200, second)
            with self.subTest(name):
                data = control()
                data["pull"]["changed_files"] = 102
                result, _, calls = self.run_stage("gates", data, paged)
                self.assertEqual(len(reads), 2)
                if name == "distinct":
                    self.assertOutcome(result, "agree", "none")
                else:
                    self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                    self.assertEqual(result.binding["reader_digest"], "unknown")
                    self.assertEqual(history_calls(calls), [])

        # Only current names must be unique: a rename away from a name another entry now uses lists both changes.
        data = control()
        data["files"] = [entry("docs/b.md", status="renamed", previous_filename="docs/a.md"),
                         entry("docs/a.md", status="added")]
        data["pull"]["changed_files"] = 2
        result, _, _ = self.run_stage("gates", data)
        self.assertOutcome(result, "agree", "none")

    def test_an_unparseable_file_list_link_leaves_gates_unverified_before_history(self):
        # E5037302323: a `next` or `last` target the URL parser rejects ends the listing as partial; gates never
        # credits it and sends nothing more, and the stage runs to its own outcome instead of `diagnostic error`.
        files = [{"filename": f"docs/{n}.md"} for n in range(100)]
        for target in UNPARSEABLE_TARGETS:
            for rel in ("next", "last"):
                reads = []

                def served(method, path, request, link=f'<{target}>; rel="{rel}"'):
                    if path.endswith("/files"):
                        reads.append(path)
                        return response(200, files, link=link)
                with self.subTest(target=target, rel=rel):
                    data = control()
                    data["pull"]["changed_files"] = len(files)
                    result, _, calls = self.run_stage("gates", data, served)
                    self.assertEqual(reads, ["/repos/octo/repo/pulls/14/files"])
                    self.assertOutcome(result, "equivalence not established", "gates ran PR code")
                    self.assertEqual(result.binding["reader_digest"], "unknown")
                    self.assertEqual(history_calls(calls), [])

    def test_a_readable_file_list_outside_the_gate_scripts_lets_gates_read(self):
        for files in ([{"filename": f"docs/{status}.md", "status": status} for status in ("added", "modified", "removed")],
                      [{"filename": "docs/a.md"}],
                      [{"filename": "docs/b.md", "status": "renamed", "previous_filename": "docs/a.md"}],
                      [{"filename": "tooling/cipher.py", "status": "renamed", "previous_filename": "tooling/ci.py"}]):
            with self.subTest(files=files):
                data = control()
                data["files"] = files
                data["pull"]["changed_files"] = len(files)
                result, _, _ = self.run_stage("gates", data)
                self.assertOutcome(result, "agree", "none")

    def test_a_derivation_that_differs_from_the_reader_is_reader_decision_differs(self):
        real = diagnostic.derive

        def dropped(*args, **kwargs):
            derivation = real(*args, **kwargs)
            derivation.reply_times = set(sorted(derivation.reply_times)[1:])
            return derivation
        with patch.object(diagnostic, "derive", side_effect=dropped):
            result, _, _ = self.run_stage("gates")
        self.assertOutcome(result, "equivalence not established", "reader decision differs")
        self.assertEqual(result.binding["decision"], "unknown")

    def test_reader_categories_match_their_assigned_class_by_outcome_never_by_reason(self):
        evidence = diagnostic.Evidence(views={"rest": True, "graphql": False}, access=False, head=False)
        for category in ("missing timeline page", "repeated timeline event", "invalid timeline event",
                         "review history out of order", "review data unavailable or invalid"):
            with self.subTest(category):
                self.assertTrue(diagnostic.decision_agrees(category, evidence))
        started = diagnostic.Evidence(views={"rest": True, "graphql": False}, access=False, head=False,
                                      starts={"rest": True, "graphql": False})
        for category in ("missing round start", "round starts disagree"):
            with self.subTest(category):
                self.assertFalse(diagnostic.decision_agrees(category, evidence))
                self.assertTrue(diagnostic.decision_agrees(category, started))
                self.assertTrue(diagnostic.decision_agrees(category, started, diagnostic.PRECHECK_VIEWS))
        for category in ("invalid review comment", "partial review history response", "PR head changed"):
            with self.subTest(category):
                self.assertFalse(diagnostic.decision_agrees(category, evidence))
        self.assertTrue(diagnostic.decision_agrees("partial review history response",
                                                   diagnostic.Evidence(views={}, access=True, head=False)))
        self.assertTrue(diagnostic.decision_agrees("PR head changed",
                                                   diagnostic.Evidence(views={}, access=False, head=True)))
        self.assertTrue(diagnostic.decision_agrees("invalid review comment",
                                                   diagnostic.Evidence(views={"graphql": True}, access=False, head=False)))
        self.assertEqual(set(diagnostic.CATEGORY_VIEWS) & diagnostic.ACCESS_CATEGORIES, set())

    def test_a_single_view_category_cannot_supply_its_own_fault(self):
        # Fetch the complete, matching control with the real reader before supplying an unsupported verdict.
        read = triage_sweep.verified_review_history

        def incorrect_verdict(*args, **kwargs):
            read(*args, **kwargs)
            raise triage_sweep.HistoryIncomplete("invalid review comment")

        with patch.object(triage_sweep, "verified_review_history", side_effect=incorrect_verdict):
            result, _, _ = self.run_stage("sweep")
        self.assertOutcome(result, "equivalence not established", "reader decision differs")
        self.assertEqual(result.binding["decision"], "unknown")

    def test_start_categories_need_a_start_difference(self):
        # R5: `missing round start` and `round starts disagree` need derived starts that differ from the reviewed
        # ones; a boundary-only digest mismatch doesn't corroborate them.
        read = triage_sweep.verified_review_history
        for category in ("missing round start", "round starts disagree"):
            def verdict(*args, category=category, **kwargs):
                read(*args, **kwargs)
                raise triage_sweep.HistoryIncomplete(category)
            for views in (("rest",), ("graphql",), ("rest", "graphql")):
                ref = flipped_reference(views=views)
                for stage in ("gates", "sweep"):
                    with self.subTest(category=category, flipped=views, stage=stage), \
                            patch.object(triage_sweep, "verified_review_history", side_effect=verdict):
                        result, _, _ = self.run_stage(stage, ref=ref)
                        self.assertOutcome(result, "equivalence not established", "reader decision differs")
                        self.assertEqual(result.binding["decision"], "unknown")

    def test_a_malformed_review_comment_is_independent_graphql_evidence(self):
        data = control()
        data["review_threads"][0]["comments"]["nodes"][0]["url"] = ""
        result, _, _ = self.run_stage("sweep", data)
        self.assertOutcome(result, "graphql inconsistent", "invalid record")

    def test_a_rest_duplicate_is_rest_incomplete_not_a_skip(self):
        data = control()
        page = data["rest_timeline_pages"][0]
        page.insert(1, dict(page[0]))
        result, transport, _ = self.run_stage("gates", data)
        self.assertOutcome(result, "rest incomplete", "duplicate event")
        self.assertFalse(transport.views["gates", "graphql"].read)

    def test_access_faults_win_over_source_faults_and_skips(self):
        def errors(method, path, request):
            if "timelineItems" in request.get("query", ""):
                return response(200, {"data": None, "errors": [{"type": "FORBIDDEN"}]})
        result, _, _ = self.run_stage("sweep", override=errors)
        self.assertOutcome(result, "equivalence not established", "access differs")
        self.assertEqual(result.binding["access"], "unknown")
        author = control()
        author["review_threads"][0]["comments"]["nodes"][2]["author"] = None
        actor = control()
        actor["rest_timeline_pages"][0][0]["actor"] = None
        for data in (author, actor):
            for stage in ("gates", "sweep"):
                result, _, _ = self.run_stage(stage, data)
                self.assertOutcome(result, "equivalence not established", "access differs")

    def test_a_null_rest_label_is_rest_incomplete(self):
        data = control()
        event = next(e for e in data["rest_timeline_pages"][0] if e["event"] == "labeled"
                     and e["label"]["name"] != "sdd:review-triage")
        event["label"] = None
        for stage in ("gates", "sweep"):
            result, transport, _ = self.run_stage(stage, data)
            self.assertOutcome(result, "rest incomplete", "invalid record")
            self.assertEqual([f for f in transport.faults if f["stage"] == stage], [])

    def test_a_thread_fault_with_the_label_timeline_unread_is_graphql_inconsistent(self):
        data = control()
        data["review_threads"][1]["comments"]["nodes"][1]["createdAt"] = "yesterday"
        for stage in ("gates", "sweep"):
            result, transport, _ = self.run_stage(stage, data)
            self.assertOutcome(result, "graphql inconsistent", "invalid record")
            view = transport.views[stage, "graphql"]
            self.assertEqual((view.read, view.pages), (False, 0))
        data = control()
        data["review_threads"][0]["comments"]["nodes"] = []

        def paged(method, path, request):
            if "reviewThreads" in request.get("query", ""):
                threads = {"nodes": control()["review_threads"], "pageInfo": {"hasNextPage": True, "endCursor": None}}
                return response(200, {"data": {"repository": {"pullRequest": {"headRefOid": "a" * 40,
                                                                              "reviewThreads": threads}}}})
        result, transport, _ = self.run_stage("gates", override=paged)
        self.assertOutcome(result, "graphql inconsistent", "partial page")
        self.assertEqual(transport.views["gates", "graphql"].pages, 0)

    def test_sweep_skips_what_its_own_precheck_skips_and_gates_still_reads(self):
        cases = {"closed": {"state": "closed"}, "draft": {"draft": True},
                 "fork": {"head": {"sha": "a" * 40, "repo": {"full_name": "fork/repo"}}},
                 "locked": {"labels": [{"name": "sdd:review-triage"}]},
                 "re-triage": {"labels": [{"name": "sdd:re-triage"}]}}
        for name, change in cases.items():
            data = control()
            data["pull"].update(change)
            with self.subTest(name):
                result, transport, calls = self.run_stage("sweep", data)
                self.assertOutcome(result, "source skipped", "not read")
                self.assertEqual(history_calls(calls), [])
                result, _, calls = self.run_stage("gates", data)
                self.assertOutcome(result, "agree", "none")
                self.assertNotEqual(history_calls(calls), [])

    def test_a_sweep_skip_still_reports_a_changed_observation(self):
        # aw_sweepskip: R6 ranks `observation changed` above `source skipped`, so the sweep's early skip re-reads the
        # head and checks the bound inputs first, still without reading either history timeline.
        def moved(after):
            reads = []

            def override(method, path, request):
                if path == "/repos/octo/repo/pulls/14":
                    reads.append(path)
                    pull = control()["pull"]
                    pull["state"] = "closed"
                    if len(reads) > 1:
                        pull["head"]["sha"] = after
                    return response(200, pull, x_accepted_github_permissions=accepted(path))
            return override, reads

        def failing():
            raise OSError("digest file unreadable")
        for name, head, unchanged, expected in (
                ("stable", "a" * 40, lambda: True, ("source skipped", "not read")),
                ("head moved", "b" * 40, lambda: True, ("observation changed", "head changed")),
                ("input changed", "a" * 40, lambda: False, ("observation changed", "input changed")),
                ("input unreadable", "a" * 40, failing, ("observation changed", "input changed")),
                ("head and input", "b" * 40, lambda: False, ("observation changed", "head changed")),
                ("head unreadable", "not-a-sha", lambda: True, ("stopped", "visibility uncertain"))):
            with self.subTest(name):
                override, reads = moved(head)
                result, transport, calls = self.run_stage("sweep", override=override, unchanged=unchanged)
                self.assertOutcome(result, *expected)
                self.assertEqual(len(reads), 2)
                self.assertEqual(history_calls(calls), [])
                self.assertFalse(any(view.read for view in transport.views.values()))

    def test_a_deadline_that_passes_after_the_last_response_stops_the_stage(self):
        # aw_finishcap: an outcome is final only while the stage and run deadlines still hold once it's finalized,
        # so local work after the last response can't carry a stage past either cap (FR-006, SC-005).
        skipped = control()
        skipped["pull"]["state"] = "closed"

        def run(stage, seconds, data=None, created=NOW, **changes):
            data, clock, calls, done = data or control(), Clock(), [], []
            transport = budgeted(stage_opener(data, calls), clock, created)
            options = dict(approved_head=data["head"], revision=REVISION, pinned_digest=READER_DIGEST,
                           identify=lambda transport: True, unchanged=late(clock, seconds, done, calls))
            options.update(changes)
            with patch.dict(os.environ, STAGE_ENV):
                try:
                    return diagnostic.run_python_stage(transport, stage, triage_sweep, self.reference, **options), \
                        calls, done
                finally:
                    # Nothing is sent once the deadline has passed.
                    self.assertEqual(done, [len(calls)])

        reviewed = {"rest": (None, 19, None, 7), "graphql": (None, 19, None, 7)}
        for stage, data, counts, within in (("gates", None, reviewed, ("agree", "none")),
                                            ("sweep", None, reviewed, ("agree", "none")),
                                            ("sweep", skipped, {}, ("source skipped", "not read"))):
            with self.subTest(stage=stage, skipped=bool(data), cap="stage"):
                result, calls, done = run(stage, diagnostic.STAGE_SECONDS, data)
                self.assertEqual(len(done), 1)
                self.assertOutcome(result, "stopped", "stage time cap")
                self.assertEqual(result.counts, counts)
            with self.subTest(stage=stage, skipped=bool(data), cap="within"):
                result, _, _ = run(stage, diagnostic.STAGE_SECONDS - 1, data)
                self.assertOutcome(result, *within)
            with self.subTest(stage=stage, skipped=bool(data), cap="run"):
                # The run deadline comes first: a run-scope stop ends the run, not just the stage.
                with self.assertRaises(diagnostic.Stop) as stop:
                    run(stage, 60, data, created=NOW - diagnostic.RUN_SECONDS + 60)
                self.assertEqual((stop.exception.reason, stop.exception.scope), ("run time cap", "run"))
        clock = Clock()

        def slow_identity(transport):
            clock.now += diagnostic.STAGE_SECONDS
            return False
        transport = budgeted(stage_opener(control(), []), clock)
        with patch.dict(os.environ, STAGE_ENV):
            result = diagnostic.run_python_stage(transport, "sweep", triage_sweep, self.reference,
                                                 approved_head=control()["head"], revision=REVISION,
                                                 pinned_digest=READER_DIGEST, identify=slow_identity)
        self.assertOutcome(result, "stopped", "stage time cap")
        result, _, _ = self.run_stage("sweep", identify=lambda transport: False)
        self.assertOutcome(result, "equivalence not established", "identity unknown")

    def test_an_unreadable_pull_for_the_sweep_precheck_stops_only_that_stage(self):
        def status(code, body):
            def override(method, path, request):
                if path == "/repos/octo/repo/pulls/14":
                    return diagnostic.Response(code, {}, body)
            return override
        broken = control()
        broken["pull"]["labels"] = [None]
        for data, override in ((None, status(403, b"{}")), (None, status(404, b"{}")), (None, status(200, b"<html>")),
                               (broken, None)):
            with self.subTest(data=bool(data)):
                result, _, calls = self.run_stage("sweep", data, override)
                self.assertOutcome(result, "stopped", "visibility uncertain")
                self.assertEqual(history_calls(calls), [])
        result, _, _ = self.run_stage("gates", broken)
        self.assertOutcome(result, "agree", "none")

    def test_auxiliary_reader_read_faults(self):
        def node(value):
            def override(method, path, request):
                if "IssueComment" in request.get("query", ""):
                    return response(200, value)
            return override

        def permission(code, body):
            def override(method, path, request):
                if path.endswith("/permission"):
                    return response(code, body, x_accepted_github_permissions="metadata=read")
            return override
        malformed = control()
        del malformed["issue_comment_nodes"]["IC_9401"]["databaseId"]
        cases = [
            ("graphql inconsistent", None, node({"data": None})),
            ("access differs", None, permission(403, {"message": "x"})),
            ("access differs", None, permission(404, {"message": "x"})),
            ("access differs", None, permission(200, {"permission": "admin", "role_name": "read"})),
            ("access differs", None, node({"data": {"node": None}})),
            ("access differs", None, node({"data": None, "errors": [{"type": "FORBIDDEN"}]})),
            ("graphql inconsistent", malformed, None),
        ]
        _, baseline, _ = self.run_stage("gates")
        for outcome, data, override in cases:
            for stage in ("gates", "sweep"):
                with self.subTest(outcome=outcome, stage=stage):
                    result, transport, _ = self.run_stage(stage, data, override)
                    self.assertEqual(result.outcome, outcome if outcome != "access differs"
                                     else "equivalence not established")
                    if outcome == "access differs":
                        self.assertEqual(result.reason, "access differs")
                    for source in ("rest", "graphql"):
                        view, before = transport.views[stage, source], baseline.views["gates", source]
                        if view.read:
                            self.assertEqual(view.pages, before.pages)
        for change in ({"body": 123}, {"author": {"__typename": "User", "login": "maintainer-a", "x": 1}}):
            rejected = control()
            rejected["issue_comment_nodes"]["IC_9401"].update(change)
            for stage in ("gates", "sweep"):
                with self.subTest(change=change, stage=stage):
                    result, _, _ = self.run_stage(stage, rejected, ref=control_reference(rejected))
                    self.assertOutcome(result, "agree", "none")

    def test_a_non_object_issue_comment_node_follows_the_unchanged_reader(self):
        # `original_response` indexes a truthy node and reports `review data unavailable or invalid`; a falsy one
        # is a rejected source, and only an explicit `node: null` is an access difference (R5).
        for stage in ("gates", "sweep"):
            for value in ("IC_9401", ["IC_9401"], 5, True):
                with self.subTest(stage=stage, node=value):
                    data = control()
                    data["issue_comment_nodes"]["IC_9401"] = value
                    result, _, _ = self.run_stage(stage, data)
                    self.assertOutcome(result, "graphql inconsistent", "invalid record")
            for value in ("", [], 0, False):
                with self.subTest(stage=stage, node=value):
                    data = control()
                    data["issue_comment_nodes"]["IC_9401"] = value
                    derivation = derived(data, stage=stage)
                    self.assertEqual({s: v.faults for s, v in derivation.views.items()},
                                     {"rest": set(), "graphql": set()})
                    self.assertFalse(derivation.access)

    def test_a_reached_non_mapping_comment_user_is_a_rest_fault(self):
        # `triage_decisions.parse` reaches `user.get` on a grouped decision's source: the unchanged reader reports
        # `review data unavailable or invalid`, so the replay keeps a stage-local `rest` fault (T019).
        for stage in ("gates", "sweep"):
            for user in (5, "maintainer-a", ["maintainer-a"], True):
                with self.subTest(stage=stage, user=user):
                    data = control()
                    source = next(e for page in data["rest_timeline_pages"] for e in page
                                  if e["event"] == "commented" and e.get("node_id") == "IC_9401")
                    source["user"] = user
                    result, _, _ = self.run_stage(stage, data)
                    self.assertOutcome(result, "rest incomplete", "invalid record")
            with self.subTest("falsy user", stage=stage):
                data = control()
                source = next(e for page in data["rest_timeline_pages"] for e in page
                              if e["event"] == "commented" and e.get("node_id") == "IC_9401")
                source["user"] = 0
                derivation = derived(data, stage=stage)
                self.assertEqual(derivation.views["rest"].faults, set())

    def test_a_reached_non_mapping_thread_author_is_a_graphql_fault(self):
        # `is_triage_reply` and `_newest_decision` call `.get` on a reached review comment's `author`: the unchanged
        # reader reports `review data unavailable or invalid`, so the replay keeps a stage-local `graphql` fault and
        # the hidden author still makes the stage an access difference rather than a stop of the run (R4, T019).
        # Comments 2-4 of the first thread are the escalation, the person's decision and the applied reply.
        real_derive = diagnostic.derive

        def staged(stage, data):
            derivations = []
            with patch.object(diagnostic, "derive", side_effect=lambda *a, **k: derivations.append(
                    real_derive(*a, **k)) or derivations[-1]):
                result, _, _ = self.run_stage(stage, data)
            return result, derivations[-1]
        for stage in ("gates", "sweep"):
            for index in (1, 2, 3):
                for author in (5, "maintainer-a", ["maintainer-a"], True):
                    with self.subTest(stage=stage, index=index, author=author):
                        data = control()
                        data["review_threads"][0]["comments"]["nodes"][index]["author"] = author
                        result, derivation = staged(stage, data)
                        self.assertEqual({s: v.faults for s, v in derivation.views.items()},
                                         {"rest": set(), "graphql": {"invalid"}})
                        self.assertFalse(derivation.boundaries_known)
                        self.assertOutcome(result, "equivalence not established", "access differs")
            for index, author in ((1, 0), (2, ""), (3, None), (0, 5)):
                # A falsy author is the reader's own missing-author access category; the reviewer's comment is never
                # a reply, so its author isn't reached as a mapping. Neither is a shape fault.
                with self.subTest("unreached or missing", stage=stage, index=index, author=author):
                    data = control()
                    data["review_threads"][0]["comments"]["nodes"][index]["author"] = author
                    result, derivation = staged(stage, data)
                    self.assertEqual(derivation.views["graphql"].faults, set())
                    self.assertOutcome(result, "equivalence not established", "access differs")

    def test_a_source_the_reader_rejects_keeps_its_escalation_boundary(self):
        isolated = control()
        for thread in isolated["review_threads"]:
            thread["isResolved"] = thread["id"] == "PRRT_T08"

        def escalation(stage, data):
            derivation = derived(data, stage=stage)
            for view in derivation.views.values():
                self.assertEqual(view.faults, set())
            return [(b["instruction_id"], b["reply_id"], b["eligible"]) for b in derivation.views["graphql"].boundaries
                    if b["thread_id"] == "PRRT_T08"]
        changes = {
            "numeric node body": {"body": 123}, "extra author field": {"author": {
                "__typename": "User", "login": "maintainer-a", "extra": 1}},
            "node edited": {"lastEditedAt": "2000-01-03T04:35:00Z"}, "node minimized": {"isMinimized": True},
            "node bot": {"author": {"__typename": "Bot", "login": "maintainer-a"}},
            "node login": {"author": {"__typename": "User", "login": "maintainer-b"}},
        }
        for stage in ("gates", "sweep"):
            with self.subTest(stage=stage):
                self.assertEqual(escalation(stage, isolated), [])
                self.assertOutcome(self.run_stage(stage, isolated, ref=control_reference(isolated))[0],
                                   "source skipped", "not read")
            for name, change in changes.items():
                with self.subTest(name, stage=stage):
                    data = copy.deepcopy(isolated)
                    data["issue_comment_nodes"]["IC_9401"].update(change)
                    self.assertEqual(escalation(stage, data), [("802", "803", True)])
                    self.assertOutcome(self.run_stage(stage, data, ref=control_reference(data))[0], "agree", "none")
            # A key the reader never reaches after an earlier rejection is no fault.
            with self.subTest("edited source without node_id", stage=stage):
                data = copy.deepcopy(isolated)
                edited = next(e for page in data["rest_timeline_pages"] for e in page if e["event"] == "commented")
                edited.update(updated_at="2000-01-03T04:36:00Z")
                del edited["node_id"]
                self.assertEqual(escalation(stage, data), [("802", "803", True)])
                self.assertOutcome(self.run_stage(stage, data, ref=control_reference(data))[0], "agree", "none")
            with self.subTest("accepted source without node_id", stage=stage):
                data = copy.deepcopy(isolated)
                pages = data["rest_timeline_pages"]
                del next(e for page in pages for e in page if e["event"] == "commented")["node_id"]
                result, _, _ = self.run_stage(stage, data, ref=control_reference(isolated))
                self.assertOutcome(result, "rest incomplete", "invalid record")

    def test_a_passed_over_grouped_completion_with_no_decisive_boundary_is_graphql_inconsistent(self):
        quiet = control()
        for thread in quiet["review_threads"]:
            thread["isResolved"] = False
        ref = control_reference(quiet)
        result, transport, _ = self.run_stage("gates", quiet, ref=ref)
        self.assertOutcome(result, "source skipped", "not read")
        self.assertFalse(transport.views["gates", "graphql"].read)
        quiet["issue_comment_nodes"]["IC_9401"]["body"] = 123
        result, transport, _ = self.run_stage("gates", quiet, ref=ref)
        self.assertOutcome(result, "source skipped", "not read")
        del quiet["issue_comment_nodes"]["IC_9401"]["databaseId"]
        result, transport, _ = self.run_stage("gates", quiet, ref=ref)
        self.assertOutcome(result, "graphql inconsistent", "invalid record")
        self.assertFalse(transport.views["gates", "graphql"].read)


def flipped_reference(index=3, views=("rest", "graphql"), **changes):
    """The control's reference with one boundary's eligibility flipped in the named views."""
    ref = control_reference(**changes)
    for source, view in derived().views.items():
        if source in views:
            boundaries = [dict(b) for b in view.boundaries]
            boundaries[index]["eligible"] = not boundaries[index]["eligible"]
            digest = diagnostic.digest_view(view.starts, boundaries, CUTOFF)
            digest.pop("drift")
            ref["views"][source] = digest
    return ref


def lock_events(data):
    return [e for page in data["rest_timeline_pages"] for e in page
            if e["event"] == "labeled" and e["label"]["name"] == "sdd:review-triage"]


def lock_nodes(data):
    return [n for page in data["graphql_label_pages"] for n in page["nodes"]
            if n["label"]["name"] == "sdd:review-triage"]


def late_start(data):
    """`data` with one more lock start after the cut-off in both views: drift."""
    data["rest_timeline_pages"][-1].append({"id": 6999, "node_id": "LE_S99", "event": "labeled",
                                            "created_at": "2000-01-05T00:00:00Z",
                                            "actor": dict(lock_events(data)[0]["actor"]),
                                            "label": {"name": "sdd:review-triage", "color": "ededed"}})
    data["graphql_label_pages"][-1]["nodes"].append({"id": "LE_S99", "createdAt": "2000-01-05T00:00:00Z",
                                                     "label": {"name": "sdd:review-triage"}})
    return data


def late_label(data, views=("rest", "graphql"), at="2000-01-05T00:00:00Z"):
    """`data` with one ordinary (non-lock) label event at `at` on the last fetched page of each named view."""
    if "rest" in views:
        data["rest_timeline_pages"][-1].append({"id": 6998, "node_id": "LE_L98", "event": "labeled", "created_at": at,
                                                "actor": dict(lock_events(data)[0]["actor"]),
                                                "label": {"name": "sdd:implement", "color": "ededed"}})
    if "graphql" in views:
        data["graphql_label_pages"][-1]["nodes"].append({"id": "LE_L98", "createdAt": at,
                                                         "label": {"name": "sdd:implement"}})
    return data


def timeline_links(*links):
    """An override serving the control's REST timeline pages in turn, page `n` with `links[n]` as `Link`; each
    stage reads the listing from its first page again."""
    served = []

    def override(method, path, request):
        if path == "/repos/octo/repo/issues/14/timeline":
            index = len(served) % len(links)
            served.append(index)
            extra = {"link": links[index]} if links[index] else {}
            return response(200, control()["rest_timeline_pages"][index], x_accepted_github_permissions=accepted(path),
                            **extra)
    return override


def wired_timeline(*fields):
    """Like `timeline_links`, but page `n` comes through the real response parser with `fields[n]` as its `Link`
    field lines in wire order, and a page whose fields are None answers 502 (E5038142910)."""
    served = []

    def override(method, path, request):
        if path == "/repos/octo/repo/issues/14/timeline":
            index = len(served) % len(fields)
            served.append(index)
            if fields[index] is None:
                return wire(502, {"message": "bad gateway"})
            return wire(200, control()["rest_timeline_pages"][index],
                        ("X-Accepted-GitHub-Permissions", accepted(path)), *(("Link", v) for v in fields[index]))
    return override


def missing_actor(method, path, request):
    """The actor query with no actor for its first label event (E5031496341)."""
    if "nodes(ids:" in request.get("query", ""):
        ids = request["variables"]["ids"]
        return response(200, {"data": {"nodes": [{"id": i, "actor": None if i == ids[0] else {"id": "BOT_x"}}
                                                 for i in ids]}})


class OutcomePrecedenceTest(unittest.TestCase):
    """T007: research.md R6 and the data-model.md Outcome state machine, per fault class, for gates and sweep."""

    STAGES = ("gates", "sweep")

    @classmethod
    def setUpClass(cls):
        cls.runner = StageRunnerTest()
        cls.runner.reference = control_reference()

    def outcomes(self, data=None, override=None, ref=None, **changes):
        found = {}
        for stage in self.STAGES:
            result, _, _ = self.runner.run_stage(stage, copy.deepcopy(data) if data else None, override, ref,
                                                 **changes)
            self.assertNotEqual(result.outcome, "agree", stage)
            found[stage] = (result.outcome, result.reason)
        return found

    def assertBoth(self, expected, **kwargs):
        self.assertEqual(self.outcomes(**kwargs), {stage: expected for stage in self.STAGES})

    def test_rest_omission_is_rest_incomplete_never_a_decision_difference(self):
        for index in range(len(lock_events(control()))):
            data = control()
            event = lock_events(data)[index]
            for page in data["rest_timeline_pages"]:
                if event in page:
                    page.remove(event)
            with self.subTest(index=index):
                for stage, (outcome, reason) in self.outcomes(data=data).items():
                    self.assertEqual(outcome, "rest incomplete", (stage, reason))

    def test_a_rest_duplicate_is_rest_incomplete(self):
        data = control()
        page = data["rest_timeline_pages"][0]
        page.insert(3, dict(page[2]))
        self.assertBoth(("rest incomplete", "duplicate event"), data=data)

    def test_graphql_substitution_at_an_equal_second(self):
        data = control()
        lock_nodes(data)[5]["id"] = "LE_OTHER"
        self.assertBoth(("graphql inconsistent", "digest mismatch"), data=data)

    def test_graphql_duplicates_and_ambiguous_order_are_the_faulted_views_outcome(self):
        data = control()
        nodes = data["graphql_label_pages"][0]["nodes"]
        nodes.insert(1, dict(nodes[0]))
        self.assertBoth(("graphql inconsistent", "duplicate event"), data=data)
        data = control()
        locks = lock_nodes(data)
        locks[1]["createdAt"] = locks[0]["createdAt"]
        found = self.outcomes(data=data)
        self.assertEqual({o for o, _ in found.values()}, {"graphql inconsistent"})
        data = control()
        events = lock_events(data)
        events[1]["created_at"] = events[0]["created_at"]
        self.assertEqual({o for o, _ in self.outcomes(data=data).values()}, {"rest incomplete"})

    def test_drift_head_change_and_input_change_are_observation_changed(self):
        data = control()
        data["rest_timeline_pages"][-1].append({"id": 6999, "node_id": "LE_S99", "event": "labeled",
                                                "created_at": "2000-01-05T00:00:00Z",
                                                "actor": dict(lock_events(data)[0]["actor"]),
                                                "label": {"name": "sdd:review-triage", "color": "ededed"}})
        data["graphql_label_pages"][-1]["nodes"].append({"id": "LE_S99", "createdAt": "2000-01-05T00:00:00Z",
                                                         "label": {"name": "sdd:review-triage"}})
        self.assertBoth(("observation changed", "drift"), data=data)
        self.assertBoth(("observation changed", "drift"), data=data, ref=flipped_reference())

        def moving(reads=[]):
            def override(method, path, request):
                if path == "/repos/octo/repo/pulls/14":
                    reads.append(1)
                    pull = control()["pull"]
                    if len(reads) > 1:
                        pull["head"]["sha"] = "b" * 40
                    return response(200, pull, x_accepted_github_permissions=accepted(path))
            return override
        for stage in self.STAGES:
            result, _, _ = self.runner.run_stage(stage, override=moving([]), ref=flipped_reference())
            self.assertEqual((result.outcome, result.reason), ("observation changed", "head changed"))
        self.assertBoth(("observation changed", "input changed"), unchanged=lambda: False)
        self.assertBoth(("observation changed", "input changed"), unchanged=lambda: 1 / 0)

    def test_a_later_page_without_a_usable_next_link_never_agrees(self):
        # E5031496334: every lock start is on the first REST page, so its prefix matches the reviewed set; a `Link`
        # header that still shows a later page without a usable `next` leaves the view partial, never `agree`.
        timeline = f"{API}/repos/octo/repo/issues/14/timeline?per_page=100"
        self.assertEqual(len(lock_events(control())), len(lock_events({"rest_timeline_pages":
                                                                         control()["rest_timeline_pages"][:1]})))
        for name, link in {"last page later": f'<{timeline}&page=2>; rel="last", <{timeline}&page=1>; rel="first"',
                           "unreadable last page": f'<{timeline}&page=two>; rel="last"',
                           "unquoted next": f'<{timeline}&page=2>; rel=next',
                           "next among other relations": f'<{timeline}&page=2>; rel="next last"'}.items():
            with self.subTest(name):
                self.assertBoth(("rest incomplete", "partial page"), override=timeline_links(link))
        for stage in self.STAGES:
            with self.subTest("explicit exhaustion", stage=stage):
                result, transport, _ = self.runner.run_stage(stage, override=timeline_links(
                    f'<{timeline}&page=2>; rel="next", <{timeline}&page=2>; rel="last"',
                    f'<{timeline}&page=1>; rel="prev", <{timeline}&page=1>; rel="first", <{timeline}&page=2>; rel="last"'))
                self.assertEqual((result.outcome, result.reason), ("agree", "none"))
                self.assertEqual(transport.views[stage, "rest"].pages, 2)

    def test_a_next_link_in_an_earlier_field_is_followed_and_its_fault_never_agrees(self):
        # E5038142910: every lock start is on the first REST page, so its prefix matches the reviewed set; a `next`
        # in an earlier `Link` field line than an unrelated relation must still be followed through the real parser.
        timeline = f"{API}/repos/octo/repo/issues/14/timeline?per_page=100"
        following, first = f'<{timeline}&page=2>; rel="next"', f'<{timeline}&page=1>; rel="first"'
        for name, fields in {"next, then an unrelated field": (following, first),
                             "an unrelated field, then next": (first, following)}.items():
            with self.subTest(name, page2="fault"):
                self.assertBoth(("rest incomplete", "partial page"), override=wired_timeline(fields, None))
            for stage in self.STAGES:
                with self.subTest(name, stage=stage):
                    result, transport, _ = self.runner.run_stage(stage, override=wired_timeline(fields, ()))
                    self.assertEqual((result.outcome, result.reason), ("agree", "none"))
                    self.assertEqual(transport.views[stage, "rest"].pages, 2)

    def test_an_unparseable_timeline_link_is_a_partial_page_never_a_diagnostic_error(self):
        # E5037302323: a `next` or `last` target the URL parser rejects leaves the REST view partial.
        for target in UNPARSEABLE_TARGETS:
            for rel in ("next", "last"):
                with self.subTest(target=target, rel=rel):
                    self.assertBoth(("rest incomplete", "partial page"),
                                    override=timeline_links(f'<{target}>; rel="{rel}"'))

    def test_drift_survives_an_undetermined_boundary_digest(self):
        # E5031496338: a corroborated thread or auxiliary fault leaves the boundary digests undetermined, but a start
        # already derived after the cut-off is still drift; access and reader disagreement keep their precedence.
        malformed = control()
        del malformed["issue_comment_nodes"]["IC_9401"]["databaseId"]
        cases = {name: comment_continuation(MALFORMED_CONTINUATIONS[name]) for name in ("number node", "null data")}
        cases["auxiliary shape"] = (malformed, None)
        for name, (data, override) in cases.items():
            late_start(data)
            with self.subTest(name):
                self.assertBoth(("observation changed", "drift"), data=data, override=override)
            # A reader category goes through the table; the pre-check's own report through its decision.
            with self.subTest(name, precedence="reader decision differs"), \
                    patch.object(diagnostic, "decision_agrees", return_value=False), \
                    patch.object(diagnostic, "precheck_decision", return_value=("", False)):
                self.assertBoth(("equivalence not established", "reader decision differs"), data=data,
                                override=override)
        data, override = comment_continuation(lambda page: {"data": {"node": None}})
        with self.subTest("null node", precedence="access differs"):
            self.assertBoth(("equivalence not established", "access differs"), data=late_start(data),
                            override=override)

    def test_a_later_ordinary_label_is_drift_on_the_pages_read(self):
        # E5032502038: a valid label event after the cut-off that starts no lock leaves the incident digests and the
        # readers' decisions unchanged, yet it is drift on whichever fetched page holds it.
        self.assertEqual(control_reference(late_label(control())), control_reference())
        for views in (("rest",), ("graphql",), ("rest", "graphql")):
            with self.subTest(views=views):
                self.assertBoth(("observation changed", "drift"), data=late_label(control(), views))
                self.assertBoth(("observation changed", "drift"), data=late_label(control(), views),
                                ref=flipped_reference())
        with self.subTest(precedence="reader decision differs"), \
                patch.object(diagnostic, "decision_agrees", return_value=False), \
                patch.object(diagnostic, "precheck_decision", return_value=("", False)), \
                patch.object(triage_sweep, "decisive_boundaries", return_value=set()):
            self.assertBoth(("equivalence not established", "reader decision differs"), data=late_label(control()))
        for stage in self.STAGES:
            with self.subTest("at the cut-off", stage=stage):
                result, _, _ = self.runner.run_stage(stage, late_label(control(), at=CUTOFF))
                self.assertEqual((result.outcome, result.reason), ("agree", "none"))
        # The source the reader skipped is never read to find drift; the source it read still shows it.
        quiet = control()
        for thread in quiet["review_threads"]:
            thread["isResolved"] = False
        ref = control_reference(quiet)
        for stage in self.STAGES:
            _, transport, _ = self.runner.run_stage(stage, copy.deepcopy(quiet), ref=ref)
            read = [source for source in ("rest", "graphql") if transport.views[stage, source].read]
            self.assertEqual(len(read), 1, stage)
            for source in ("rest", "graphql"):
                with self.subTest("skipped source", stage=stage, source=source):
                    result, transport, _ = self.runner.run_stage(stage, late_label(copy.deepcopy(quiet), (source,)),
                                                                 ref=ref)
                    self.assertEqual((result.outcome, result.reason), ("observation changed", "drift")
                                     if source in read else ("source skipped", "not read"))
                    self.assertEqual(transport.views[stage, source].read, source in read)

    def test_a_missing_actor_is_a_graphql_fault_not_a_decision_difference(self):
        # E5031496341: the readers count lock starts without actors; the dropped starts keep `invalid record`.
        self.assertBoth(("graphql inconsistent", "invalid record"), override=missing_actor)

    def test_graphql_unread_by_the_readers_own_rule_is_source_skipped(self):
        quiet = control()
        for thread in quiet["review_threads"]:
            thread["isResolved"] = False
        self.assertBoth(("source skipped", "not read"), data=quiet, ref=control_reference(quiet))

    def test_partial_pages_are_the_faulted_views_outcome(self):
        calls = {"n": 0}

        def rest_partial(method, path, request):
            if path == "/repos/octo/repo/issues/14/timeline":
                calls["n"] += 1
                if calls["n"] % 2 == 0:
                    return response(502, {"message": "bad gateway"})
        self.assertEqual({o for o, _ in self.outcomes(override=rest_partial).values()}, {"rest incomplete"})
        data = control()
        data["graphql_label_pages"][0]["pageInfo"]["endCursor"] = None
        self.assertBoth(("graphql inconsistent", "partial page"), data=data)

    def test_one_flipped_eligibility_at_a_later_head(self):
        self.assertBoth(("equivalence not established", "eligibility at later head"), ref=flipped_reference())
        self.assertBoth(("rest incomplete", "digest mismatch"), ref=flipped_reference(incident_head="a" * 40))
        only_graphql = flipped_reference(views=("graphql",))
        self.assertBoth(("equivalence not established", "eligibility at later head"), ref=only_graphql)

    def test_eligibility_precedence_and_guards(self):
        same_view = flipped_reference(views=("rest",))
        same_view["views"]["rest"]["start_digest"] = "1" * 64
        self.assertBoth(("rest incomplete", "digest mismatch"), ref=same_view)
        counted = flipped_reference(views=("rest",))
        counted["views"]["rest"]["starts"] = 18
        self.assertBoth(("rest incomplete", "count mismatch"), ref=counted)
        other_view = flipped_reference(views=("rest",))
        other_view["views"]["graphql"]["start_digest"] = "1" * 64
        self.assertBoth(("equivalence not established", "eligibility at later head"), ref=other_view)
        substituted = flipped_reference(views=("rest",))
        substituted["views"]["rest"]["boundary_id_digest"] = "3" * 64
        self.assertBoth(("rest incomplete", "digest mismatch"), ref=substituted)
        real = diagnostic.derive

        def faulted(*args, **kwargs):
            derivation = real(*args, **kwargs)
            derivation.views["rest"].faults.add("partial")
            derivation.views["rest"].complete = False
            return derivation
        with patch.object(diagnostic, "derive", side_effect=faulted):
            self.assertBoth(("rest incomplete", "partial page"), ref=flipped_reference(views=("rest",)))


NODE = shutil.which("node")
LOCK_TEXT = (ROOT / diagnostic.PRECHECK_LOCK).read_text(encoding="utf-8")
SOURCE_TEXT = (ROOT / diagnostic.PRECHECK_SOURCE).read_text(encoding="utf-8")


def needs_node(test):
    """Skip without Node locally; in CI a missing `node` fails instead (T008)."""
    if NODE or os.environ.get("CI") == "true":
        return test
    return unittest.skip("node is not installed")(test)


def step_texts(script):
    """Minimal lock and source texts that hold `script` as the pre-check step's block."""
    def text(indent):
        body = "\n".join((" " * (indent + 6) + line) if line else "" for line in script.rstrip("\n").split("\n"))
        pad = " " * indent
        return (f"jobs:\n{pad}- name: {diagnostic.PRECHECK_STEP}\n{pad}  with:\n{pad}    script: |\n{body}\n"
                f"{pad}- name: Next\n")
    return text(6), text(4)


BAD_TIME = "2000-02-30T04:34:00Z"
READ_COMMENT = "issues=read; pull_requests=read"


def precheck_opener(data, calls, override=None):
    """The control as the pre-check reads it: thread page with the PR's state, and `getComment`."""
    def extra(method, path, request):
        found = override(method, path, request) if override else None
        if found is not None:
            return found
        match = re.fullmatch(r"/repos/octo/repo/issues/comments/([0-9]+)", path)
        if method == "GET" and match:
            for page in data["rest_timeline_pages"]:
                for event in page:
                    if event["event"] == "commented" and str(event["id"]) == match[1]:
                        return response(200, {k: v for k, v in event.items() if k != "event"},
                                        x_accepted_github_permissions="issues=read; pull_requests=read")
            return response(404, {"message": "Not Found"})
        if method == "POST" and "isCrossRepository" in request.get("query", ""):
            served = json.loads(base(method, API + path, {}, json.dumps(request).encode(), None).body)
            served["data"]["repository"]["pullRequest"].update(data.get("precheck_state", {
                "state": "OPEN", "isDraft": False, "isCrossRepository": False}))
            return response(200, served)
        return None
    base = stage_opener(data, [], None)
    return stage_opener(data, calls, extra)


class PrecheckStageTest(unittest.TestCase):
    """T008: the pre-check stage runs the reviewed inline script unchanged in the Node host (research.md R3, R5)."""

    @classmethod
    def setUpClass(cls):
        cls.reference = control_reference()

    def run_stage(self, data=None, override=None, ref=None, **changes):
        data = data or control()
        calls = []
        transport = diagnostic.Transport("octo/repo", 14, opener=precheck_opener(data, calls, override))
        options = dict(approved_head=data["head"], revision=REVISION, identify=lambda transport: True, lock_text=LOCK_TEXT,
                       source_text=SOURCE_TEXT)
        options.update(changes)
        result = diagnostic.run_precheck_stage(transport, triage_sweep, ref or self.reference, **options)
        return result, transport, calls

    def assertOutcome(self, result, outcome, reason):
        self.assertEqual((result.outcome, result.reason), (outcome, reason))

    def test_pinned_digest_is_the_reviewed_script_in_both_files(self):
        script = diagnostic.step_script(LOCK_TEXT)
        self.assertEqual(script, diagnostic.step_script(SOURCE_TEXT))
        self.assertEqual(hashlib.sha256(script.encode()).hexdigest(), diagnostic.PRECHECK_DIGEST)
        self.assertTrue(script.startswith("// Deterministic pre-check"))

    @needs_node
    def test_node_host_passes_its_syntax_check(self):
        self.assertIsNotNone(NODE, "node is required in CI")
        subprocess.run([NODE, "--check", str(diagnostic.PRECHECK_HOST)], check=True)

    @needs_node
    def test_a_failed_first_read_keeps_the_reviewed_counts_without_observed_ones(self):
        def first_page(view, status):
            def override(method, path, request):
                if (view == "rest" and path == "/repos/octo/repo/issues/14/timeline") or \
                        (view == "graphql" and "timelineItems" in request.get("query", "")):
                    return response(status, {"message": "x"})
            return override
        for view in VIEWS_ORDER:
            for status in (403, 502):
                with self.subTest(view=view, status=status):
                    result, transport, _ = self.run_stage(override=first_page(view, status))
                    self.assertTrue(transport.views["precheck", view].read)
                    self.assertNotEqual(result.outcome, "source skipped")
                    self.assertEqual(result.counts[view], (None, 19, None, 7))

    @needs_node
    def test_malformed_graphql_pagination_is_a_graphql_fault(self):
        for name, data in malformed_label_pages().items():
            with self.subTest(name=name):
                result, transport, _ = self.run_stage(data)
                self.assertOutcome(result, *MALFORMED_PAGINATION.get(name, ("agree", "none")))

    @needs_node
    def test_a_deadline_that_passes_after_the_last_response_stops_the_stage(self):
        # aw_finishcap: the pre-check stage's outcome holds only while its stage and run deadlines do once it's
        # finalized, after the Node child and the last response (FR-006, SC-005).
        def run(seconds, created=NOW):
            data, clock, calls, done = control(), Clock(), [], []
            transport = budgeted(precheck_opener(data, calls), clock, created)
            try:
                return diagnostic.run_precheck_stage(
                    transport, triage_sweep, self.reference, approved_head=data["head"], revision=REVISION,
                    identify=lambda transport: True, lock_text=LOCK_TEXT, source_text=SOURCE_TEXT,
                    unchanged=late(clock, seconds, done, calls))
            finally:
                self.assertEqual(done, [len(calls)])
        result = run(diagnostic.STAGE_SECONDS)
        self.assertOutcome(result, "stopped", "stage time cap")
        self.assertEqual(result.counts, {"rest": (None, 19, None, 7), "graphql": (None, 19, None, 7)})
        self.assertOutcome(run(diagnostic.STAGE_SECONDS - 1), "agree", "none")
        with self.assertRaises(diagnostic.Stop) as stop:
            run(60, created=NOW - diagnostic.RUN_SECONDS + 60)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("run time cap", "run"))

    @needs_node
    def test_a_malformed_comment_continuation_is_a_stage_local_graphql_fault(self):
        # E5024498959: the script's `.node.comments` fails on these shapes; the stage keeps a GraphQL fault.
        data, override = comment_continuation()
        result, _, calls = self.run_stage(data, override)
        self.assertOutcome(result, "agree", "none")
        self.assertTrue(any(b and b"on PullRequestReviewThread" in b for _, _, b in calls))
        for name, body in MALFORMED_CONTINUATIONS.items():
            data, override = comment_continuation(body)
            with self.subTest(name):
                result, transport, _ = self.run_stage(data, override)
                self.assertOutcome(result, "graphql inconsistent", "invalid record")
        with self.subTest("null node"):
            result, _, _ = self.run_stage(*comment_continuation(lambda page: {"data": {"node": None}}))
            self.assertOutcome(result, "equivalence not established", "access differs")
        for body in ({"data": "x"}, {"data": [1]}, {"data": {"repository": 5}}):
            with self.subTest("label envelope", body=body):
                result, _, _ = self.run_stage(override=malformed_envelope("timelineItems", body))
                self.assertOutcome(result, "graphql inconsistent", "invalid record")

    @needs_node
    def test_a_null_node_in_a_reader_connection_is_an_access_difference(self):
        # E5038400414, Q21, Q24: the script's own connections take the Python readers' rule.
        for name in READER_CONNECTIONS:
            with self.subTest("null", connection=name):
                _, _, control_calls = self.run_stage(*(
                    comment_continuation() if name == "continuation comment" else (None, None)))
                result, transport, calls = self.run_stage(*reader_connection(name))
                self.assertOutcome(result, "equivalence not established", "access differs")
                self.assertEqual(result.binding["access"], "unknown")
                self.assertTrue(set(without_enrichment(calls)) <= set(without_enrichment(control_calls)))
                self.assertLessEqual(len(calls), len(control_calls))
                self.assertEqual(transport.sent, len(calls))
            for element in (5, "x", {}, []):
                with self.subTest("non-null", connection=name, element=element):
                    result, transport, _ = self.run_stage(*reader_connection(name, element))
                    self.assertOutcome(result, "graphql inconsistent", "invalid record")
                    self.assertFalse(any(f["kind"] == "access" for f in transport.faults))
        with self.subTest("normal connections"):
            self.assertOutcome(self.run_stage()[0], "agree", "none")
            self.assertOutcome(self.run_stage(*comment_continuation())[0], "agree", "none")
        with self.subTest("missing enrichment node"):
            result, _, _ = self.run_stage(override=missing_enrichment_node)
            self.assertOutcome(result, "graphql inconsistent", "invalid record")

    @needs_node
    def test_actor_body_errors_are_a_graphql_fault_not_access(self):
        # Enrichment `errors` take the same path as the same incomplete result without them: never `access differs`.
        def incomplete(errors):
            def override(method, path, request):
                if "nodes(ids:" in request.get("query", ""):
                    ids = request["variables"]["ids"]
                    body = {"data": {"nodes": [{"id": i, "actor": None if i == ids[0] else {"id": "BOT_x"}}
                                               for i in ids]}}
                    return response(200, dict(body, errors=[{"type": "NOT_FOUND"}]) if errors else body)
            return override
        expected, _, _ = self.run_stage(override=incomplete(False))
        self.assertOutcome(expected, "graphql inconsistent", "invalid record")
        result, transport, _ = self.run_stage(override=incomplete(True))
        self.assertNotEqual(result.reason, "access differs")
        self.assertEqual((result.outcome, result.reason, result.counts),
                         (expected.outcome, expected.reason, expected.counts))
        self.assertEqual(transport.views["precheck", "graphql"].faults, {"invalid"})
        self.assertFalse(any(f["kind"] == "access" for f in transport.faults))

    @needs_node
    def test_the_lock_count_cross_check_uses_starts_before_actor_enrichment(self):
        # E5031496341: the script reads no actor, so its lock counts match the derivation's before enrichment; a
        # missing actor keeps `invalid record`, and a report that really counts differently still differs.
        result, transport, _ = self.run_stage(override=missing_actor)
        self.assertOutcome(result, "graphql inconsistent", "invalid record")
        view = transport.views["precheck", "graphql"]
        self.assertEqual(view.faults, {"invalid"})
        self.assertEqual(result.counts["graphql"][0], 0)
        real = diagnostic.host_precheck

        def miscounted(source, field):
            def host(*args, **kwargs):
                hosted = real(*args, **kwargs)
                hosted.report[source][field] -= 1
                return hosted
            return host
        for override in (None, missing_actor):
            for source in ("labels", "timeline"):
                for field in ("locks", "events", "pages"):
                    with self.subTest(source=source, field=field, actor="missing" if override else "present"), \
                            patch.object(diagnostic, "host_precheck", side_effect=miscounted(source, field)):
                        result, _, _ = self.run_stage(override=override)
                        self.assertOutcome(result, "equivalence not established", "reader decision differs")

    @needs_node
    def test_a_stage_stopped_after_a_read_keeps_which_views_it_requested(self):
        # E5024498948: the script reads its GraphQL label timeline first; the REST view stays untouched.
        def reserve(method, path, request):
            if "timelineItems" in request.get("query", ""):
                raise diagnostic.Stop("rate limit reserve")
        result, transport, _ = self.run_stage(override=reserve)
        self.assertOutcome(result, "stopped", "rate limit reserve")
        self.assertEqual(result.counts, {"graphql": (None, 19, None, 7)})
        line = diagnostic.stage_line("precheck", result.outcome, result.reason, revision=REVISION,
                                     reference="185-v2", counts=result.counts, observed=result.observed)
        self.assertIn(" rest=-/- starts,-/- boundaries graphql=-/19 starts,-/7 boundaries ", line)

    @needs_node
    def test_control_agrees_with_both_views_read(self):
        result, transport, calls = self.run_stage()
        self.assertOutcome(result, "agree", "none")
        self.assertEqual(result.counts, {"rest": (19, 19, 7, 7), "graphql": (19, 19, 7, 7)})
        self.assertEqual(result.binding, {"scope": "demonstrated", "revision": REVISION,
                                          "reader_digest": "demonstrated", "identity": "demonstrated",
                                          "access": "demonstrated", "decision": "demonstrated"})
        self.assertTrue(any(b and b"nodes(ids:" in b for _, _, b in calls))
        self.assertTrue(any(r.purpose == "enrichment" for r in transport.records))
        self.assertTrue(any("/issues/comments/" in r.path for r in transport.records))
        self.assertTrue(all(m in ("GET", "POST") for m, _, _ in calls))

    @needs_node
    def test_an_invalid_first_timeline_page_is_not_followed(self):
        data, calls = control(), []
        self.assertGreater(len(data["rest_timeline_pages"]), 1)
        data["rest_timeline_pages"][0].insert(0, {"id": 8000, "event": ""})
        transport = diagnostic.Transport("octo/repo", 14, opener=precheck_opener(data, calls))
        hosted = diagnostic.host_precheck(transport, diagnostic.step_script(LOCK_TEXT),
                                          {"GITHUB_WORKFLOW_SHA": REVISION, "GITHUB_SERVER_URL": "https://github.com",
                                           "BLOCKED_USERS": ""})
        self.assertTrue(hosted.failed)
        self.assertEqual(hosted.report["reason"], "invalid timeline event")
        self.assertEqual(sum(urlsplit(url).path.endswith("/timeline") for _, url, _ in calls), 1)

    def run_script(self, script, **changes):
        lock_text, source_text = step_texts(script)
        return self.run_stage(lock_text=lock_text, source_text=source_text,
                              pinned_digest=hashlib.sha256(script.encode()).hexdigest(), **changes)

    @needs_node
    def test_the_scripts_own_head_read_must_show_the_authorized_head(self):
        # E5033269766, adjacent: the script's final `pulls.get` is a head observation too, between equal outer reads.
        for name, shown in (("another head", "b" * 40), ("an unreadable head", "not-a-sha"),
                            ("the authorized head", control()["head"])):
            reads = []

            def override(method, path, request):
                if path == "/repos/octo/repo/pulls/14":
                    reads.append(1)
                    pull = control()["pull"]
                    if len(reads) == 2:
                        pull["head"]["sha"] = shown
                    return response(200, pull, x_accepted_github_permissions=accepted(path))
            with self.subTest(name):
                result, transport, _ = self.run_stage(override=override)
                self.assertEqual(len(reads), 3)
                if shown == control()["head"]:
                    self.assertOutcome(result, "agree", "none")
                else:
                    self.assertOutcome(result, "observation changed", "head changed")
                    self.assertEqual(result.binding["decision"], "demonstrated")
                self.assertEqual(transport.heads, [("precheck", shown)])

    def test_a_moved_head_is_a_scope_mismatch_before_the_script_runs(self):
        def moved(method, path, request):
            if path == "/repos/octo/repo/pulls/14":
                pull = control()["pull"]
                pull["head"]["sha"] = "b" * 40
                return response(200, pull)
        with patch.object(diagnostic, "host_precheck") as host:
            result, _, calls = self.run_stage(override=moved)
        self.assertOutcome(result, "equivalence not established", "scope mismatch")
        host.assert_not_called()
        self.assertEqual(history_calls(calls), [])

    def test_script_bytes_extraction_and_identity_are_proved_before_hosting(self):
        script = diagnostic.step_script(LOCK_TEXT)
        lock_text, source_text = step_texts(script)
        altered = step_texts(script.replace("Deterministic", "Determined"))
        cases = {
            "altered bytes": (dict(lock_text=altered[0], source_text=altered[1]), "reader digest mismatch"),
            "files differ": (dict(source_text=altered[1]), "script extraction failed"),
            "step missing": (dict(lock_text="jobs: {}\n"), "script extraction failed"),
            "step twice": (dict(lock_text=lock_text + lock_text), "script extraction failed"),
            "short revision": (dict(revision="abc"), "reader digest mismatch"),
            "identity unknown": (dict(identify=lambda transport: False), "identity unknown"),
        }
        for name, (changes, reason) in cases.items():
            with self.subTest(name), patch.object(diagnostic, "host_precheck") as host:
                result, _, calls = self.run_stage(**changes)
                self.assertOutcome(result, "equivalence not established", reason)
                host.assert_not_called()
                self.assertEqual(history_calls(calls), [])

    @needs_node
    def test_unexpected_global_method_or_env_read_is_not_equivalent(self):
        scripts = {
            "global": "globalThis.fetch;\n",
            "receiver": "this.unexpected;\n",
            "free name": "require('fs');\n",
            "method": "await github.rest.issues.createComment({});\n",
            "client property": "github.request;\n",
            "env": "process.env.GITHUB_TOKEN;\n",
            "context": "context.payload.issue;\n",
        }
        for name, script in scripts.items():
            with self.subTest(name):
                result, _, calls = self.run_script(script)
                self.assertOutcome(result, "equivalence not established", "unexpected script global")
                self.assertTrue(all(m in ("GET", "POST") for m, _, _ in calls))
                self.assertEqual(history_calls(calls), [])

    PROBE_REPORT = ('let pid = "unreachable", connect = "unreachable";\n'
                    'try { pid = typeof found.pid; } catch {}\n'
                    'try { connect = typeof found.getBuiltinModule("node:net").connect; } catch {}\n'
                    'core.info("Review history: " + JSON.stringify({ pid, connect }));\n')
    SLOPPY_THIS = "(function () { return this; })()"
    PULL = ("(await github.rest.pulls.get({ owner: context.repo.owner, repo: context.repo.repo, "
            "pull_number: Number(context.payload.inputs.item_number) }))")
    ESCAPES = {
        "constructor chain via {}": '({}).constructor.constructor("return process")()',
        "constructor chain via this": 'this.constructor.constructor("return process")()',
        "constructor chain via a sloppy function's this": SLOPPY_THIS + '.constructor.constructor("return process")()',
        "constructor chain via globalThis": 'globalThis.constructor.constructor("return process")()',
        "constructor chain via a github stub method":
            'github.rest.issues.getComment.constructor("return process")()',
        "constructor chain via a delivered response": PULL + '.constructor.constructor("return process")()',
        "constructor chain via a refused call's error":
            'await github.rest.issues.getComment({}).catch(e => e.constructor.constructor("return process")())',
        "eval read from the context global": SLOPPY_THIS + '.eval("process")',
        "Function read from the context global": SLOPPY_THIS + '.Function("return process")()',
        "WebAssembly read from the context global": SLOPPY_THIS + '.WebAssembly.Module',
        "direct eval": 'eval("process")',
        "indirect eval": '(0, eval)("process")',
        "Function": 'Function("return process")()',
        "async function constructor": '(async function () {}).constructor("return process")()',
        "generator function constructor": '(function* () {}).constructor("return process")().next().value',
        "async generator function constructor": '(async function* () {}).constructor("return process")()',
        "WebAssembly.Module": 'new WebAssembly.Module(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0]))',
        "WebAssembly.compile": 'await WebAssembly.compile(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0]))',
    }

    def hosted_script(self, script):
        seen = []
        real = diagnostic.host_precheck

        def spy(*args, **kwargs):
            seen.append(real(*args, **kwargs))
            return seen[-1]
        with patch.dict(os.environ, {"GITHUB_TOKEN": "ghs_" + "x" * 36}), \
                patch.object(diagnostic, "host_precheck", side_effect=spy):
            result, _, calls = self.run_script(script)
        return result, seen[0], calls

    @needs_node
    def test_escape_probes_are_violations_and_never_reach_the_host_process(self):
        """T022: each escape, uncaught or caught by the script, is recorded and finds no host `process` (R3)."""
        _, clean, _ = self.hosted_script("const found = undefined;\n" + self.PROBE_REPORT)
        self.assertEqual((clean.violations, clean.report), ([], {"pid": "unreachable", "connect": "unreachable"}))
        for name, escape in self.ESCAPES.items():
            for form, script in {
                "uncaught": f"const found = {escape};\n" + self.PROBE_REPORT,
                "caught": f"let found;\ntry {{ found = {escape}; }} catch {{ found = undefined; }}\n" + self.PROBE_REPORT,
            }.items():
                with self.subTest(name, form=form):
                    result, hosted, calls = self.hosted_script(script)
                    self.assertOutcome(result, "equivalence not established", "unexpected script global")
                    self.assertNotEqual(hosted.violations, [])
                    self.assertEqual(hosted.env, [])
                    self.assertIn(hosted.report, (None, {"pid": "unreachable", "connect": "unreachable"}))
                    self.assertTrue(all(m in ("GET", "POST") for m, _, _ in calls))
                    self.assertEqual(history_calls(calls), [])

    @needs_node
    def test_the_context_global_holds_no_host_value(self):
        """T022: stubs, the bridge, `deliver` and the scope proxy stay in the bootstrap's closure (R3)."""
        script = ("const names = [];\nconst g = " + self.SLOPPY_THIS + ";\n"
                  "for (const name in g) names.push(name);\n"
                  'for (const name of ["github", "context", "core", "process", "bridge", "deliver", "start", "scope", '
                  '"link", "require", "module"]) if (g[name] !== undefined) names.push(name);\n'
                  'core.info("Review history: " + JSON.stringify({ names }));\n')
        _, hosted, _ = self.hosted_script(script)
        self.assertEqual(hosted.report, {"names": []})

    @needs_node
    def test_the_reported_isolation_escape_produces_no_report(self):
        """E5018654019: the constructor chain no longer reaches the real Node process."""
        script = ('const real = ({}).constructor.constructor("return process")();\n'
                  'core.info("Review history: " + JSON.stringify({ pid: typeof real.pid }));\n')
        result, hosted, _ = self.hosted_script(script)
        self.assertOutcome(result, "equivalence not established", "unexpected script global")
        self.assertIsNone(hosted.report)
        self.assertEqual(hosted.reports, 0)
        self.assertEqual(hosted.error, "script error")

    @needs_node
    def test_a_node_without_the_restricted_context_stops_before_the_script_runs(self):
        """R3 Node runtime: without vm.constants.DONT_CONTEXTIFY the host exits before reading the start message."""
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp, "stdin-read")
            preload = Path(tmp, "no-dont-contextify.mjs")
            preload.write_text(
                'import vm from "node:vm";\nimport { writeFileSync } from "node:fs";\n'
                'Object.defineProperty(vm, "constants", { value: {}, configurable: true, writable: true });\n'
                f'process.on("exit", () => writeFileSync({json.dumps(str(marker))}, '
                'String(process.stdin.bytesRead ?? 0)));\n')
            wrapper = Path(tmp, "node")
            wrapper.write_text(f'#!/bin/sh\nexec {shlex.quote(NODE)} --import {shlex.quote(str(preload))} "$@"\n')
            wrapper.chmod(0o700)
            result, _, calls = self.run_stage(node=str(wrapper))
            self.assertOutcome(result, "stopped", "diagnostic error")
            self.assertEqual(marker.read_text(), "0")
        self.assertEqual(history_calls(calls), [])

    @needs_node
    def test_the_host_gets_no_token_and_the_dispatch_context(self):
        script = ('core.info("Review history: " + JSON.stringify({ number: context.payload.inputs.item_number, '
                  'event: context.eventName, sha: process.env.GITHUB_WORKFLOW_SHA, '
                  'decision: String(context.payload.inputs.decision_id) }));\n')
        seen = []
        real = diagnostic.host_precheck

        def spy(*args, **kwargs):
            seen.append(real(*args, **kwargs))
            return seen[-1]
        with patch.dict(os.environ, {"GITHUB_TOKEN": "ghs_" + "x" * 36}), \
                patch.object(diagnostic, "host_precheck", side_effect=spy):
            self.run_script(script)
        self.assertEqual(seen[0].env, [])
        self.assertEqual(seen[0].violations, [])
        self.assertEqual(seen[0].report, {"number": "14", "event": "workflow_dispatch", "sha": REVISION,
                                          "decision": "undefined"})

    @needs_node
    def test_a_hung_script_stops_at_the_stage_time_cap_and_the_child_is_killed(self):
        with patch.object(diagnostic, "STAGE_SECONDS", 0.5):
            result, _, _ = self.run_script("for (;;) {}\n")
        self.assertOutcome(result, "stopped", "stage time cap")

    BIG = 1 << 20
    STALLED_CALL = '{"type":"hello","env":[]}\n{"type":"call","id":1,"name":"pull","args":{}}\n'

    def host_child(self, tmp, body, deadline, script):
        """Run `host_precheck` against a stub child with a 1 MiB reply; the child, the calls and the elapsed time."""
        stub = Path(tmp, "node")
        stub.write_text(body)
        stub.chmod(0o700)
        calls, children, real = [], [], subprocess.Popen

        def opener(method, url, headers, body, timeout):
            calls.append(url)
            return response(200, {"head": {"sha": "a" * 40}, "padding": "x" * self.BIG},
                            x_accepted_github_permissions=accepted("/repos/octo/repo/pulls/14"),
                            x_ratelimit_remaining="4999", x_ratelimit_limit="5000")

        def spawn(*args, **kwargs):
            children.append(real(*args, **kwargs))
            return children[-1]
        budget = diagnostic.Budget(time.time)
        budget.ready = True
        transport = diagnostic.Transport("octo/repo", 14, opener=opener, budget=budget)
        with patch.object(diagnostic, "STAGE_SECONDS", 0.5 if deadline == "stage" else 60):
            transport.begin_stage("precheck")
        if deadline == "run":
            budget.run_deadline = time.time() + 0.5
        started = time.monotonic()
        with patch.object(diagnostic.subprocess, "Popen", side_effect=spawn):
            try:
                outcome = diagnostic.host_precheck(transport, script, {}, node=str(stub))
            except diagnostic.Stop as stop:
                outcome = stop
        return outcome, children, calls, time.monotonic() - started

    def test_a_child_that_stops_reading_stdin_stops_at_the_earlier_deadline_and_is_killed(self):
        """E5037707395: the start message and a reply are written under the stage or run deadline, then cleaned up."""
        sleep = shlex.quote(shutil.which("sleep"))
        stalls = {"start message": "", "reply": self.STALLED_CALL}
        for scope, reason in (("stage", "stage time cap"), ("run", "run time cap")):
            for name, lines in stalls.items():
                with self.subTest(name, scope=scope), tempfile.TemporaryDirectory() as tmp:
                    # Never reads its stdin; ends by itself only after 5 seconds. A small start message fits the pipe.
                    body = f"#!/bin/sh\nprintf '%s' {shlex.quote(lines)}\nexec {sleep} 5\n"
                    outcome, children, calls, elapsed = self.host_child(tmp, body, scope,
                                                                        "" if lines else "x" * self.BIG)
                    self.assertIsInstance(outcome, diagnostic.Stop)
                    self.assertEqual((outcome.reason, outcome.scope), (reason, scope))
                    self.assertLess(elapsed, 4)
                    self.assertEqual(len(children), 1)
                    self.assertEqual(children[0].returncode, -signal.SIGKILL)
                    self.assertEqual(len(calls), 1 if lines else 0)

    def test_a_child_that_reads_its_stdin_receives_large_messages_whole(self):
        """E5037707395 control: a 1 MiB start message and a 1 MiB reply arrive whole, within the deadline."""
        with tempfile.TemporaryDirectory() as tmp:
            body = (f"#!{sys.executable}\nimport json, sys\n"
                    "start = json.loads(sys.stdin.readline())\n"
                    f"sys.stdout.write({self.STALLED_CALL!r})\nsys.stdout.flush()\n"
                    "reply = json.loads(sys.stdin.readline())\n"
                    'print(json.dumps({"type": "done", "reports": 1, "report": {"script": len(start["script"]), '
                    '"padding": len(reply["value"]["padding"]), "id": reply["id"]}}), flush=True)\n')
            outcome, children, calls, elapsed = self.host_child(tmp, body, "stage", "x" * self.BIG)
        self.assertIsInstance(outcome, diagnostic.HostResult)
        self.assertEqual(outcome.report, {"script": self.BIG, "padding": self.BIG, "id": 1})
        self.assertEqual((outcome.env, outcome.reports, outcome.failed), ([], 1, False))
        self.assertEqual(len(calls), 1)
        self.assertLess(elapsed, 0.5)

    @needs_node
    def test_closed_draft_or_fork_returns_before_any_history_read(self):
        for name, state in {"closed": {"state": "CLOSED", "isDraft": False, "isCrossRepository": False},
                            "draft": {"state": "OPEN", "isDraft": True, "isCrossRepository": False},
                            "fork": {"state": "OPEN", "isDraft": False, "isCrossRepository": True}}.items():
            with self.subTest(name):
                data = control()
                data["precheck_state"] = state
                result, transport, _ = self.run_stage(data)
                self.assertOutcome(result, "source skipped", "not read")
                self.assertFalse(any(r.stage == "precheck" and r.view in ("rest", "graphql") and r.purpose == "reader"
                                     and "timeline" in r.path for r in transport.records))

    @needs_node
    def test_a_report_that_differs_from_the_derivation_is_a_reader_decision_difference(self):
        real = diagnostic.host_precheck
        for name, change in {
            "label events": lambda r: r["labels"].update(events=r["labels"]["events"] + 1),
            "label locks": lambda r: r["labels"].update(locks=18),
            "timeline pages": lambda r: r["timeline"].update(pages=r["timeline"]["pages"] + 1),
            "timeline skipped": lambda r: r.update(timeline="not required"),
            "coverage": lambda r: r.update(coverage="partial"),
        }.items():
            def altered(*args, change=change, **kwargs):
                hosted = real(*args, **kwargs)
                change(hosted.report)
                return hosted
            with self.subTest(name), patch.object(diagnostic, "host_precheck", side_effect=altered):
                result, _, _ = self.run_stage()
                self.assertOutcome(result, "equivalence not established", "reader decision differs")

        def flipped(*args, **kwargs):
            hosted = real(*args, **kwargs)
            hosted.needs_triage = "false" if hosted.needs_triage == "true" else "true"
            return hosted
        with patch.object(diagnostic, "host_precheck", side_effect=flipped):
            result, _, _ = self.run_stage()
        self.assertOutcome(result, "agree", "none")

    @needs_node
    def test_start_categories_need_a_start_difference(self):
        # R5: a reported start category needs derived starts that differ from the reviewed ones.
        real = diagnostic.host_precheck
        for category in ("missing round start", "round starts disagree"):
            def thrown(*args, category=category, **kwargs):
                hosted = real(*args, **kwargs)
                hosted.failed, hosted.report, hosted.reports = True, {"reason": category}, 1
                return hosted
            for views in (("rest",), ("graphql",), ("rest", "graphql")):
                ref = flipped_reference(views=views)
                with self.subTest(category=category, flipped=views), \
                        patch.object(diagnostic, "host_precheck", side_effect=thrown):
                    result, _, _ = self.run_stage(ref=ref)
                    self.assertOutcome(result, "equivalence not established", "reader decision differs")

    @needs_node
    def test_auxiliary_faults_by_request_purpose(self):
        def comment(change):
            def override(method, path, request):
                if method == "GET" and "/issues/comments/" in path:
                    found = precheck_opener(control(), [])("GET", API + path, {}, None, None)
                    body = json.loads(found.body)
                    change(body)
                    return response(200, body, x_accepted_github_permissions="issues=read; pull_requests=read")
            return override

        def node(payload):
            def override(method, path, request):
                if method == "POST" and "on IssueComment" in request.get("query", ""):
                    return response(200, payload)
            return override

        def status(match, code):
            def override(method, path, request):
                if method == "GET" and match in path:
                    return response(code, {"message": "x"})
            return override
        unstamped_comment = comment(lambda c: c.update(created_at=BAD_TIME, updated_at=BAD_TIME))
        unstamped_node = node({"data": {"node": dict(control()["issue_comment_nodes"]["IC_9401"], createdAt=BAD_TIME)}})
        cases = {
            "null comment": (lambda m, p, r: response(200, None, x_accepted_github_permissions=READ_COMMENT)
                             if m == "GET" and "/issues/comments/" in p else None, "rest incomplete"),
            "non-string login": (comment(lambda c: c["user"].update(login=5)), "rest incomplete"),
            # The node matches the REST comment, so the script reaches `stamp()`.
            "unstamped comment": (lambda m, p, r: unstamped_comment(m, p, r) or unstamped_node(m, p, r),
                                  "rest incomplete"),
            "null issue comment data": (node({"data": None}), "graphql inconsistent"),
            "ghost comment author": (comment(lambda c: c.update(user={"login": "ghost"})), "access differs"),
            "hidden comment author": (comment(lambda c: c.update(user=None)), "access differs"),
            "issue comment errors": (node({"errors": [{"message": "x"}]}), "access differs"),
            "issue comment missing": (node({"data": {"node": None}}), "access differs"),
            "permission denied": (status("/permission", 403), "access differs"),
            "permission not found": (status("/permission", 404), "access differs"),
            "comment not found": (status("/issues/comments/", 404), "access differs"),
            "unclassifiable permission": (lambda m, p, r: response(200, {"permission": "admin", "role_name": "read"})
                                          if p.endswith("/permission") else None, "access differs"),
        }
        for name, (override, expected) in cases.items():
            with self.subTest(name):
                data = None
                result, _, calls = self.run_stage(data, override=override)
                if expected == "access differs":
                    self.assertOutcome(result, "equivalence not established", "access differs")
                else:
                    self.assertEqual(result.outcome, expected)
                self.assertNotEqual(result.outcome, "agree")
                self.assertTrue(all(m in ("GET", "POST") for m, _, _ in calls))

    @needs_node
    def test_every_boundary_ineligible_reports_not_required_and_matches(self):
        quiet = control()
        quiet["collaborator_permissions"]["maintainer-a"].update(permission="read", role_name="read")
        seen, derived_views, real, real_derive = [], [], diagnostic.host_precheck, diagnostic.derive

        def spy(*args, **kwargs):
            seen.append(real(*args, **kwargs))
            return seen[-1]

        def derive_spy(*args, **kwargs):
            derived_views.append(real_derive(*args, **kwargs))
            return derived_views[-1]
        ref = control_reference(quiet)
        with patch.object(diagnostic, "host_precheck", side_effect=spy), \
                patch.object(diagnostic, "derive", side_effect=derive_spy):
            result, transport, _ = self.run_stage(quiet, ref=ref)
        self.assertEqual(seen[0].report["timeline"], "not required")
        boundaries = derived_views[-1].views["graphql"].boundaries
        self.assertGreaterEqual(len(boundaries), 7)
        self.assertFalse(any(b["eligible"] for b in boundaries))
        self.assertOutcome(result, "source skipped", "not read")
        self.assertEqual(result.binding["decision"], "demonstrated")
        self.assertFalse(transport.views["precheck", "rest"].read)

    def staged(self, data, override=None, ref_data=None, **changes):
        """Run the stage with its reference from `ref_data` (else `data`); return the result, transport, host report
        and derivation."""
        ref, seen, derivations = control_reference(ref_data or data), [], []
        real_host, real_derive = diagnostic.host_precheck, diagnostic.derive

        def host(*args, **kwargs):
            seen.append(real_host(*args, **kwargs))
            return seen[-1]

        def derive(*args, **kwargs):
            derivations.append(real_derive(*args, **kwargs))
            return derivations[-1]
        with patch.object(diagnostic, "host_precheck", side_effect=host), \
                patch.object(diagnostic, "derive", side_effect=derive):
            result, transport, _ = self.run_stage(data, override=override, ref=ref, **changes)
        return result, transport, seen[0].report, derivations[-1]

    def assertEscalation(self, derivation, present):
        self.assertTrue(derivation.views["graphql"].read)
        for view in (v for v in derivation.views.values() if v.read):
            self.assertEqual(view.faults, set())
            found = [(b["instruction_id"], b["reply_id"], b["eligible"]) for b in view.boundaries
                     if b["thread_id"] == "PRRT_T08"]
            self.assertEqual(found, [("802", "803", True)] if present else [])

    @needs_node
    def test_a_source_the_script_rejects_keeps_its_escalation_boundary(self):
        def comment(change):
            def override(method, path, request):
                if method == "GET" and path.endswith("/issues/comments/9401"):
                    body = json.loads(precheck_opener(control(), [])("GET", API + path, {}, None, None).body)
                    change(body)
                    return response(200, body, x_accepted_github_permissions="issues=read; pull_requests=read")
            return override
        rest = {
            "other id": lambda c: c.update(id=9499),
            "foreign html_url": lambda c: c.update(html_url="https://github.com/other/repo/pull/14#issuecomment-9401"),
            "app-posted": lambda c: c.update(performed_via_github_app={"id": 1}),
            "edited": lambda c: c.update(updated_at="2000-01-03T04:36:00Z"),
            "minimized": lambda c: c.update(minimized=True),
            "bot": lambda c: c["user"].update(type="Bot"),
            "non-writer": lambda c: c["user"].update(login="reader-a"),
            "blocked": lambda c: c["user"].update(login="blocked-a"),
            "numeric body": lambda c: c.update(body=123),
            "edited with a non-string login": lambda c: (c.update(updated_at="2000-01-03T04:36:00Z"),
                                                         c["user"].update(login=5)),
        }
        node = {
            "node edited": {"lastEditedAt": "2000-01-03T04:35:00Z"}, "node minimized": {"isMinimized": True},
            "node bot": {"author": {"__typename": "Bot", "login": "maintainer-a"}},
            "node login": {"author": {"__typename": "User", "login": "maintainer-b"}},
            "node body": {"body": "triage: apply E801 @0123456789ac"},
            "node time": {"createdAt": "2000-01-03T04:34:01Z"},
            "numeric node body": {"body": 123},
        }
        isolated = control()
        for thread in isolated["review_threads"]:
            thread["isResolved"] = thread["id"] == "PRRT_T08"
        isolated["collaborator_permissions"]["reader-a"] = {"permission": "read", "role_name": "read"}
        result, _, report, derivation = self.staged(isolated)
        self.assertEqual(report["timeline"], "not required")
        self.assertEscalation(derivation, False)
        self.assertOutcome(result, "source skipped", "not read")
        for name, change in [*rest.items(), *node.items()]:
            with self.subTest(name):
                data = copy.deepcopy(isolated)
                override = None
                if name in rest:
                    override = comment(change)
                    # A rejected source gives the same derivation as an edited node; the stage still uses `override`.
                    data["issue_comment_nodes"]["IC_9401"]["lastEditedAt"] = "2000-01-03T04:35:00Z"
                    ref_data = copy.deepcopy(data)
                    data["issue_comment_nodes"]["IC_9401"]["lastEditedAt"] = None
                else:
                    data["issue_comment_nodes"]["IC_9401"].update(change)
                    ref_data = data
                result, _, report, derivation = self.staged(data, override, ref_data=ref_data,
                                                            blocked_users="blocked-a")
                self.assertNotEqual(report["timeline"], "not required")
                self.assertEscalation(derivation, True)
                self.assertOutcome(result, "agree", "none")
        # `c.user?.type` rejects any other user shape without throwing; the source's author is then unknown, an
        # access difference for the stage rather than a stop of the run (R5, T019).
        for user in (5, "maintainer-a", True, ["maintainer-a"]):
            with self.subTest("non-mapping user", user=user):
                result, _, _, _ = self.staged(copy.deepcopy(isolated), comment(lambda c: c.update(user=user)),
                                              blocked_users="blocked-a")
                self.assertOutcome(result, "equivalence not established", "access differs")

    @needs_node
    def test_a_non_mapping_thread_author_is_the_scripts_missing_author(self):
        # `c.author?.__typename` is undefined for any other author shape, so the script throws its missing-author
        # access category instead of a shape error; the replay records the same access difference (R5, T019).
        for index in (1, 2, 3):
            for author in (5, "maintainer-a", ["maintainer-a"], True):
                with self.subTest(index=index, author=author):
                    data = control()
                    data["review_threads"][0]["comments"]["nodes"][index]["author"] = author
                    result, _, _, derivation = self.staged(data, ref_data=control())
                    self.assertTrue(derivation.access)
                    self.assertEqual({s: v.faults for s, v in derivation.views.items()},
                                     {"rest": set(), "graphql": set()})
                    self.assertFalse(derivation.boundaries_known)
                    self.assertOutcome(result, "equivalence not established", "access differs")

    @needs_node
    def test_a_node_key_the_script_finds_missing_is_a_rejection_not_a_fault(self):
        # R5: `groupSource` compares each node key with `!==`, so a missing one rejects the source where
        # `original_response` would raise; the pre-check's replay follows the script, not the gates reader.
        isolated = control()
        for thread in isolated["review_threads"]:
            thread["isResolved"] = thread["id"] == "PRRT_T08"
        ref_data = copy.deepcopy(isolated)
        ref_data["issue_comment_nodes"]["IC_9401"]["lastEditedAt"] = "2000-01-03T04:35:00Z"
        for key in ("databaseId", "body", "createdAt", "lastEditedAt", "isMinimized", "author", "all"):
            with self.subTest(key):
                data = copy.deepcopy(isolated)
                node = data["issue_comment_nodes"]["IC_9401"]
                if key == "all":
                    node.clear()
                else:
                    del node[key]
                result, _, report, derivation = self.staged(data, ref_data=ref_data)
                self.assertNotEqual(report["timeline"], "not required")
                self.assertEscalation(derivation, True)
                self.assertOutcome(result, "agree", "none")

    @needs_node
    def test_an_extra_author_field_the_script_accepts_is_a_reader_decision_difference(self):
        data = control()
        for thread in data["review_threads"]:
            thread["isResolved"] = thread["id"] == "PRRT_T08"
        data["issue_comment_nodes"]["IC_9401"]["author"]["extra"] = 1
        result, _, report, derivation = self.staged(data)
        # The unchanged script credits the source and reads no REST; the independent derivation keeps the boundary.
        self.assertEqual(report["timeline"], "not required")
        self.assertEscalation(derivation, True)
        self.assertOutcome(result, "equivalence not established", "reader decision differs")

    def two_sources(self):
        data = control()
        for thread in data["review_threads"]:
            thread["isResolved"] = thread["id"] == "PRRT_T08"
        page = data["rest_timeline_pages"][0]
        index = next(i for i, e in enumerate(page) if e["event"] == "commented")
        source = dict(page[index], id=9402, node_id="IC_9402", created_at="2000-01-03T04:35:00Z",
                      updated_at="2000-01-03T04:35:00Z",
                      html_url="https://github.com/octo/repo/pull/14#issuecomment-9402")
        page.insert(index + 1, source)
        data["issue_comment_nodes"]["IC_9402"] = dict(data["issue_comment_nodes"]["IC_9401"], databaseId="9402",
                                                      createdAt="2000-01-03T04:35:00Z")
        comments = next(t for t in data["review_threads"] if t["id"] == "PRRT_T08")["comments"]["nodes"]
        comments.append(dict(comments[-1], databaseId="805", url="https://github.com/octo/repo/pull/14#discussion_r805",
                             createdAt="2000-01-03T04:39:00Z",
                             body=comments[-1]["body"].replace("issuecomment-9401", "issuecomment-9402")))
        return data

    def first_source(self, data, change):
        def override(method, path, request):
            if method == "GET" and path.endswith("/issues/comments/9401"):
                body = json.loads(precheck_opener(data, [])("GET", API + path, {}, None, None).body)
                change(body)
                return response(200, body, x_accepted_github_permissions="issues=read; pull_requests=read")
        return override

    @needs_node
    def test_a_rejected_source_then_a_valid_completion_credits_the_completion(self):
        data = self.two_sources()
        result, transport, report, derivation = self.staged(
            data, self.first_source(data, lambda c: c.update(created_at="not a time")))
        self.assertEqual(report["timeline"], "not required")
        self.assertTrue(any(r.path.endswith("/issues/comments/9402") for r in transport.records))
        self.assertEscalation(derivation, False)
        self.assertOutcome(result, "source skipped", "not read")
        self.assertFalse(transport.views["precheck", "rest"].read)

    # Comments the script rejects before their node read, though they carry the accepted source's `node_id`.
    SHARED_NODE = {
        "foreign": lambda c: c.update(node_id="IC_9402",
                                      html_url="https://github.com/other/repo/pull/14#issuecomment-9401"),
        "edited": lambda c: c.update(node_id="IC_9402", updated_at="2000-01-03T04:36:00Z"),
        "numeric body": lambda c: c.update(node_id="IC_9402", body=123),
        "accepted id": lambda c: c.update(node_id="IC_9402", id=9402),
        "accepted id, edited": lambda c: c.update(node_id="IC_9402", id=9402, updated_at="2000-01-03T04:36:00Z"),
        "accepted id, other action": lambda c: c.update(node_id="IC_9402", id=9402,
                                                        body="triage: reject E801 @0123456789ab -- no"),
    }

    @needs_node
    def test_a_rejected_source_sharing_an_accepted_node_id_is_not_replayed(self):
        # E5025010589: the rejected 9401 is read first; 9402 completes the thread and its node is the only one read.
        for name, change in self.SHARED_NODE.items():
            with self.subTest(name):
                data = self.two_sources()
                result, transport, report, derivation = self.staged(data, self.first_source(data, change))
                self.assertEqual([r.request["variables"]["id"] for r in transport.records
                                  if r.purpose == "auxiliary" and r.path == "/graphql"], ["IC_9402"])
                self.assertEqual(report["timeline"], "not required")
                self.assertEscalation(derivation, False)
                self.assertOutcome(result, "source skipped", "not read")

    @needs_node
    def test_a_rejected_source_leaves_the_thread_its_accepted_twin_completed(self):
        # E5025010589: 9402 completes PRRT_T08 first; the rejected 9401, named only by a second thread, keeps that
        # thread's boundary and takes nothing from PRRT_T08.
        data = self.two_sources()
        threads = data["review_threads"]
        thread = next(t for t in threads if t["id"] == "PRRT_T08")
        del thread["comments"]["nodes"][-2]
        other = copy.deepcopy(thread)
        other["id"] = "PRRT_T08B"
        for c in other["comments"]["nodes"]:
            number = str(int(c["databaseId"]) + 1000)
            c.update(url=c["url"].replace(c["databaseId"], number), databaseId=number,
                     body=c["body"].replace("E801", "E1801").replace("issuecomment-9402", "issuecomment-9401"))
        threads.insert(threads.index(thread) + 1, other)
        for source in [*(e for page in data["rest_timeline_pages"] for e in page if e["event"] == "commented"),
                       data["issue_comment_nodes"]["IC_9401"], data["issue_comment_nodes"]["IC_9402"]]:
            source["body"] = source["body"].replace("E801 @", "E801 E1801 @")
        ref_data = copy.deepcopy(data)
        ref_data["issue_comment_nodes"]["IC_9401"]["lastEditedAt"] = "2000-01-03T04:35:00Z"
        for name, change in self.SHARED_NODE.items():
            with self.subTest(name):
                result, _, _, derivation = self.staged(data, self.first_source(data, change), ref_data=ref_data)
                self.assertEscalation(derivation, False)
                for view in derivation.views.values():
                    self.assertEqual([(b["instruction_id"], b["reply_id"], b["eligible"]) for b in view.boundaries
                                      if b["thread_id"] == "PRRT_T08B"], [("1802", "1803", True)])
                self.assertOutcome(result, "agree", "none")

    @needs_node
    def test_a_refused_node_id_of_any_shape_is_an_access_difference(self):
        # R5: a `node_id` the API refuses is an API error; no shape of it may stop the run.
        for value in ("bad", 5, ["bad"], {"bad": 1}):
            with self.subTest(node_id=value):
                data = self.two_sources()
                comment = self.first_source(data, lambda c: c.update(node_id=value))

                def override(method, path, request):
                    if method == "POST" and request["variables"].get("id") == value:
                        return response(200, {"errors": [{"message": "bad ID"}]})
                    return comment(method, path, request)
                result, _, _, _ = self.staged(data, override)
                self.assertOutcome(result, "equivalence not established", "access differs")

    @needs_node
    def test_a_reached_throw_before_a_valid_completion_is_rest_incomplete(self):
        data = self.two_sources()
        result, transport, report, _ = self.staged(data, self.first_source(data, lambda c: c["user"].update(login=5)))
        self.assertEqual(report["timeline"], "unknown")
        self.assertFalse(any(r.path.endswith("/issues/comments/9402") for r in transport.records))
        self.assertOutcome(result, "rest incomplete", "invalid record")
        self.assertFalse(transport.views["precheck", "rest"].read)

    # A comment the script throws on, then the same fault behind an earlier condition that rejects the comment.
    REACHED_THROWS = {
        "login": lambda c: c["user"].update(login=5),
        "time": lambda c: c.update(created_at="nope", updated_at="nope"),
    }
    UNREACHED_THROWS = {
        "login, edited": lambda c: (c["user"].update(login=5), c.update(updated_at="2000-01-03T04:36:00Z")),
        "login, numeric body": lambda c: (c["user"].update(login=5), c.update(body=123)),
        "login, foreign": lambda c: (c["user"].update(login=5), c.update(
            html_url="https://github.com/other/repo/pull/14#issuecomment-9401")),
        "login, other id": lambda c: (c["user"].update(login=5), c.update(id=9402)),
        "login, bot": lambda c: c["user"].update(login=5, type="Bot"),
        "false login": lambda c: c["user"].update(login=False),
        "time, node differs": lambda c: c.update(created_at="nope", updated_at="nope"),
    }

    @needs_node
    def test_a_later_throw_is_not_blamed_on_a_rejected_source(self):
        # R5: a field the reader never reaches gives no fault. The source is the last read before the next thread's
        # `invalid review comment`, a reason `groupSource` never gives, so the script didn't throw on the source.
        for reached, cases in ((True, self.REACHED_THROWS), (False, self.UNREACHED_THROWS)):
            for name, change in cases.items():
                with self.subTest(name, reached=reached):
                    data = self.two_sources()
                    thread = next(t for t in data["review_threads"] if t["id"] == "PRRT_T08")
                    del thread["comments"]["nodes"][-1]
                    broken = json.loads(json.dumps(data["review_threads"][-1]))
                    broken.update(id="PRRT_T99", isResolved=False)
                    for index, comment in enumerate(broken["comments"]["nodes"]):
                        comment["databaseId"] = str(9901 + index)
                    broken["comments"]["nodes"][0]["url"] = ""
                    data["review_threads"].append(broken)
                    if reached and name == "time":
                        data["issue_comment_nodes"]["IC_9401"]["createdAt"] = "nope"
                    result, _, report, _ = self.staged(data, self.first_source(data, change), ref_data=control())
                    self.assertEqual(report["reason"], "review data unavailable or invalid" if reached
                                     else "invalid review comment")
                    self.assertOutcome(result, "rest incomplete" if reached else "graphql inconsistent",
                                       "invalid record")

    @needs_node
    def test_a_node_read_the_script_stops_at_is_not_blamed_on_its_source(self):
        # E5034153418: `stamp()` on the source's `created_at` runs only past `const { node }` and `!node` on an
        # object node. A node read the script throws on, or rejects before a later thread's untyped throw, is the
        # record it stopped at: its source's unreached time gives no REST fault.
        cases = [({"data": None}, False, False), ({}, False, False), ({"data": {}}, True, False),
                 ({"data": {"node": "x"}}, True, False), ({"data": {"node": 5}}, True, False),
                 (None, False, True), (None, True, True)]
        for envelope, later, reached in cases:
            with self.subTest(envelope=envelope, later=later):
                data = self.two_sources()
                thread = next(t for t in data["review_threads"] if t["id"] == "PRRT_T08")
                del thread["comments"]["nodes"][-1]
                if later:
                    broken = json.loads(json.dumps(data["review_threads"][-1]))
                    broken.update(id="PRRT_T99", isResolved=False)
                    for index, comment in enumerate(broken["comments"]["nodes"]):
                        comment["databaseId"] = str(9901 + index)
                    broken["comments"]["nodes"][0]["createdAt"] = "nope"
                    data["review_threads"].append(broken)
                data["issue_comment_nodes"]["IC_9401"]["createdAt"] = "nope"
                source = self.first_source(data, lambda c: c.update(created_at="nope", updated_at="nope"))

                def override(method, path, request, envelope=envelope, source=source):
                    if envelope is not None and method == "POST" and request["variables"].get("id") == "IC_9401":
                        return response(200, envelope)
                    return source(method, path, request)
                result, _, report, derivation = self.staged(data, override, ref_data=control())
                self.assertEqual(report["reason"], "review data unavailable or invalid")
                self.assertEqual(derivation.views["rest"].faults, {"invalid"} if reached else set())
                if reached and later:
                    # The source's time and the later thread's time are both possible throw sites (Q77 A).
                    self.assertOutcome(result, "equivalence not established", "fault source unknown")
                else:
                    self.assertOutcome(result, "rest incomplete" if reached else "graphql inconsistent",
                                       "invalid record")

    def later_thread(self, data, change):
        """Drop the second source's completion so the script reads on, then add an open thread `change` breaks."""
        thread = next(t for t in data["review_threads"] if t["id"] == "PRRT_T08")
        del thread["comments"]["nodes"][-1]
        broken = json.loads(json.dumps(data["review_threads"][-1]))
        broken.update(id="PRRT_T99", isResolved=False)
        for index, comment in enumerate(broken["comments"]["nodes"]):
            comment["databaseId"] = str(9901 + index)
        change(broken["comments"]["nodes"])
        data["review_threads"].append(broken)
        return data

    # Later thread values the script throws on without a category of its own: untyped throw sites (R5, Q77).
    UNTYPED_LATER = {
        "time": lambda cs: cs[0].update(createdAt="nope"),
        "zero id": lambda cs: cs[0].update(databaseId="0"),
        "text id": lambda cs: cs[0].update(databaseId="x"),
        "duplicate id": lambda cs: cs[0].update(databaseId=control()["review_threads"][0]["comments"]["nodes"][0][
            "databaseId"]),
    }

    def unknown_case(self, change, later, ref_data=None, override=None, time=False, **changes):
        data = self.later_thread(self.two_sources(), later)
        if time:
            data["issue_comment_nodes"]["IC_9401"]["createdAt"] = "nope"
        source = self.first_source(data, change)

        def combined(method, path, request):
            return (override and override(method, path, request)) or source(method, path, request)
        return self.staged(data, combined, ref_data=ref_data or control(), **changes)

    @needs_node
    def test_an_unproven_fault_source_is_unknown(self):
        # E5034153418, Q76 A, Q77 A: a source the script may have thrown on, then a later thread value it may have
        # thrown on instead. The records can't tell which, so neither view is blamed and nothing agrees.
        for reached, cases in ((True, self.REACHED_THROWS), (False, self.UNREACHED_THROWS)):
            for name, change in cases.items():
                for later_name, later in self.UNTYPED_LATER.items():
                    with self.subTest(name, reached=reached, later=later_name):
                        result, _, report, derivation = self.unknown_case(change, later,
                                                                          time=reached and name == "time")
                        self.assertEqual(report["reason"], "review data unavailable or invalid")
                        self.assertEqual({s: v.faults for s, v in derivation.views.items()},
                                         {"rest": {"invalid"}, "graphql": {"invalid"}})
                        self.assertTrue(derivation.source_unknown)
                        self.assertOutcome(result, "equivalence not established", "fault source unknown")
                        self.assertEqual(result.binding["decision"], "demonstrated")

    @needs_node
    def test_a_proven_fault_source_keeps_its_view(self):
        # Controls: one possible throw site, or a typed later value, keeps precise attribution.
        for later_name, later in self.UNTYPED_LATER.items():
            with self.subTest("no source fault", later=later_name):
                result, _, report, derivation = self.unknown_case(lambda c: None, later)
                self.assertEqual(report["reason"], "review data unavailable or invalid")
                self.assertFalse(derivation.source_unknown)
                self.assertOutcome(result, "graphql inconsistent", "invalid record")
        for name, change in self.REACHED_THROWS.items():
            for later_name, later in (("none", lambda cs: None),
                                      ("typed url", lambda cs: cs[0].update(url="")),
                                      ("typed body", lambda cs: cs[0].update(body=5))):
                with self.subTest(name, later=later_name):
                    result, _, report, derivation = self.unknown_case(change, later, time=name == "time")
                    self.assertEqual(report["reason"], "review data unavailable or invalid")
                    self.assertFalse(derivation.source_unknown)
                    self.assertOutcome(result, "rest incomplete", "invalid record")

    @needs_node
    def test_an_unknown_fault_source_yields_to_earlier_outcomes(self):
        change, later = self.REACHED_THROWS["login"], self.UNTYPED_LATER["time"]
        reads = []

        def moved(method, path, request):
            if path == "/repos/octo/repo/pulls/14":
                reads.append(1)
                pull = control()["pull"]
                if len(reads) == 2:
                    pull["head"]["sha"] = "b" * 40
                return response(200, pull, x_accepted_github_permissions=accepted(path))
        result, _, _, _ = self.unknown_case(change, later, override=moved)
        self.assertOutcome(result, "observation changed", "head changed")
        result, _, _, derivation = self.unknown_case(change, later, unchanged=lambda: False)
        self.assertTrue(derivation.source_unknown)
        self.assertOutcome(result, "observation changed", "input changed")
        data = self.later_thread(self.two_sources(), later)
        data["rest_timeline_pages"][-1].append({"id": 6999, "node_id": "LE_S99", "event": "labeled",
                                                "created_at": "2000-01-05T00:00:00Z",
                                                "actor": dict(lock_events(data)[0]["actor"]),
                                                "label": {"name": "sdd:review-triage", "color": "ededed"}})
        data["graphql_label_pages"][-1]["nodes"].append({"id": "LE_S99", "createdAt": "2000-01-05T00:00:00Z",
                                                         "label": {"name": "sdd:review-triage"}})
        result, _, _, derivation = self.staged(data, self.first_source(data, change), ref_data=control())
        self.assertTrue(derivation.source_unknown)
        self.assertOutcome(result, "observation changed", "drift")

        real_derive = diagnostic.derive

        def stopped(*args, **kwargs):
            self.assertTrue(real_derive(*args, **kwargs).source_unknown)
            raise diagnostic.Stop("stage request cap", "stage")
        data, ref = self.later_thread(self.two_sources(), later), control_reference(control())
        with patch.object(diagnostic, "derive", side_effect=stopped):
            result, _, _ = self.run_stage(data, override=self.first_source(data, change), ref=ref)
        self.assertOutcome(result, "stopped", "stage request cap")

        def refused(*args, **kwargs):
            derivation = real_derive(*args, **kwargs)
            self.assertTrue(derivation.source_unknown)
            derivation.access = True
            return derivation
        with patch.object(diagnostic, "derive", side_effect=refused):
            result, _, _ = self.run_stage(data, override=self.first_source(data, change), ref=ref)
        self.assertOutcome(result, "equivalence not established", "access differs")

        def faulted(transport, stage, *args, **kwargs):
            # A recorded transport fault names its view: the source is then not unproven (R5).
            transport.faults.append({"stage": stage, "purpose": "auxiliary", "view": None, "kind": "invalid",
                                     "path": "/repos/octo/repo/issues/comments/9401"})
            return real_derive(transport, stage, *args, **kwargs)
        with patch.object(diagnostic, "derive", side_effect=faulted):
            result, _, _ = self.run_stage(data, override=self.first_source(data, change), ref=ref)
        self.assertOutcome(result, "rest incomplete", "invalid record")

    @needs_node
    def test_a_rejected_source_then_a_faulty_node_leaves_rest_clean(self):
        # The script throws on the accepted second source's node read itself: the only possible site is GraphQL.
        for name, change in self.UNREACHED_THROWS.items():
            with self.subTest(name):
                data = self.two_sources()
                source = self.first_source(data, change)

                def override(method, path, request, source=source):
                    if method == "POST" and request["variables"].get("id") == "IC_9402":
                        return response(200, {"data": None})
                    return source(method, path, request)
                result, _, report, derivation = self.staged(data, override, ref_data=control())
                self.assertEqual(report["reason"], "review data unavailable or invalid")
                self.assertEqual(derivation.views["rest"].faults, set())
                self.assertFalse(derivation.source_unknown)
                self.assertOutcome(result, "graphql inconsistent", "invalid record")

    def test_gates_and_sweep_never_leave_a_fault_source_unknown(self):
        # Their derivation replays the reader's own code, which locates its throw: no thrown flag, no unknown.
        runner = StageRunnerTest()
        runner.reference = control_reference()
        for stage in ("gates", "sweep"):
            for later_name, later in self.UNTYPED_LATER.items():
                with self.subTest(stage=stage, later=later_name):
                    result, _, _ = runner.run_stage(stage, self.later_thread(self.two_sources(), later))
                    self.assertNotEqual(result.reason, "fault source unknown")
                    self.assertNotEqual(result.outcome, "agree")

    @needs_node
    def test_an_out_of_order_comment_gives_the_same_class_as_gates(self):
        data = control()
        data["review_threads"][0]["comments"]["nodes"][1]["createdAt"] = "2000-01-03T00:00:10Z"
        seen, real = [], diagnostic.host_precheck

        def spy(*args, **kwargs):
            seen.append(real(*args, **kwargs))
            return seen[-1]
        with patch.object(diagnostic, "host_precheck", side_effect=spy):
            result, _, _ = self.run_stage(data)
        self.assertEqual((seen[0].failed, seen[0].report["reason"]), (True, "invalid review comment"))
        gates = StageRunnerTest()
        gates.reference = self.reference
        expected, _, _ = gates.run_stage("gates", data)
        self.assertEqual((result.outcome, result.reason), (expected.outcome, expected.reason))
        self.assertEqual(result.outcome, "graphql inconsistent")



class PrecheckRunner:
    """`run_stage(stage, ...)` for the pre-check, so T007's precedence cases run unchanged for it (T009)."""

    def __init__(self):
        self.runner = PrecheckStageTest()
        self.runner.reference = control_reference()

    def run_stage(self, stage, data=None, override=None, ref=None, **changes):
        assert stage == "precheck"
        return self.runner.run_stage(data, override, ref, **changes)


@needs_node
class PrecheckPrecedenceTest(OutcomePrecedenceTest):
    """T009: research.md R6 for the pre-check: the same seven fault classes and precedence cases as T007."""
    STAGES = ("precheck",)

    @classmethod
    def setUpClass(cls):
        cls.runner = PrecheckRunner()

    def test_rest_unread_with_graphql_read_is_source_skipped(self):
        quiet = control()
        for thread in quiet["review_threads"]:
            thread["isResolved"] = False
        result, transport, _ = self.runner.run_stage("precheck", quiet, ref=control_reference(quiet))
        self.assertEqual((result.outcome, result.reason), ("source skipped", "not read"))
        self.assertEqual((transport.views["precheck", "rest"].read, transport.views["precheck", "graphql"].read),
                         (False, True))

    def test_removing_the_latest_start_before_a_boundary_reply(self):
        views = derived().views
        for source in ("rest", "graphql"):
            boundary = min((b for b in views[source].boundaries if b["eligible"]), key=lambda b: b["utc"])
            latest = next(s for s in views[source].starts if s["event_id"] == boundary["start_event_id"])
            data = control()
            if source == "rest":
                for page in data["rest_timeline_pages"]:
                    page[:] = [e for e in page if str(e.get("id")) != latest["event_id"]
                               and e.get("node_id") != latest["event_id"]]
            else:
                for page in data["graphql_label_pages"]:
                    page["nodes"] = [n for n in page["nodes"] if n["id"] != latest["event_id"]]
            expected = "rest incomplete" if source == "rest" else "graphql inconsistent"
            with self.subTest(source):
                self.assertEqual({o for o, _ in self.outcomes(data=data).values()}, {expected})

    def test_access_faults_win_over_source_faults_and_skips(self):
        for name, mutate in {
            "missing reply author": lambda d: d["review_threads"][0]["comments"]["nodes"][1].update(author=None),
            "ghost decision author": lambda d: d["review_threads"][0]["comments"]["nodes"][2].update(
                author={"__typename": "User", "login": "ghost"}),
        }.items():
            for extra in ("none", "rest omission", "quiet"):
                data = control()
                mutate(data)
                if extra == "rest omission":
                    for page in data["rest_timeline_pages"]:
                        page[:] = [e for e in page if e not in lock_events(control())[:1]]
                if extra == "quiet":
                    for thread in data["review_threads"]:
                        thread["isResolved"] = False
                with self.subTest(name=name, extra=extra):
                    self.assertBoth(("equivalence not established", "access differs"), data=data)

    def test_a_thread_fault_before_the_rest_read_is_graphql_inconsistent_not_skipped(self):
        data = control()
        data["review_threads"][0]["isResolved"] = "yes"
        result, transport, _ = self.runner.run_stage("precheck", data)
        self.assertEqual(result.outcome, "graphql inconsistent")
        self.assertFalse(transport.views["precheck", "rest"].read)


UTC_TEXT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


APPROVAL_ID = "9001"
WORKFLOW = ".github/workflows/review-history-diagnostic.yml"
CI_WORKFLOW = ".github/workflows/ci.yml"
# actions/setup-node v7.2.0 (research.md R3 Node runtime, Q73 B).
SETUP_NODE_USES = "actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce"
SETUP_NODE_INPUTS = {"node-version": "24", "package-manager-cache": "false", "token": "''"}


def setup_node_inputs(step):
    """The `with:` inputs of one setup-node step's text, comments removed."""
    lines = [re.sub(r"\s+#.*$", "", line).rstrip() for line in step.splitlines()]
    start = next(i for i, line in enumerate(lines) if line.strip() == "with:")
    indent = len(lines[start]) - len(lines[start].lstrip(" "))
    inputs = {}
    for line in lines[start + 1:]:
        if line.strip() and len(line) - len(line.lstrip(" ")) <= indent:
            break
        if line.strip():
            key, value = line.strip().split(":", 1)
            inputs[key] = value.strip()
    return inputs


def workflow_diff_skip_reason(name_status):
    """Q74 A: why the merge-base workflow comparison doesn't apply, or None while the feature adds the workflow."""
    if f"A\t{WORKFLOW}" in name_status.splitlines():
        return None
    return f"the diff from the merge base doesn't add {WORKFLOW} (feature merged)"
INPUTS = {"pr": "14", "approval": APPROVAL_ID, "reference": "185-v2"}
AUTH_ENV = {"GITHUB_REPOSITORY": "octo/repo", "GITHUB_ACTOR": "maintainer-a", "GITHUB_REF": "refs/heads/main",
            "DEFAULT_BRANCH": "main", "GITHUB_RUN_ID": "7", "GITHUB_RUN_NUMBER": "42", "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_WORKFLOW_REF": f"octo/repo/{WORKFLOW}@refs/heads/main", "SDD_MAINTAINERS": "maintainer-a",
            "BLOCKED_USERS": ""}


def approval_body(**changes):
    named = {"repository": "octo/repo", "pr": "14", "head": "a" * 40, "reference": "185-v2", "workflow": WORKFLOW,
             "run-number": "42"}
    named.update(changes)
    lines = [f"{key}: {value}" for key, value in named.items() if value is not None]
    return "Approved for exactly one run.\n\nreview-history-diagnostic approval\n" + "\n".join(lines) + "\n\nThanks."


LISTING = f"https://api.github.com/repos/octo/repo/actions/workflows/{WORKFLOW.rsplit('/', 1)[1]}/runs"


def listed_runs(count, *, first=100):
    """Other runs of the diagnostic, each carrying an unrelated approval ID."""
    return [{"id": first + i, "run_number": i + 1, "display_title": f"Review history diagnostic (PR 14, approval {5000 + i})"}
            for i in range(count)]


def listing_pages(runs, *, size=100, total=None):
    """Split a run listing into GitHub's envelope pages of `size` runs."""
    total = len(runs) if total is None else total
    return [{"total_count": total, "workflow_runs": runs[i:i + size]} for i in range(0, len(runs), size)] or \
        [{"total_count": total, "workflow_runs": []}]


class AuthOpener:
    """The authorization reads (contracts/dispatch-and-approval.md); anything else is recorded as a history read."""

    def __init__(self, *, comment=None, run=None, runs=None, permissions=None, head="a" * 40, status=None,
                 pages=None, links=None):
        self.calls, self.status, self.pages, self.links = [], status or {}, pages, links or {}
        self.comment = {"id": int(APPROVAL_ID), "user": {"login": "maintainer-a", "type": "User"},
                        "body": approval_body(), "created_at": utc(NOW - 3600), "updated_at": utc(NOW - 3600)}
        self.comment.update(comment or {})
        self.run = {"id": 7, "run_number": 42, "run_attempt": 1, "path": WORKFLOW, "created_at": utc(NOW - 60),
                    "display_title": f"Review history diagnostic (PR 14, approval {APPROVAL_ID})"}
        self.run.update(run or {})
        self.runs = [self.run] if runs is None else runs
        self.permissions = {"maintainer-a": {"permission": "admin", "role_name": "admin"},
                            "reader-b": {"permission": "read", "role_name": "read"}}
        self.permissions.update(permissions or {})
        self.head = head

    def __call__(self, method, url, headers, body, timeout):
        path = urlsplit(url).path
        self.calls.append((method, path))
        rate = {"x_ratelimit_remaining": "4000", "x_ratelimit_limit": "5000"}
        if path in self.status:
            found = self.status[path]
            return found if isinstance(found, diagnostic.Response) else response(found, {"message": "x"}, **rate)
        if path == "/rate_limit":
            return response(200, {"resources": {api: {"remaining": 4000, "limit": 5000} for api in ("core", "graphql")}})
        if path == "/repos/octo/repo/actions/runs/7":
            return response(200, self.run, **rate)
        if path == f"/repos/octo/repo/issues/comments/{APPROVAL_ID}":
            return response(200, self.comment, **rate)
        if path == "/repos/octo/repo/pulls/14":
            return response(200, {"head": {"sha": self.head}, "state": "open"}, **rate)
        if path == f"/repos/octo/repo/actions/workflows/{WORKFLOW.rsplit('/', 1)[1]}/runs":
            pages = self.pages or [{"total_count": len(self.runs), "workflow_runs": self.runs}]
            index = int(dict(parse_qsl(urlsplit(url).query)).get("page", "1"))
            link = self.links.get(index, f'<{LISTING}?per_page=100&page={index + 1}>; rel="next"'
                                  if index < len(pages) else None)
            return response(200, pages[index - 1], **rate, **({"link": link} if link else {}))
        prefix = "/repos/octo/repo/collaborators/"
        if path.startswith(prefix):
            found = self.permissions.get(path[len(prefix):-len("/permission")])
            return response(200, found, **rate) if found else response(404, {"message": "Not Found"}, **rate)
        return response(500, {"message": "not an authorization read"}, **rate)

    def history(self):
        return [c for c in self.calls if c[1].endswith("/timeline") or c[1] == "/graphql"]


class AuthorizationTest(unittest.TestCase):
    """T010: authorization and single use (contracts/dispatch-and-approval.md, research.md R7, SC-008)."""

    def authorize(self, opener=None, env=None, inputs=None, codeowners=""):
        opener = opener or AuthOpener()
        transport = diagnostic.Transport("octo/repo", 14, opener=opener, budget=diagnostic.Budget(Clock()))
        self.transport = transport
        values = dict(AUTH_ENV, **(env or {}))
        try:
            found = diagnostic.authorize(transport, dict(INPUTS, **(inputs or {})), values, codeowners=codeowners)
        except diagnostic.AuthorizationRefused as refusal:
            self.assertEqual(refusal.scope, "run")
            self.assertIn(refusal.reason, diagnostic.REASONS)
            found = refusal.reason
        self.assertEqual(opener.history(), [])
        return found, opener

    def refused(self, reason, **kwargs):
        found, opener = self.authorize(**kwargs)
        self.assertEqual(found, reason)
        return opener

    def test_the_control_approval_authorizes_and_reads_in_contract_order(self):
        found, opener = self.authorize()
        self.assertIsInstance(found, diagnostic.Authorization)
        self.assertEqual((found.comment_id, found.author, found.run_number, found.run_attempt, found.workflow,
                          found.prior_use), (9001, "maintainer-a", 42, 1, WORKFLOW, False))
        self.assertEqual(found.named["head"], "a" * 40)
        self.assertEqual([path for _, path in opener.calls], [
            "/rate_limit", "/repos/octo/repo/actions/runs/7", "/repos/octo/repo/collaborators/maintainer-a/permission",
            f"/repos/octo/repo/issues/comments/{APPROVAL_ID}", "/repos/octo/repo/collaborators/maintainer-a/permission",
            "/repos/octo/repo/pulls/14", "/repos/octo/repo/actions/workflows/review-history-diagnostic.yml/runs"])
        self.assertTrue(all(method == "GET" for method, _ in opener.calls))

    def test_bad_inputs_and_branch_refuse_before_any_api_call(self):
        for inputs in ({"pr": "014"}, {"pr": "x"}, {"approval": "0"}, {"approval": "1" * 21}, {"reference": "Bad"},
                       {"reference": "../x"}, {"pr": None}):
            with self.subTest(inputs=inputs):
                self.assertEqual(self.refused("bad input", inputs=inputs).calls, [])
        for env in ({"GITHUB_REF": "refs/heads/feature"}, {"DEFAULT_BRANCH": ""}, {"GITHUB_REF": "refs/pull/14/merge"}):
            with self.subTest(env=env):
                self.assertEqual(self.refused("not default branch", env=env).calls, [])

    def test_two_concurrent_dispatches_naming_one_approval(self):
        other = {"id": 8, "run_number": 43, "run_attempt": 1, "path": WORKFLOW, "created_at": utc(NOW - 50),
                 "display_title": f"Review history diagnostic (PR 14, approval {APPROVAL_ID})"}
        # The second dispatch got run number 43: it never matches the approval, whatever the listing shows.
        self.refused("run number mismatch", env={"GITHUB_RUN_NUMBER": "43", "GITHUB_RUN_ID": "7"},
                     opener=AuthOpener(run={"run_number": 43}))
        # A complete listing of only this run authorizes ...
        found, _ = self.authorize(opener=AuthOpener(runs=[AuthOpener().run]))
        self.assertIsInstance(found, diagnostic.Authorization)
        # ... and one that also lists the other run naming the approval refuses (Q69).
        self.refused("approval reused", opener=AuthOpener(runs=[other, AuthOpener().run]))

    def test_a_rerun_is_refused_even_when_everything_else_matches(self):
        self.refused("rerun", env={"GITHUB_RUN_ATTEMPT": "2"}, opener=AuthOpener(run={"run_attempt": 2}))
        self.refused("rerun", env={"GITHUB_RUN_ATTEMPT": "2"})

    def test_a_lagging_or_empty_listing_is_never_proof(self):
        # A listing that doesn't show this run yet refuses and consumes the approval (Q59).
        for runs in ([], listed_runs(3)):
            with self.subTest(len(runs)):
                self.refused("approval reused", opener=AuthOpener(runs=runs))
        found, _ = self.authorize(opener=AuthOpener(runs=[AuthOpener().run]))
        self.assertIsInstance(found, diagnostic.Authorization)
        # An empty listing doesn't rescue a run that failed an earlier check.
        self.refused("rerun", env={"GITHUB_RUN_ATTEMPT": "2"}, opener=AuthOpener(runs=[]))
        self.refused("approval edited", opener=AuthOpener(runs=[], comment={"updated_at": utc(NOW - 1800)}))

    def test_a_listing_showing_prior_use_refuses(self):
        earlier = dict(AuthOpener().run, id=5, run_number=40, created_at=utc(NOW - 3000))
        current = AuthOpener().run
        # Paired listings that both show this run and differ only in the earlier run's approval ID (Q65).
        for title in (f"Review history diagnostic (PR 14, approval {APPROVAL_ID})",
                      f"Review history diagnostic (PR 99, approval {APPROVAL_ID})"):
            with self.subTest(title):
                self.refused("approval reused", opener=AuthOpener(runs=[current, dict(earlier, display_title=title)]))
        unrelated = dict(earlier, display_title="Review history diagnostic (PR 14, approval 90011)")
        found, _ = self.authorize(opener=AuthOpener(runs=[current, unrelated]))
        self.assertIsInstance(found, diagnostic.Authorization)

    def test_a_listed_run_without_a_readable_display_title_refuses(self):
        # The run's `name` is the fixed workflow name, never evidence about the approval it carries.
        earlier = dict(AuthOpener().run, id=5, run_number=40, created_at=utc(NOW - 3000),
                       name="Review history diagnostic")
        earlier.pop("display_title", None)
        current = AuthOpener().run
        for title in (..., None, 90011, ["Review history diagnostic (PR 14, approval 90011)"]):
            other = dict(earlier) if title is ... else dict(earlier, display_title=title)
            with self.subTest(title=title):
                self.refused("approval reused", opener=AuthOpener(runs=[current, other]))
        found, _ = self.authorize(opener=AuthOpener(runs=[current, dict(
            earlier, display_title="Review history diagnostic (PR 14, approval 90011)")]))
        self.assertIsInstance(found, diagnostic.Authorization)

    def test_an_earlier_use_on_a_later_page_refuses(self):
        # T020: check 7 reads the complete listing, not only its first page (R7).
        current, earlier = AuthOpener().run, dict(AuthOpener().run, id=5, run_number=40)
        runs = [current] + listed_runs(148)
        self.refused("approval reused", opener=AuthOpener(pages=listing_pages(runs + [earlier])))
        found, opener = self.authorize(opener=AuthOpener(pages=listing_pages(runs + listed_runs(1, first=900))))
        self.assertIsInstance(found, diagnostic.Authorization)
        listing = [path for _, path in opener.calls if path.endswith("/runs")]
        self.assertEqual(len(listing), 2)
        self.assertEqual(self.transport.budget.run_requests, len(opener.calls))

    def test_an_incomplete_listing_refuses_before_any_history_read(self):
        current = AuthOpener().run
        full = [current] + listed_runs(99)
        foreign = '<https://api.example.com/repos/octo/repo/actions/workflows/review-history-diagnostic.yml/runs?page=2>; rel="next"'
        other_path = '<https://api.github.com/repos/octo/repo/actions/runs/7?page=2>; rel="next"'
        cases = {
            "repeated next URL": dict(pages=listing_pages(full + listed_runs(1, first=900)),
                                      links={1: f'<{LISTING}?per_page=100>; rel="next"'}),
            "foreign next URL": dict(pages=listing_pages(full + listed_runs(1, first=900)), links={1: foreign}),
            "next URL on another path": dict(pages=listing_pages(full + listed_runs(1, first=900)), links={1: other_path}),
            # A continuation keeps the listing's query and only advances `page` by one (R7, R8).
            "next URL adding a filter": dict(pages=listing_pages(full + listed_runs(1, first=900)),
                                             links={1: f'<{LISTING}?per_page=100&page=2&status=success>; rel="next"'}),
            "next URL changing the page size": dict(pages=listing_pages(full + listed_runs(1, first=900)),
                                                    links={1: f'<{LISTING}?per_page=50&page=2>; rel="next"'}),
            "next URL dropping the query": dict(pages=listing_pages(full + listed_runs(1, first=900)),
                                                links={1: f'<{LISTING}?page=2>; rel="next"'}),
            "next URL skipping a page": dict(pages=listing_pages(full + listed_runs(1, first=900)),
                                             links={1: f'<{LISTING}?per_page=100&page=3>; rel="next"'}),
            "next URL with a repeated page": dict(pages=listing_pages(full + listed_runs(1, first=900)),
                                                  links={1: f'<{LISTING}?per_page=100&page=2&page=2>; rel="next"'}),
            "page of another shape": dict(pages=[full]),
            "string total_count": dict(pages=[{"total_count": "100", "workflow_runs": full}]),
            "short middle page": dict(pages=listing_pages(full[:99] + listed_runs(2, first=900), size=99, total=101)),
            "changed total_count": dict(pages=[listing_pages(full, total=101)[0],
                                               listing_pages(listed_runs(1, first=900), total=102)[0]]),
            "duplicate ID": dict(pages=listing_pages(full + [full[-1]])),
            "missing ID": dict(pages=listing_pages(full + listed_runs(1, first=900), total=102)),
            "listing lags behind this run": dict(pages=listing_pages(listed_runs(150))),
            "more than 20 pages": dict(pages=listing_pages([current] + listed_runs(2000))),
            "empty last page after a full page": dict(pages=listing_pages(full) + [{"total_count": 100, "workflow_runs": []}]),
            "last page over 100 runs": dict(pages=[{"total_count": 101, "workflow_runs": full + listed_runs(1, first=900)}]),
            # E5032502044: totals that reconcile don't show exhaustion while the response still advertises a later
            # page without a usable `next` (R7, R8).
            "last page advertised later": dict(pages=listing_pages(full), links={
                1: f'<{LISTING}?per_page=100&page=2>; rel="last", <{LISTING}?per_page=100&page=1>; rel="first"'}),
            "unreadable last page": dict(pages=listing_pages(full), links={1: f'<{LISTING}?per_page=100&page=two>; rel="last"'}),
            "unquoted next": dict(pages=listing_pages(full), links={1: f'<{LISTING}?per_page=100&page=2>; rel=next'}),
            "next among other relations": dict(pages=listing_pages(full),
                                               links={1: f'<{LISTING}?per_page=100&page=2>; rel="next last"'}),
        }
        for name, kwargs in cases.items():
            with self.subTest(name):
                self.refused("approval reused", opener=AuthOpener(**kwargs))
        with self.subTest("run request cap reached during the listing"), patch.object(diagnostic, "RUN_REQUESTS", 8):
            self.refused("approval reused", opener=AuthOpener(pages=listing_pages([current] + listed_runs(299))))
        # Explicit exhaustion: no `next` in any form and no `last` page beyond this one.
        two = listing_pages(full + listed_runs(1, first=900))
        for name, kwargs in {
                "last page naming itself": dict(pages=listing_pages(full),
                                                links={1: f'<{LISTING}?per_page=100&page=1>; rel="last"'}),
                "first and prev only": dict(pages=two, links={
                    2: f'<{LISTING}?per_page=100&page=1>; rel="prev", <{LISTING}?per_page=100&page=1>; rel="first", '
                       f'<{LISTING}?per_page=100&page=2>; rel="last"'})}.items():
            with self.subTest(name):
                found, _ = self.authorize(opener=AuthOpener(**kwargs))
                self.assertIsInstance(found, diagnostic.Authorization)

    def test_an_unparseable_listing_link_refuses_without_another_read(self):
        # E5037302323: a `next` or `last` target the URL parser rejects can't show the listing complete.
        full = [AuthOpener().run] + listed_runs(99)
        for target in UNPARSEABLE_TARGETS:
            for rel, pages in (("next", listing_pages(full + listed_runs(1, first=900))), ("last", listing_pages(full))):
                with self.subTest(target=target, rel=rel):
                    opener = self.refused("approval reused",
                                          opener=AuthOpener(pages=pages, links={1: f'<{target}>; rel="{rel}"'}))
                    self.assertEqual([path for _, path in opener.calls if path.endswith("/runs")],
                                     ["/repos/octo/repo/actions/workflows/review-history-diagnostic.yml/runs"])

    def test_a_complete_twenty_page_listing_counts_toward_the_run_request_cap(self):
        # Q61: the listing shares the run cap with the stages; reaching it later stops the run, not the check.
        found, opener = self.authorize(opener=AuthOpener(pages=listing_pages([AuthOpener().run] + listed_runs(1999))))
        self.assertIsInstance(found, diagnostic.Authorization)
        self.assertEqual(len([path for _, path in opener.calls if path.endswith("/runs")]), 20)
        transport, sent = self.transport, self.transport.budget.run_requests
        self.assertEqual(sent, 26)
        with self.assertRaises(diagnostic.Stop) as stop:
            for stage in ("gates", "sweep", "precheck"):
                transport.begin_stage(stage)
                for _ in range(diagnostic.STAGE_REQUESTS):
                    transport.get_json(f"{transport.api_url}/repos/octo/repo/pulls/14", purpose="reader")
                    sent += 1
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("run request cap", "run"))
        self.assertEqual((transport.stage, sent), ("precheck", diagnostic.RUN_REQUESTS))

    def test_a_wrong_run_number_or_workflow_refuses(self):
        self.refused("run number mismatch", opener=AuthOpener(comment={"body": approval_body(**{"run-number": "41"})}))
        self.refused("run number mismatch", opener=AuthOpener(comment={"body": approval_body(workflow=".github/workflows/ci.yml")}))
        self.refused("run number mismatch", env={"GITHUB_WORKFLOW_REF": "octo/repo/.github/workflows/ci.yml@refs/heads/main"})
        self.refused("run number mismatch", opener=AuthOpener(run={"run_number": 41}))
        self.refused("run number mismatch", opener=AuthOpener(run={"path": ".github/workflows/ci.yml"}))
        self.refused("rerun", opener=AuthOpener(run={"run_attempt": 2}))

    def test_a_run_created_before_its_approval_refuses(self):
        # The run record is created at NOW - 60; an approval written at or after that can't have preceded it.
        for created in (utc(NOW - 60), utc(NOW - 30)):
            with self.subTest(created):
                self.refused("approval predates run check failed",
                             opener=AuthOpener(comment={"created_at": created, "updated_at": created}))

    def test_an_edited_approval_refuses(self):
        # Edited after the run was created, and edited between two runs to name a later run number while the
        # listing lags (Q23).
        self.refused("approval edited", opener=AuthOpener(comment={"updated_at": utc(NOW - 10)}))
        self.refused("approval edited", opener=AuthOpener(runs=[], comment={"updated_at": utc(NOW - 1800)}))

    def test_unreadable_values_refuse_with_their_checks_reason_never_stopped(self):
        run_path, comment_path = "/repos/octo/repo/actions/runs/7", f"/repos/octo/repo/issues/comments/{APPROVAL_ID}"
        permission = "/repos/octo/repo/collaborators/maintainer-a/permission"
        cases = [
            ("run values missing", dict(env={"GITHUB_RUN_NUMBER": ""})),
            ("run values missing", dict(env={"GITHUB_RUN_ATTEMPT": "one"})),
            ("run values missing", dict(env={"GITHUB_WORKFLOW_REF": ""})),
            ("run values missing", dict(env={"GITHUB_RUN_ID": "x"})),
            ("run values missing", dict(opener=AuthOpener(status={run_path: 404}))),
            ("run values missing", dict(opener=AuthOpener(run={"run_attempt": None}))),
            ("run values missing", dict(opener=AuthOpener(run={"path": None}))),
            ("run values missing", dict(opener=AuthOpener(comment={"created_at": "yesterday"}))),
            ("run values missing", dict(opener=AuthOpener(comment={"updated_at": None}))),
            ("visibility uncertain", dict(opener=AuthOpener(status={"/rate_limit": 403}))),
            ("actor not maintainer", dict(opener=AuthOpener(status={permission: 403}))),
            ("actor not maintainer", dict(opener=AuthOpener(permissions={"maintainer-a": {"permission": "odd"}}))),
            ("approval missing", dict(opener=AuthOpener(status={comment_path: 404}))),
            ("approval missing", dict(opener=AuthOpener(status={comment_path: response(200, b"not json")}))),
            ("approval malformed", dict(opener=AuthOpener(comment={"body": None}))),
            ("approval mismatch", dict(opener=AuthOpener(status={"/repos/octo/repo/pulls/14": 404}))),
            ("approval mismatch", dict(opener=AuthOpener(head=None))),
            ("approval reused", dict(opener=AuthOpener(status={
                "/repos/octo/repo/actions/workflows/review-history-diagnostic.yml/runs": 403}))),
            ("approval reused", dict(opener=AuthOpener(runs=[{"id": 9, "display_title": None}]))),
        ]
        for reason, kwargs in cases:
            with self.subTest(reason=reason, kwargs=kwargs):
                self.refused(reason, **kwargs)

    def test_maintainer_rule_reuses_sdd_maintainers_codeowners_permission_and_blocked_users(self):
        owners = "* @maintainer-a @org/team\n"
        found, _ = self.authorize(env={"SDD_MAINTAINERS": ""}, codeowners=owners)
        self.assertIsInstance(found, diagnostic.Authorization)
        self.refused("actor not maintainer", env={"SDD_MAINTAINERS": ""}, codeowners="")
        self.refused("actor not maintainer", env={"SDD_MAINTAINERS": "someone-else"}, codeowners=owners)
        for blocked in ("maintainer-a", "x, Maintainer-A", "maintainer-a[bot]"):
            with self.subTest(blocked=blocked):
                self.refused("actor not maintainer", env={"BLOCKED_USERS": blocked})
        self.refused("actor not maintainer", env={"GITHUB_ACTOR": "reader-b", "SDD_MAINTAINERS": "maintainer-a reader-b"})
        self.refused("actor not maintainer", env={"GITHUB_ACTOR": "outsider"})
        self.refused("actor not maintainer", env={"GITHUB_ACTOR": ""})

    def test_the_approval_author_must_be_a_maintainer(self):
        env = {"SDD_MAINTAINERS": "maintainer-a reader-b"}
        for user in ({"login": "reader-b", "type": "User"}, {"login": "outsider", "type": "User"},
                     {"login": "maintainer-a[bot]", "type": "Bot"}, None, {"login": None}):
            with self.subTest(user=user):
                self.refused("approval author not maintainer", env=env, opener=AuthOpener(comment={"user": user}))
        self.refused("approval author not maintainer", env={"BLOCKED_USERS": "reader-b", **env},
                     opener=AuthOpener(comment={"user": {"login": "reader-b", "type": "User"}},
                                       permissions={"reader-b": {"permission": "write", "role_name": "write"}}))

    def test_malformed_duplicated_or_mismatched_approval_blocks(self):
        block = approval_body().split("\n\n")[1]
        malformed = [
            "no block here",
            approval_body() + "\n\n" + block,
            approval_body(head=None),
            approval_body(**{"run-number": None}),
            approval_body().replace("pr: 14\n", "pr: 14\npr: 14\n"),
            approval_body().replace("run-number: 42", "run-number: 42\nextra: 1"),
            approval_body().replace("repository: octo/repo\npr: 14", "pr: 14\nrepository: octo/repo"),
            approval_body(head="A" * 40), approval_body(head="a" * 39), approval_body(pr="014"),
            approval_body(**{"run-number": "x"}), approval_body(reference="Bad"),
            approval_body().replace("head: ", "head:"),
        ]
        for body in malformed:
            with self.subTest(body=body):
                self.refused("approval malformed", opener=AuthOpener(comment={"body": body}))
        for change in ({"repository": "octo/other"}, {"pr": "15"}, {"reference": "185-v3"}, {"head": "b" * 40}):
            with self.subTest(change=change):
                self.refused("approval mismatch", opener=AuthOpener(comment={"body": approval_body(**change)}))
        self.refused("approval mismatch", opener=AuthOpener(head="b" * 40))
        found, _ = self.authorize(opener=AuthOpener(comment={"body": approval_body().replace("\n", "\r\n")}))
        self.assertIsInstance(found, diagnostic.Authorization)

    def test_rate_limit_and_run_record_come_before_every_other_authorization_read(self):
        for reason, opener in (
                ("rate limit reserve", AuthOpener(status={"/rate_limit": response(200, {"resources": {
                    api: {"remaining": 100, "limit": 5000} for api in ("core", "graphql")}})})),
                ("run values missing", AuthOpener(status={"/repos/octo/repo/actions/runs/7": 404}))):
            with self.subTest(reason):
                self.refused(reason, opener=opener)
                self.assertTrue(all(path in ("/rate_limit", "/repos/octo/repo/actions/runs/7")
                                    for _, path in opener.calls))



TOKEN = "ghs_PlantedTokenValue0123456789abcdef"
PLATFORM_ENV = {"GITHUB_API_URL": API, "GITHUB_GRAPHQL_URL": f"{API}/graphql"}
GHE_ENV = {"GITHUB_SERVER_URL": "https://octo.ghe.com", "GITHUB_API_URL": "https://api.octo.ghe.com",
           "GITHUB_GRAPHQL_URL": "https://api.octo.ghe.com/graphql"}
GHES_ENV = {"GITHUB_SERVER_URL": "https://ghes.example.com", "GITHUB_API_URL": "https://ghes.example.com/api/v3",
            "GITHUB_GRAPHQL_URL": "https://ghes.example.com/api/graphql"}
AUTH_PATHS = re.compile(r"/rate_limit|/repos/octo/repo/actions/(?:runs/7|workflows/[^/]+/runs)"
                        rf"|/repos/octo/repo/issues/comments/{APPROVAL_ID}")


def cli_opener(data, calls, auth=None, override=None):
    """Authorization reads from AuthOpener, everything else from the control; every API response carries rate
    headers, as GitHub's do."""
    auth = auth or AuthOpener()
    stage = precheck_opener(data, [], override)

    def opener(method, url, headers, body, timeout):
        calls.append((method, url, body))
        path = urlsplit(url).path
        found = auth(method, url, headers, body, timeout) if AUTH_PATHS.fullmatch(path) else \
            stage(method, url, headers, body, timeout)
        if path != "/rate_limit":
            found.headers.setdefault("x-ratelimit-remaining", "4000")
            found.headers.setdefault("x-ratelimit-limit", "5000")
        return found
    return opener


class CliTest(unittest.TestCase):
    """T011: the CLI entry point and its output (contracts/outcome-log.md, data-model.md Run log shape)."""

    @classmethod
    def setUpClass(cls):
        cls.reference = control_reference()
        cls.revision = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, text=True).strip()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        (self.dir / "refs").mkdir()
        (self.dir / "refs" / "185-v2.json").write_text(json.dumps(self.reference), encoding="utf-8")
        self.output, self.summary = self.dir / "output", self.dir / "summary"
        self.output.write_text("kept\n")
        self.summary.write_text("kept\n")

    def test_sibling_imports_leave_a_fresh_source_tree_unchanged(self):
        source = self.dir / "tooling/ci"
        source.mkdir(parents=True)
        script = source / "review_history_diagnostic.py"
        shutil.copyfile(diagnostic.__file__, script)
        (source / "sibling.py").write_text("import dependency\nvalue = dependency.value\n", encoding="utf-8")
        (source / "dependency.py").write_text("value = 42\n", encoding="utf-8")
        before = sorted(path.relative_to(source) for path in source.rglob("*"))
        subprocess.run([sys.executable, "-c", "import runpy; "
                        "diagnostic = runpy.run_path('review_history_diagnostic.py'); "
                        "assert diagnostic['_sibling']('sibling').value == 42"],
                       cwd=source, env={}, check=True, capture_output=True)
        self.assertEqual(sorted(path.relative_to(source) for path in source.rglob("*")), before)

    def env(self, **changes):
        env = dict(AUTH_ENV, **STAGE_ENV, **PLATFORM_ENV, GITHUB_TOKEN=TOKEN, GITHUB_SHA=self.revision,
                   GITHUB_WORKFLOW_SHA=self.revision, INPUT_PR="14", INPUT_APPROVAL=APPROVAL_ID, INPUT_REFERENCE="185-v2",
                   GITHUB_OUTPUT=str(self.output), GITHUB_STEP_SUMMARY=str(self.summary), PATH=os.environ.get("PATH"))
        env.update(changes)
        return {k: v for k, v in env.items() if v is not None}

    def main(self, data=None, auth=None, override=None, env=None, identify=lambda transport: True, **options):
        data = data or control()
        calls = []
        before = sorted(str(path) for path in self.dir.rglob("*"))
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, self.env(**(env or {})), clear=True), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = diagnostic.main(opener=cli_opener(data, calls, auth, override), clock=Clock(),
                                   references=self.dir / "refs", identify=identify, **options)
        self.assertEqual(sorted(str(path) for path in self.dir.rglob("*")), before)
        self.assertEqual((self.output.read_text(), self.summary.read_text()), ("kept\n", "kept\n"))
        text = out.getvalue() + err.getvalue()
        planted = control_secrets(data) + [TOKEN, approval_body().split("\n")[0], "a" * 40]
        self.assertEqual(leaks(text, planted), [])
        self.assertEqual(err.getvalue(), "")
        lines = out.getvalue().splitlines()
        self.assertTrue(all(contract_line(line) for line in lines), lines)
        stages = [STAGE_LINE.fullmatch(line) for line in lines[:5]]
        self.assertTrue(all(stages), lines)
        self.assertEqual([m["stage"] for m in stages], ["gates", "sweep", "precheck", "snapshot", "publication"])
        for match in stages[3:]:
            self.assertEqual((match["outcome"], match["reason"]),
                             ("unverified", "needs controlled integration verification (#258)"))
        run = RUN_LINE.fullmatch(lines[5])
        self.assertTrue(run, lines)
        self.assertEqual(code == 0, run["run"] == "complete")
        if run["run"] == "complete":
            self.assertEqual(len(lines), 6)
        else:
            self.assertEqual(lines[6:], [f"::error::review history diagnostic {run['run']}: {run['reason']}"])
        return code, lines, stages, run, calls

    def assertNotRun(self, match, reason):
        self.assertEqual((match["outcome"], match["reason"]), ("stopped", reason))
        self.assertIn("rest=-/- starts,-/- boundaries graphql=-/- starts,-/- boundaries observed=-", match[0])

    @needs_node
    def test_control_end_to_end_completes_and_exits_zero(self):
        code, lines, stages, run, calls = self.main()
        self.assertEqual(code, 0)
        self.assertEqual((run["run"], run["reason"]), ("complete", "none"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]), ("agree", "none"))
            self.assertIn("reference=185-v2 rest=19/19 starts,7/7 boundaries graphql=19/19 starts,7/7 boundaries",
                          match[0])
            self.assertIn(f"revision={self.revision[:7]}", match[0])
        self.assertEqual(lines[3].count("reference=185-v2"), 1)
        self.assertTrue(all(method in ("GET", "POST") for method, _, _ in calls))
        self.assertEqual(f"requests={len(calls)}", re.search(r"requests=\d+", lines[5])[0])

    @needs_node
    def test_every_request_goes_to_the_runners_own_api_host(self):
        """E5032798377: the public and a non-public (GHE.com) API base serve the same approved calls."""
        sent = {}
        for name, env, server in (("public", {}, "https://github.com"), ("GHE.com", GHE_ENV, "https://octo.ghe.com")):
            with self.subTest(name):
                data = json.loads(json.dumps(control()).replace("https://github.com/", f"{server}/"))
                code, _, stages, run, calls = self.main(data=data, env=env)
                self.assertEqual((code, run["run"], run["reason"]), (0, "complete", "none"))
                for match in stages[:3]:
                    self.assertEqual((match["outcome"], match["reason"]), ("agree", "none"))
                api = urlsplit(env.get("GITHUB_API_URL", API))
                self.assertEqual({(urlsplit(url).scheme, urlsplit(url).netloc) for _, url, _ in calls},
                                 {("https", api.netloc)})
                sent[name] = [(method, urlsplit(url).path, urlsplit(url).query, body) for method, url, body in calls]
        self.assertEqual(sent["public"], sent["GHE.com"])

    def test_unavailable_or_inconsistent_platform_configuration_refuses_before_any_call(self):
        public = dict(STAGE_ENV, **PLATFORM_ENV)
        self.assertEqual(diagnostic.platform_api(public), (API, "https://github.com"))
        self.assertEqual(diagnostic.platform_api(GHE_ENV), ("https://api.octo.ghe.com", "https://octo.ghe.com"))
        ghe_api = {"GITHUB_API_URL": GHE_ENV["GITHUB_API_URL"], "GITHUB_GRAPHQL_URL": GHE_ENV["GITHUB_GRAPHQL_URL"]}
        refused = {
            "GHES GraphQL beside the REST base": GHES_ENV,
            "GHES with GraphQL under the REST base": dict(GHES_ENV,
                                                          GITHUB_GRAPHQL_URL=f"{GHES_ENV['GITHUB_API_URL']}/graphql"),
            "no API URL": {"GITHUB_API_URL": None}, "no GraphQL URL": {"GITHUB_GRAPHQL_URL": None},
            "no server URL": {"GITHUB_SERVER_URL": None}, "empty API URL": {"GITHUB_API_URL": ""},
            "plain HTTP": {"GITHUB_API_URL": "http://api.github.com",
                           "GITHUB_GRAPHQL_URL": "http://api.github.com/graphql"},
            "explicit port": {"GITHUB_API_URL": f"{API}:443", "GITHUB_GRAPHQL_URL": f"{API}:443/graphql"},
            "trailing slash": {"GITHUB_API_URL": f"{API}/"}, "API path": {"GITHUB_API_URL": f"{API}/v3",
                                                                          "GITHUB_GRAPHQL_URL": f"{API}/v3/graphql"},
            "user info": {"GITHUB_API_URL": "https://user@api.github.com"},
            "query": {"GITHUB_API_URL": f"{API}?x=1"}, "upper case": {"GITHUB_API_URL": "https://API.github.com"},
            "line break": {"GITHUB_API_URL": f"{API}\n"},
            "API host of another server": ghe_api, "public API for a GHE.com server": dict(GHE_ENV, **PLATFORM_ENV),
            "GraphQL on another host": {"GITHUB_GRAPHQL_URL": GHE_ENV["GITHUB_GRAPHQL_URL"]},
            "GraphQL on another path": {"GITHUB_GRAPHQL_URL": f"{API}/api/graphql"},
            "server URL with a path": {"GITHUB_SERVER_URL": "https://github.com/octo"},
            "server URL as the API host": {"GITHUB_SERVER_URL": API},
        }
        # E5033269992: matching names aren't enough; the server must be GitHub.com or one GHE.com subdomain.
        for name, server in {"unrelated host": "evil.example", "GitHub.com as a prefix": "github.com.evil.example",
                             "GitHub.com subdomain": "octo.github.com", "GHE.com as a prefix": "octo.ghe.com.evil.example",
                             "GHE.com itself": "ghe.com", "nested GHE.com subdomain": "a.octo.ghe.com",
                             "GHE.com look-alike": "octo-ghe.com", "GHE.com subdomain with a leading hyphen": "-octo.ghe.com",
                             "GHE.com subdomain with a trailing hyphen": "octo-.ghe.com",
                             "GHE.com subdomain over 63 characters": f"{'o' * 64}.ghe.com",
                             "upper case GHE.com": "OCTO.ghe.com"}.items():
            refused[name] = {"GITHUB_SERVER_URL": f"https://{server}", "GITHUB_API_URL": f"https://api.{server}",
                             "GITHUB_GRAPHQL_URL": f"https://api.{server}/graphql"}
        for server in ("octo-1.ghe.com", "o.ghe.com", f"{'o' * 63}.ghe.com"):
            with self.subTest("supported GHE.com subdomain", server=server):
                self.assertEqual(diagnostic.platform_api({"GITHUB_SERVER_URL": f"https://{server}",
                                                          "GITHUB_API_URL": f"https://api.{server}",
                                                          "GITHUB_GRAPHQL_URL": f"https://api.{server}/graphql"}),
                                 (f"https://api.{server}", f"https://{server}"))
        for name, changes in refused.items():
            with self.subTest(name):
                env = {k: v for k, v in dict(public, **changes).items() if v is not None}
                with self.assertRaises(diagnostic.AuthorizationRefused) as caught:
                    diagnostic.platform_api(env)
                self.assertEqual(caught.exception.reason, "bad input")
                code, lines, stages, run, calls = self.main(env=changes)
                self.assertEqual((code, run["run"], run["reason"]), (1, "refused", "bad input"))
                self.assertEqual(calls, [])
                for match in stages[:3]:
                    self.assertNotRun(match, "bad input")

    def test_workflow_revision_must_match_the_checkout(self):
        other_revision = "0" * 40
        code, _, stages, run, calls = self.main(env={"GITHUB_SHA": other_revision})
        self.assertEqual((code, run["run"]), (0, "complete"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]),
                             ("equivalence-not-established", "reader digest mismatch"))
        self.assertFalse(any(urlsplit(url).path.endswith(("/timeline", "/graphql")) for _, url, _ in calls))

    @needs_node
    def test_stages_bind_the_checkout_revision_not_the_workflow_file_revision(self):
        # T021 (Q60): GITHUB_SHA is the checked-out revision; GITHUB_WORKFLOW_SHA may name another commit.
        hosted_env, reports, original = [], [], diagnostic.host_precheck

        def recording(transport, script, env, **options):
            hosted_env.append(dict(env))
            result = original(transport, script, env, **options)
            reports.append(result.report)
            return result

        with patch.object(diagnostic, "host_precheck", recording):
            code, _, stages, run, _ = self.main(env={"GITHUB_WORKFLOW_SHA": "1" * 40})
        self.assertEqual((code, run["run"]), (0, "complete"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]), ("agree", "none"))
            self.assertIn(f"revision={self.revision[:7]}", match[0])
        self.assertEqual([env["GITHUB_WORKFLOW_SHA"] for env in hosted_env], [self.revision])
        self.assertEqual([report["revision"] for report in reports], [self.revision])

    def test_python_reader_dependencies_must_match_the_pinned_commit_before_history(self):
        original_read = Path.read_bytes
        for module in ("triage_sweep", "auto_continue", "continuation_wait", "triage_decisions"):
            reader_path = ROOT / "tooling/ci" / f"{module}.py"

            def changed_reader(path):
                content = original_read(path)
                return content + b"\n# changed outside the pinned commit\n" if path == reader_path else content

            with self.subTest(module=module), patch.object(Path, "read_bytes", changed_reader):
                code, _, stages, run, calls = self.main()
                self.assertEqual((code, run["run"]), (0, "complete"))
                for match in stages[:3]:
                    self.assertEqual((match["outcome"], match["reason"]),
                                     ("equivalence-not-established", "reader digest mismatch"))
                self.assertFalse(any(urlsplit(url).path.endswith(("/timeline", "/graphql")) for _, url, _ in calls))

    @needs_node
    def test_identity_is_not_assumed(self):
        code, _, stages, run, _ = self.main(identify=lambda transport: False)
        self.assertEqual((code, run["run"]), (0, "complete"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]), ("equivalence-not-established", "identity unknown"))

    @needs_node
    def test_identity_is_demonstrated_by_the_installation_listing_by_default(self):
        # T013: the default `identify` is the real read; a failing or non-listing read is `identity unknown`.
        self.assertIs(inspect.signature(diagnostic.main).parameters["identify"].default,
                      diagnostic.demonstrate_identity)

        def listing(repositories, status=200):
            def override(method, path, request):
                if path == "/installation/repositories":
                    return response(status, {"total_count": len(repositories),
                                             "repositories": [{"full_name": name} for name in repositories]})
            return override
        code, _, stages, run, calls = self.main(override=listing(["other/repo", "Octo/Repo"]),
                                                identify=diagnostic.demonstrate_identity)
        self.assertEqual((code, run["run"]), (0, "complete"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]), ("agree", "none"))
        self.assertEqual(sum(urlsplit(url).path == "/installation/repositories" for _, url, _ in calls), 3)
        for override in (listing(["other/repo"]), listing([]), listing(["octo/repo"], 403), listing(["octo/repo"], 500)):
            code, _, stages, run, _ = self.main(override=override, identify=diagnostic.demonstrate_identity)
            self.assertEqual((code, run["run"]), (0, "complete"))
            for match in stages[:3]:
                self.assertEqual((match["outcome"], match["reason"]),
                                 ("equivalence-not-established", "identity unknown"))

    @needs_node
    def test_a_missing_identity_listing_only_blocks_the_affected_stage(self):
        listings = iter(([{"full_name": "octo/repo"}], [], [{"full_name": "octo/repo"}]))
        identity_stages = []

        def override(method, path, request):
            if path == "/installation/repositories":
                return response(200, {"repositories": next(listings)})

        def identify(transport):
            identity_stages.append(transport.stage)
            return diagnostic.demonstrate_identity(transport)

        code, _, stages, run, calls = self.main(override=override, identify=identify)
        self.assertEqual((code, run["run"]), (0, "complete"))
        self.assertEqual(identity_stages, ["gates", "sweep", "precheck"])
        self.assertEqual([(match["outcome"], match["reason"]) for match in stages[:3]],
                         [("agree", "none"), ("equivalence-not-established", "identity unknown"), ("agree", "none")])
        paths = [urlsplit(url).path for _, url, _ in calls]
        _, sweep, precheck = (i for i, path in enumerate(paths) if path == "/installation/repositories")
        self.assertFalse(any(path.endswith(("/timeline", "/graphql")) for path in paths[sweep:precheck]))

    @needs_node
    def test_an_unreadable_rate_limit_header_during_a_stage_stops_only_that_stage(self):
        def unreadable(method, path, request):
            if path.endswith("/issues/14/timeline"):
                return response(200, [], x_ratelimit_remaining="many", x_ratelimit_limit="5000")
        code, _, stages, run, _ = self.main(override=unreadable)
        self.assertEqual((code, run["run"]), (0, "complete"))
        for match in stages[:2]:
            self.assertEqual((match["outcome"], match["reason"]), ("stopped", "visibility uncertain"))

    @needs_node
    def test_a_transport_failure_stops_only_the_affected_stage(self):
        def disconnected(method, path, request):
            if path.endswith("/issues/14/timeline") and not failures:
                failures.append(path)
                raise URLError("unavailable")

        failures = []
        code, _, stages, run, _ = self.main(override=disconnected)
        self.assertEqual((code, run["run"]), (0, "complete"))
        self.assertEqual([(m["outcome"], m["reason"]) for m in stages[:3]],
                         [("stopped", "visibility uncertain"), ("agree", "none"), ("agree", "none")])

    def test_transport_failure_on_bootstrap_uses_each_reads_refusal_reason(self):
        for path, reason in (("/rate_limit", "visibility uncertain"),
                             ("/repos/octo/repo/actions/runs/7", "run values missing")):
            class DisconnectedAuth(AuthOpener):
                def __call__(self, method, url, headers, body, timeout):
                    if urlsplit(url).path != path:
                        return super().__call__(method, url, headers, body, timeout)
                    raise URLError("unavailable")

            with self.subTest(path=path):
                code, _, _, run, calls = self.main(auth=DisconnectedAuth())
                self.assertEqual((code, run["run"], run["reason"]), (1, "refused", reason))
                self.assertLessEqual(len(calls), 2)

    def test_a_refused_authorization_prints_five_stage_lines_and_reads_no_history(self):
        cases = [("actor not maintainer", dict(env={"GITHUB_ACTOR": "outsider"})),
                 ("approval edited", dict(auth=AuthOpener(comment={"updated_at": utc(NOW - 10)}))),
                 ("approval reused", dict(auth=AuthOpener(runs=[dict(AuthOpener().run, id=5)]))),
                 ("rerun", dict(env={"GITHUB_RUN_ATTEMPT": "2"})),
                 ("not default branch", dict(env={"GITHUB_REF": "refs/heads/topic"})),
                 ("bad input", dict(env={"INPUT_PR": "14; echo"})),
                 ("bad input", dict(env={"INPUT_APPROVAL": None})),
                 ("reference rejected", dict(env={"INPUT_PR": "15"}))]
        for reason, kwargs in cases:
            with self.subTest(reason=reason):
                code, _, stages, run, calls = self.main(**kwargs)
                self.assertNotEqual(code, 0)
                self.assertEqual((run["run"], run["reason"]), ("refused", reason))
                for match in stages[:3]:
                    self.assertNotRun(match, reason)
                self.assertEqual([c for c in calls if re.search(r"/timeline$|/graphql$|/files$", c[1])], [])

    def test_a_rejected_reference_refuses_with_no_reads_and_no_reference(self):
        broken = dict(self.reference, report=self.reference["report"])
        broken.pop("cutoff")
        (self.dir / "refs" / "185-v3.json").write_text(json.dumps(broken), encoding="utf-8")
        for name in ("185-v3", "185-missing", "185-replay-v1"):
            with self.subTest(name):
                code, lines, stages, run, calls = self.main(env={"INPUT_REFERENCE": name})
                self.assertNotEqual(code, 0)
                self.assertEqual((run["run"], run["reason"]), ("refused", "reference rejected"))
                for match in stages[:3]:
                    self.assertNotRun(match, "reference rejected")
                self.assertTrue(all("reference=-" in line for line in lines[:5]))
                self.assertEqual(calls, [])

    def stage_starts(self):
        """How many requests the control run has sent when each stage begins."""
        starts, begin = {}, diagnostic.Transport.begin_stage

        def record(transport, stage):
            starts[stage] = transport.sent
            return begin(transport, stage)
        with patch.object(diagnostic.Transport, "begin_stage", record):
            self.main()
        return starts

    @needs_node
    def test_run_cap_mid_run_keeps_finished_stages_and_stops_the_rest(self):
        cap = self.stage_starts()["sweep"] + 2
        with patch.object(diagnostic, "RUN_REQUESTS", cap):
            code, _, stages, run, _ = self.main()
        self.assertNotEqual(code, 0)
        self.assertEqual((run["run"], run["reason"]), ("stopped", "run request cap"))
        self.assertEqual((stages[0]["outcome"], stages[0]["reason"]), ("agree", "none"))
        self.assertEqual((stages[1]["outcome"], stages[1]["reason"]), ("stopped", "run request cap"))
        self.assertNotRun(stages[2], "run request cap")

    @needs_node
    def test_a_stage_local_cap_still_completes_the_run(self):
        with patch.object(diagnostic, "STAGE_REQUESTS", 3):
            code, _, stages, run, _ = self.main()
        self.assertEqual((code, run["run"], run["reason"]), (0, "complete", "none"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]), ("stopped", "stage request cap"))

    @needs_node
    def test_an_unexpected_exception_is_a_diagnostic_error_and_its_text_is_never_printed(self):
        derive = diagnostic.derive
        calls = []

        def broken(transport, stage, *args, **kwargs):
            calls.append(stage)
            if stage == "sweep":
                raise RuntimeError(f"maintainer-a {TOKEN} boom-text")
            return derive(transport, stage, *args, **kwargs)
        with patch.object(diagnostic, "derive", broken):
            code, lines, stages, run, _ = self.main()
        self.assertNotEqual(code, 0)
        self.assertEqual((run["run"], run["reason"]), ("stopped", "diagnostic error"))
        self.assertEqual(stages[0]["outcome"], "agree")
        self.assertEqual((stages[1]["outcome"], stages[1]["reason"]), ("stopped", "diagnostic error"))
        self.assertNotRun(stages[2], "diagnostic error")
        self.assertNotIn("boom-text", "\n".join(lines))
        with patch.object(diagnostic, "authorize", side_effect=ValueError("boom-text")):
            code, lines, stages, run, _ = self.main()
        self.assertEqual((run["run"], run["reason"]), ("stopped", "diagnostic error"))
        for match in stages[:3]:
            self.assertNotRun(match, "diagnostic error")

    @needs_node
    def test_a_malformed_comment_continuation_keeps_the_run_complete(self):
        # E5024498959: the fault stays in each stage; the run neither stops nor skips a later stage.
        data, override = comment_continuation(MALFORMED_CONTINUATIONS["number node"])
        code, _, stages, run, _ = self.main(data, override=override)
        self.assertEqual((code, run["run"], run["reason"]), (0, "complete", "none"))
        for match in stages[:3]:
            self.assertEqual((match["outcome"], match["reason"]), ("graphql-inconsistent", "invalid record"))

    @needs_node
    def test_a_run_stopped_mid_stage_keeps_which_views_that_stage_requested(self):
        # E5024498948: the stage in progress keeps its requested views, with no observed counts; later stages
        # read nothing and stay `-`.
        derive = diagnostic.derive

        def broken(transport, stage, *args, **kwargs):
            if stage == "sweep":
                raise RuntimeError("boom-text")
            return derive(transport, stage, *args, **kwargs)
        with patch.object(diagnostic, "derive", broken):
            code, _, stages, run, _ = self.main()
        self.assertEqual((code != 0, run["run"], run["reason"]), (True, "stopped", "diagnostic error"))
        self.assertEqual((stages[1]["outcome"], stages[1]["reason"]), ("stopped", "diagnostic error"))
        self.assertIn(" rest=-/19 starts,-/7 boundaries graphql=-/19 starts,-/7 boundaries observed=-", stages[1][0])
        self.assertNotRun(stages[2], "diagnostic error")

    def test_node_failures_print_only_contract_lines(self):
        # A missing Node binary ends the run; a host that fails to start the protocol ends only the stage.
        for node, outcome in ((str(self.dir / "missing-node"), ("stopped", "diagnostic error")),
                              (sys.executable, ("complete", "none"))):
            with self.subTest(node=node):
                code, _, stages, run, _ = self.main(node=node)
                self.assertEqual((run["run"], run["reason"]), outcome)
                self.assertEqual((stages[2]["outcome"], stages[2]["reason"]), ("stopped", "diagnostic error"))

    @needs_node
    def test_readers_output_is_discarded(self):
        def noisy(method, path, request):
            print("reader says maintainer-a", file=sys.stderr)
            print("reader says maintainer-a")
            return None
        code, _, _, run, _ = self.main(override=noisy)
        self.assertEqual((code, run["run"]), (0, "complete"))


def job_permissions(text, job):
    """A job's `permissions`, else the workflow-level block: GitHub's rule, read with the standard library."""
    lines = ["" if line.lstrip().startswith("#") else re.sub(r"\s+#.*$", "", line).rstrip()
             for line in text.splitlines()]

    def width(line):
        return len(line) - len(line.lstrip(" "))

    def block(index):
        inline = lines[index].split(":", 1)[1].strip()
        if inline:
            if inline != "{}":
                raise ValueError(inline)
            return {}
        found = {}
        for line in lines[index + 1:]:
            if not line:
                continue
            if width(line) <= width(lines[index]):
                break
            if width(line) != width(lines[index]) + 2:
                raise ValueError(line)
            name, value = (part.strip() for part in line.split(":", 1))
            found[name] = value
        return found

    jobs = lines.index("jobs:")
    start = lines.index(f"  {job}:", jobs)
    end = next((i for i in range(start + 1, len(lines)) if lines[i] and width(lines[i]) <= 2), len(lines))
    for index in range(start + 1, end):
        if width(lines[index]) == 4 and lines[index].lstrip().startswith("permissions:"):
            return block(index)
    workflow = [i for i in range(jobs) if lines[i].startswith("permissions:")]
    return block(workflow[0]) if workflow else {}


STAGE_JOBS = {"gates": (".github/workflows/sdd-gates.yml", "gates"),
              "sweep": (".github/workflows/sdd-triage-sweep.yml", "sweep"),
              "precheck": (".github/workflows/sdd-review-triage.lock.yml", "pre_activation")}


class AccessIdentityTest(unittest.TestCase):
    """T013: identity and effective access per stage (research.md R4, contracts/transport.md, Q29, Q41, Q46, Q47)."""

    @classmethod
    def setUpClass(cls):
        cls.python = StageRunnerTest()
        cls.python.reference = control_reference()

    def stages(self):
        return ("gates", "sweep", "precheck") if NODE else ("gates", "sweep")

    def run_stage(self, stage, data=None, override=None):
        if stage == "precheck":
            return PrecheckRunner().run_stage(stage, data, override)
        return self.python.run_stage(stage, data, override)

    def assertOutcome(self, result, outcome, reason):
        self.assertEqual((result.outcome, result.reason), (outcome, reason))

    # Identity ------------------------------------------------------------------------------------------------
    def identity(self, pages, status=200):
        calls = []

        def opener(method, url, headers, body, timeout):
            calls.append((method, url))
            self.assertEqual(method, "GET")
            parts = urlsplit(url)
            self.assertEqual(parts.path, "/installation/repositories")
            index = int(dict(parse_qsl(parts.query)).get("page", "1")) - 1
            more = {"link": f'<{API}/installation/repositories?per_page=100&page={index + 2}>; rel="next"'} \
                if index + 1 < len(pages) else {}
            return response(status, pages[index], **more)
        transport = diagnostic.Transport("octo/repo", 14, opener=opener)
        return diagnostic.demonstrate_identity(transport), transport, calls

    def test_identity_needs_the_installation_listing_to_name_this_repository(self):
        def page(*names):
            return {"total_count": 2, "repositories": [{"full_name": name} for name in names]}
        found, transport, calls = self.identity([page("other/a"), page("octo/repo")])
        self.assertTrue(found)
        self.assertEqual(len(calls), 2)
        self.assertEqual({r.purpose for r in transport.records}, {"identity"})
        for pages, status in (([page("other/a")], 200), ([page()], 200), ([page("octo/repo")], 403),
                              ([page("octo/repo")], 404), ([page("octo/repo")], 502), ([{"repositories": None}], 200),
                              ([[{"full_name": "octo/repo"}]], 200), ([page("octo/repo2")], 200),
                              ([b"not json"], 200)):
            with self.subTest(pages=pages, status=status):
                found, _, _ = self.identity(pages, status)
                self.assertFalse(found)

    def test_identity_follows_only_the_next_page_of_its_own_listing(self):
        """A `next` link must continue the installation listing one page on (E5035486191)."""
        listing = f"{API}/installation/repositories"
        miss = {"total_count": 2, "repositories": [{"full_name": "other/a"}]}

        def follow(*links, pages=None):
            pages, calls = pages or [miss] * len(links), []

            def opener(method, url, headers, body, timeout):
                calls.append(url)
                if len(calls) > len(pages):
                    self.fail(f"identity sent another request: {url}")
                link = links[len(calls) - 1] if len(calls) <= len(links) else None
                return response(200, pages[len(calls) - 1], **({"link": link} if link else {}))
            transport = diagnostic.Transport("octo/repo", 14, opener=opener)
            return diagnostic.demonstrate_identity(transport), transport, calls

        found, _, calls = self.identity([miss, {"total_count": 2, "repositories": [{"full_name": "octo/repo"}]}])
        self.assertTrue(found)
        self.assertEqual(calls[1], ("GET", f"{listing}?per_page=100&page=2"))
        for link in (f'<{listing}?per_page=100&page=2>; rel="next"',
                     '</installation/repositories?per_page=100&page=2>; rel="next"',
                     f'<{listing}?page=2&per_page=100>; rel="next"'):
            with self.subTest(valid=link):
                found, _, calls = follow(link, pages=[miss, {"repositories": [{"full_name": "octo/repo"}]}])
                self.assertTrue(found)
                self.assertEqual(len(calls), 2)
                self.assertEqual(urlsplit(calls[1]).path, "/installation/repositories")
                self.assertEqual(sorted(parse_qsl(urlsplit(calls[1]).query)), [("page", "2"), ("per_page", "100")])
        for target in (f"{API}/repos/octo/repo/pulls/14",
                       f"{API}/repos/octo/repo/issues/14/timeline?per_page=100&page=2",
                       f"{API}/rate_limit", "/repos/octo/repo/issues/comments/1", f"{listing}?per_page=100",
                       f"{listing}?per_page=100&page=1", f"{listing}?per_page=100&page=3",
                       f"{listing}?per_page=50&page=2", f"{listing}?per_page=100&page=2&type=all",
                       f"{listing}?page=2", f"{listing}?per_page=100&page=02",
                       f"{listing}?per_page=100&page=2&page=2", f"{listing}?per_page=100&page=two",
                       f"{listing}?per_page=100&page=2#frag", f"{listing}/?per_page=100&page=2",
                       "https://example.com/installation/repositories?per_page=100&page=2",
                       f"{API.replace('https:', 'http:')}/installation/repositories?per_page=100&page=2",
                       *UNPARSEABLE_TARGETS):
            with self.subTest(invalid=target):
                found, transport, calls = follow(f'<{target}>; rel="next"')
                self.assertFalse(found)
                self.assertEqual(calls, [f"{listing}?per_page=100"])
                self.assertEqual(transport.sent, 1)
                self.assertEqual([r.path for r in transport.records], ["/installation/repositories"])
        # A valid second page whose own `next` link is foreign proves nothing and sends nothing more.
        found, _, calls = follow(f'<{listing}?per_page=100&page=2>; rel="next"',
                                 f'<{API}/repos/octo/repo/pulls/14>; rel="next"')
        self.assertFalse(found)
        self.assertEqual(calls, [f"{listing}?per_page=100", f"{listing}?per_page=100&page=2"])

    def test_identity_stops_follow_their_scope(self):
        transport = diagnostic.Transport("octo/repo", 14, opener=RefusingOpener(self))
        with patch.object(transport, "send", side_effect=diagnostic.Stop("visibility uncertain")):
            self.assertFalse(diagnostic.demonstrate_identity(transport))
        for reason, scope in (("stage request cap", "stage"), ("run request cap", "run")):
            with patch.object(transport, "send", side_effect=diagnostic.Stop(reason, scope)):
                with self.assertRaises(diagnostic.Stop) as caught:
                    diagnostic.demonstrate_identity(transport)
                self.assertEqual((caught.exception.reason, caught.exception.scope), (reason, scope))

    def test_identity_unknown_stops_every_stage_before_history(self):
        for stage in self.stages():
            with self.subTest(stage=stage):
                if stage == "precheck":
                    result, _, calls = PrecheckRunner().runner.run_stage(identify=lambda transport: False)
                else:
                    result, _, calls = self.python.run_stage(stage, identify=lambda transport: False)
                self.assertOutcome(result, "equivalence not established", "identity unknown")
                self.assertEqual(result.binding["identity"], "unknown")
                self.assertEqual(history_calls(calls), [])

    # REST accepted permissions -----------------------------------------------------------------------------
    def with_timeline_header(self, value):
        real = accepted
        return patch.object(sys.modules[__name__], "accepted",
                            side_effect=lambda path: value if path.endswith("/issues/14/timeline") else real(path))

    def test_accepted_permission_headers_must_be_read_only_and_fit_the_stage_job(self):
        cases = {
            None: (),
            "": (),
            "issues": (),
            "issues=write; pull_requests=read": (),
            "issues=read,contents=write": (),
            "issues=read; ": (),
            "issues=read": ("gates", "sweep"),
            "checks=read": ("gates",),
            "actions=read,contents=read": ("gates", "sweep"),
            "metadata=read": ("gates", "sweep", "precheck"),
            "pull_requests=read": ("gates", "sweep", "precheck"),
            "issues=read; pull_requests=read": ("gates", "sweep", "precheck"),
        }
        for value, fits in cases.items():
            for stage in self.stages():
                with self.subTest(header=value, stage=stage), self.with_timeline_header(value):
                    result, _, _ = self.run_stage(stage)
                    if stage in fits:
                        self.assertOutcome(result, "agree", "none")
                        self.assertEqual(result.binding["access"], "demonstrated")
                    else:
                        self.assertOutcome(result, "equivalence not established", "access differs")
                        self.assertEqual(result.binding["access"], "unknown")

    def test_auxiliary_reads_need_a_fitting_header_too(self):
        def bare(method, path, request):
            if path.endswith("/permission"):
                return response(200, {"permission": "admin", "user": {"login": "x"}})
        for stage in ("gates", "sweep"):
            with self.subTest(stage=stage):
                result, transport, _ = self.run_stage(stage, override=bare)
                self.assertOutcome(result, "equivalence not established", "access differs")
                self.assertTrue(any(f["kind"] == "access" and f["purpose"] == "auxiliary" for f in transport.faults))

    def test_fit_rules(self):
        fits = diagnostic.accepted_fits
        self.assertTrue(fits("pull_requests=read", {"pull-requests": "write"}))
        self.assertTrue(fits("metadata=read", {}))
        self.assertTrue(fits("issues=read; pull_requests=read", {"pull-requests": "read"}))
        self.assertFalse(fits("issues=read", {"pull-requests": "read"}))
        self.assertFalse(fits("pull_requests=write", {"pull-requests": "write"}))
        self.assertFalse(fits("pull_requests=read", {"pull-requests": "none"}))
        self.assertFalse(fits("Pull_Requests=read", {"pull-requests": "read"}))
        self.assertFalse(fits(None, {"pull-requests": "read"}))

    def test_diagnostic_reads_are_not_held_to_a_stage_job(self):
        # The diagnostic's own `pulls/{pr}` and `pulls/{pr}/files` reads use its own job's scopes (R9).
        result, transport, _ = self.run_stage("gates", override=lambda method, path, request: response(
            200, control()["pull"]) if path == "/repos/octo/repo/pulls/14" else None)
        self.assertOutcome(result, "equivalence not established", "access differs")
        self.assertEqual({f["purpose"] for f in transport.faults if f["kind"] == "access"}, {"reader"})
        transport = diagnostic.Transport("octo/repo", 14, opener=lambda *args: response(200, control()["pull"]))
        transport.begin_stage("gates")
        transport.get_json(f"{API}/repos/octo/repo/pulls/14", purpose="diagnostic")
        self.assertEqual(transport.faults, [])

    # GitHub showing less -------------------------------------------------------------------------------------
    def test_hidden_reads_are_access_differs_never_a_comparison(self):
        def status(code):
            return lambda method, path, request: response(code, {"message": "x"}) \
                if path.endswith("/issues/14/timeline") else None

        def null_comment(method, path, request):
            if "IssueComment" in request.get("query", ""):
                return response(200, {"data": {"node": None}})

        def errors(method, path, request):
            if "reviewThreads" in request.get("query", ""):
                return response(200, {"data": None, "errors": [{"type": "NOT_FOUND"}]})
        ghost = control()
        event = next(e for e in ghost["rest_timeline_pages"][0] if e["event"] == "labeled")
        event["actor"] = {"login": "ghost", "type": "User"}
        cases = {"403": (None, status(403)), "404": (None, status(404)), "null node": (None, null_comment),
                 "graphql errors": (None, errors), "ghost actor": (ghost, None)}
        for name, (data, override) in cases.items():
            for stage in ("gates", "sweep"):
                with self.subTest(name, stage=stage):
                    result, _, _ = self.run_stage(stage, data, override)
                    self.assertOutcome(result, "equivalence not established", "access differs")

    def test_an_unreadable_head_re_read_stops_the_stage(self):
        # The actor query runs after the reader and before the diagnostic re-reads the head.
        for stage in ("gates", "sweep"):
            for denied in (response(403, {"message": "x"}), response(200, {"head": {}})):
                seen = []

                def later(method, path, request, denied=denied):
                    if "nodes(ids:" in request.get("query", ""):
                        seen.append(1)
                    if path == "/repos/octo/repo/pulls/14" and seen:
                        return denied
                with self.subTest(stage=stage, status=denied.status):
                    result, _, _ = self.run_stage(stage, override=later)
                    self.assertTrue(seen)
                    self.assertOutcome(result, "stopped", "visibility uncertain")

    # Stage job permissions -----------------------------------------------------------------------------------
    def test_stage_permissions_equal_the_compiled_workflows(self):
        self.assertEqual(set(diagnostic.STAGE_PERMISSIONS), set(STAGE_JOBS))
        for stage, (path, job) in STAGE_JOBS.items():
            with self.subTest(stage=stage):
                text = (ROOT / path).read_text(encoding="utf-8")
                self.assertEqual(job_permissions(text, job), diagnostic.STAGE_PERMISSIONS[stage])

    def test_the_parity_check_catches_a_changed_copy(self):
        changes = {
            "gates": [("\n  issues: write\n", "\n  issues: read\n"),
                      ("    name: SDD gates\n", "    name: SDD gates\n    permissions:\n      contents: read\n")],
            "sweep": [("      actions: write\n      contents: read\n      # The stop notice",
                       "      actions: read\n      contents: read\n      # The stop notice")],
            "precheck": [("    # Includes permissions declared in on.permissions.\n    permissions:\n",
                          "    permissions:\n      issues: read\n"),
                         ("    # Includes permissions declared in on.permissions.\n    permissions:\n",
                          "    # Includes permissions declared in on.permissions.\n    environment: x\n")],
        }
        for stage, edits in changes.items():
            path, job = STAGE_JOBS[stage]
            text = (ROOT / path).read_text(encoding="utf-8")
            for old, new in edits:
                with self.subTest(stage=stage, old=old):
                    self.assertEqual(text.count(old), 1)
                    self.assertNotEqual(job_permissions(text.replace(old, new), job),
                                        diagnostic.STAGE_PERMISSIONS[stage])


class WorkflowInspectionTest(unittest.TestCase):
    """T012: the diagnostic's workflow is isolated (research.md R9, contracts/dispatch-and-approval.md, SC-002)."""

    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / WORKFLOW).read_text(encoding="utf-8")
        cls.code = [re.sub(r"\s+#.*$", "", line).rstrip() for line in cls.text.splitlines()
                    if not line.lstrip().startswith("#")]

    def block(self, key, indent):
        """The lines under `key:` at `indent`, up to the next line at that indentation or less."""
        start = self.code.index(" " * indent + f"{key}:")
        lines = []
        for line in self.code[start + 1:]:
            if line and len(line) - len(line.lstrip(" ")) <= indent:
                break
            if line:
                lines.append(line)
        return lines

    def test_only_a_manual_dispatch_with_three_required_string_inputs(self):
        self.assertEqual([line for line in self.code if line and not line.startswith(" ")],
                         ["name: Review history diagnostic",
                          "run-name: Review history diagnostic (PR ${{ inputs.pr }}, approval ${{ inputs.approval }})",
                          "on:", "permissions: {}", "jobs:"])
        trigger = self.block("on", 0)
        self.assertEqual([line for line in trigger if len(line) - len(line.lstrip(" ")) == 2], ["  workflow_dispatch:"])
        self.assertEqual([line.strip() for line in trigger if len(line) - len(line.lstrip(" ")) == 6],
                         ["pr:", "approval:", "reference:"])
        self.assertEqual(sum(line.strip() == "required: true" for line in trigger), 3)
        self.assertEqual(sum(line.strip() == "type: string" for line in trigger), 3)
        # Authorization check 7 finds an earlier use of the approval by this rendered name (AuthorizationTest).
        template = next(line for line in self.code if line.startswith("run-name:")).split(": ", 1)[1]
        rendered = template.replace("${{ inputs.pr }}", "14").replace("${{ inputs.approval }}", APPROVAL_ID)
        self.assertEqual(rendered, f"Review history diagnostic (PR 14, approval {APPROVAL_ID})")

    def test_one_job_on_the_default_branch_with_read_scopes_only(self):
        jobs = [line.strip() for line in self.block("jobs", 0) if len(line) - len(line.lstrip(" ")) == 2]
        self.assertEqual(jobs, ["diagnose:"])
        self.assertEqual(job_permissions(self.text, "diagnose"),
                         {"actions": "read", "contents": "read", "issues": "read", "pull-requests": "read"})
        job = self.block("diagnose", 2)
        self.assertIn("    if: github.ref == format('refs/heads/{0}', github.event.repository.default_branch)", job)
        self.assertIn("    timeout-minutes: 12", job)
        self.assertEqual([line.strip() for line in job if len(line) - len(line.lstrip(" ")) == 4],
                         ["name: Diagnose review history", "if: github.ref == format('refs/heads/{0}', "
                          "github.event.repository.default_branch)", "runs-on: ubuntu-latest", "timeout-minutes: 12",
                          "permissions:", "steps:"])

    def test_trusted_checkout_and_one_step_with_the_trust_inputs(self):
        uses = [line.strip() for line in self.code if line.strip().startswith(("uses:", "- uses:"))]
        self.assertEqual(uses, ["uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1", f"uses: {SETUP_NODE_USES}"])
        self.assertIn("uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1", self.text)
        self.assertIn(f"uses: {SETUP_NODE_USES} # v7.2.0", self.text)
        self.assertIn("          persist-credentials: false", self.code)
        # Node 24 for the pre-check's restricted context (research.md R3 Node runtime, Q73 B): exactly these inputs.
        steps = "\n".join(self.code).split("      - name: ")
        node = next(step for step in steps if SETUP_NODE_USES in step)
        self.assertEqual(setup_node_inputs(node), SETUP_NODE_INPUTS)
        self.assertLess(self.text.index(SETUP_NODE_USES), self.text.index("run: python3 tooling/ci/review_history_diagnostic.py"))
        runs = [line.strip() for line in self.code if line.strip().startswith("run:")]
        self.assertEqual(runs, ["run: python3 tooling/ci/review_history_diagnostic.py"])
        env = {line.strip() for line in self.block("env", 8)}
        self.assertEqual(env, {"GITHUB_TOKEN: ${{ github.token }}", "INPUT_PR: ${{ inputs.pr }}",
                               "INPUT_APPROVAL: ${{ inputs.approval }}", "INPUT_REFERENCE: ${{ inputs.reference }}",
                               "DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}",
                               "SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}",
                               "BLOCKED_USERS: ${{ vars.GH_AW_GITHUB_BLOCKED_USERS }}"})
        self.assertEqual(set(diagnostic.INPUT_ENV.values()) - {name.split(":")[0] for name in env}, set())

    def test_no_effect_beyond_disclosed_run_metadata(self):
        # The only allowed mention of a cache turns setup-node's package manager cache off (T026).
        lowered = "\n".join(line for line in self.code if line.strip() != "package-manager-cache: false").lower()
        for word in ("concurrency", "cache-dependency-path", "outputs", "needs:", "services", "upload-artifact", "download-artifact", "cache",
                     "github_output", "github_step_summary", "github_env", "github_path", "dispatches",
                     "repository_dispatch", "workflow_run", "gh workflow", "gh api", "secrets.", "write",
                     "pull_request", "schedule", "issue_comment", "continue-on-error", "strategy", "container"):
            with self.subTest(word):
                self.assertNotIn(word, lowered)
        self.assertNotIn("${{", "\n".join(line for line in self.code if line.strip().startswith("run:")))

    def test_no_other_workflow_triggers_on_or_calls_the_diagnostic(self):
        for path in sorted((ROOT / ".github/workflows").iterdir()):
            if path.name == Path(WORKFLOW).name or path.suffix not in (".yml", ".yaml", ".md"):
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(path.name):
                self.assertNotIn("review-history-diagnostic", text)
                self.assertNotIn("Review history diagnostic", text)

    def test_no_existing_workflow_file_changed(self):
        found = subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, capture_output=True, text=True)
        if found.returncode:
            self.skipTest("no merge base with origin/main in this clone")
        base = found.stdout.strip()
        diff = subprocess.run(["git", "diff", "--name-status", base, "--", ".github/workflows"],
                              cwd=ROOT, capture_output=True, text=True, check=True)
        reason = workflow_diff_skip_reason(diff.stdout)
        if reason:
            self.skipTest(reason)
        # The new file is added; ci.yml gains only the setup-node step (Q73 B); nothing else may differ.
        self.assertLessEqual(set(diff.stdout.splitlines()), {f"A\t{WORKFLOW}", f"M\t{CI_WORKFLOW}"})
        if f"M\t{CI_WORKFLOW}" in diff.stdout.splitlines():
            ci = subprocess.run(["git", "diff", "--unified=0", base, "--", CI_WORKFLOW],
                                cwd=ROOT, capture_output=True, text=True, check=True).stdout
            self.assert_only_setup_node_added(ci, (ROOT / CI_WORKFLOW).read_text(encoding="utf-8"))

    def assert_only_setup_node_added(self, patch, text):
        changed = [line for line in patch.splitlines()
                   if line[:1] in "+-" and not line.startswith(("+++", "---"))]
        self.assertEqual([line for line in changed if line.startswith("-")], [])
        added = [line[1:] for line in changed if line.strip("+").strip()]
        self.assertEqual([line.strip() for line in added],
                         ["- name: Set up Node 24", f"uses: {SETUP_NODE_USES} # v7.2.0", "with:",
                          "node-version: 24", "package-manager-cache: false", "token: ''"])
        self.assertLess(text.index(SETUP_NODE_USES), text.index("run: python3 -m unittest discover -s tooling/tests -v"))

    def test_workflow_diff_guard_skips_once_the_workflow_is_merged(self):
        """Q74 A: the merge-base comparison applies only while this feature adds the diagnostic workflow."""
        for listing in ("", f"M\t{CI_WORKFLOW}\n", f"M\t{WORKFLOW}\n", f"A\t{WORKFLOW}.bak\n"):
            with self.subTest(listing=listing):
                self.assertEqual(workflow_diff_skip_reason(listing),
                                 f"the diff from the merge base doesn't add {WORKFLOW} (feature merged)")
        self.assertIsNone(workflow_diff_skip_reason(f"A\t{WORKFLOW}\nM\t{CI_WORKFLOW}\n"))
        self.assertIsNone(workflow_diff_skip_reason(f"A\t{WORKFLOW}\n"))

    def test_ci_harness_job_selects_node_24_before_the_unit_tests(self):
        text = (ROOT / CI_WORKFLOW).read_text(encoding="utf-8")
        self.assertEqual(text.count(SETUP_NODE_USES), 1)
        harness = text[text.index("    name: Harness checks"):]
        node = harness[harness.index("      - name: Set up Node 24"):]
        node = node[:node.index("\n      - name: ", 1)]
        self.assertEqual(setup_node_inputs(node), SETUP_NODE_INPUTS)
        self.assertLess(text.index("    name: Harness checks"), text.index(SETUP_NODE_USES))
        self.assertLess(text.index("uses: actions/checkout@", text.index("    name: Harness checks")),
                        text.index(SETUP_NODE_USES))
        self.assertLess(text.index(SETUP_NODE_USES), text.index("run: python3 -m unittest discover -s tooling/tests -v"))
        self.assertNotIn("review-history-diagnostic", text)


if __name__ == "__main__":
    unittest.main()

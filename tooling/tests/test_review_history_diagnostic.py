"""Offline tests for the read-only review-history diagnostic (specs/254-review-history-diagnostic)."""
import contextlib
import importlib.util
import io
import json
import os
import re
import unittest
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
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
        pattern = re.sub(r"\\{[a-z_]+\\}", "[^/]+", re.escape(entry["path"]).replace(r"\{", "{").replace(r"\}", "}"))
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
                extra["link"] = f'<{API}{path}?per_page=100&page={index + 2}>; rel="next"'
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

    def test_redirect_off_host_is_refused_before_the_second_send(self):
        calls = []

        def opener(method, url, headers, body, timeout):
            calls.append(url)
            return response(302, b"", location="https://evil.example/x")

        transport = self.transport(opener)
        with self.assertRaises(diagnostic.Refused):
            transport.send("GET", f"{API}/repos/{self.REPO}/pulls/{self.PR}", purpose="reader")
        self.assertEqual(len(calls), 1)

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
        query = "query($after: String) { repository { pullRequest { timelineItems(itemTypes: [LABELED_EVENT]) { nodes { id } } } } }"
        for _ in pages:
            transport.graphql(query, {}, purpose="reader", view="graphql")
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
        }
        for name, pages in cases.items():
            with self.subTest(name):
                transport = self.rest_transport(pages)
                with self.assertRaises(subprocess.CalledProcessError):
                    transport.gh_text(["api", "--paginate", "--slurp", f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"])
                view = transport.views["gates", "rest"]
                self.assertIn("partial", view.faults)
                self.assertFalse(view.complete)
        transport = self.rest_transport([([event], url + "&page=2"), ([dict(event, id=2)], None)])
        pages = json.loads(transport.gh_text(["api", "--paginate", "--slurp", f"repos/{self.REPO}/issues/{self.PR}/timeline?per_page=100"]))
        self.assertEqual(len(pages), 2)
        self.assertTrue(transport.views["gates", "rest"].complete)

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
        transport.graphql("query { viewer { login } }", {}, purpose="reader")

    def test_a_response_below_the_reserve_stops_before_the_next_send(self):
        transport, opener = self.started(limits=(1000, 1000), remaining=(1000, 1000))
        opener.step["core"] = 600
        transport.begin_stage("gates")
        transport.gh_text(self.HEAD)
        self.assertLess(transport.budget.rate["core"]["remaining"], 500)
        before = len(opener.calls)
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
        self.assertEqual(stop.exception.reason, "rate limit reserve")
        self.assertEqual(len(opener.calls), before)

    def test_missing_rate_limit_header_is_visibility_uncertain(self):
        transport, opener = self.started()
        opener.headers = False
        transport.begin_stage("gates")
        with self.assertRaises(diagnostic.Stop) as stop:
            transport.gh_text(self.HEAD)
        self.assertEqual((stop.exception.reason, stop.exception.scope), ("visibility uncertain", "stage"))


if __name__ == "__main__":
    unittest.main()

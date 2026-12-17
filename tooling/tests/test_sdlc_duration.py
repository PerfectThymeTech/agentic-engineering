"""Offline tests for the SDLC duration report."""

import json
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from tooling.repo import sdlc_duration as duration, sdlc_github as github


class IntervalTest(unittest.TestCase):
    def event(self, stamp, identifier=1, kind="created_at", **kwargs):
        return duration.Event("issue", identifier, kind, kwargs.pop("change_id", 42),
                              duration.instant(stamp), **kwargs)

    def test_exact_fractional_seconds_and_utc_reference(self):
        start = self.event("2026-12-17T01:30:00.123456789+02:30")
        end = self.event("2026-12-16T18:00:01.000000001-05:00", kind="merged_at")
        row = duration.interval("Delivery", "42", [start], [end])
        self.assertEqual(str(row.start.instant), "2026-12-16 23:00:00.123456789Z")
        self.assertEqual(row.result, Decimal("0.876543212"))
        self.assertEqual(start.key, ("issue", 1, "created_at"))
        self.assertEqual(start.reference, "issue #1 created_at")
        self.assertEqual(end.reference, "issue #1 merged_at")
        for bad in ("untrusted | value", "[link](url)", "x\n", "", True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.event("2026-12-16T09:00:00Z", identifier=bad)

    def test_missing_or_invalid_instant_is_not_midnight(self):
        end = self.event("2026-12-16T09:00:00Z", 2)
        for stamp in (None, [], "2026-12-16", "2026-12-16T00:00:00", "2026-02-30T12:00:00Z",
                      "2026-12-16T09:00:00+24:00", "2026-12-16T09:00:00+00:60",
                      "2026-12-16T09:00:00Z\n", "0001-01-01T00:00:00+01:00"):
            with self.subTest(stamp=stamp):
                start = self.event(stamp)
                self.assertIsNone(start.instant)
                row = duration.interval("Review", "1", [start], [end])
                self.assertEqual(row.result, duration.Gap.INCOMPLETE)
                self.assertEqual(row.end, end)
        self.assertEqual(duration.interval("Review", "1", [], [end]).result, duration.Gap.INCOMPLETE)
        denied = duration.interval("Review", "1", [end], [], gap=duration.Gap.UNAVAILABLE)
        self.assertEqual(denied.result, duration.Gap.UNAVAILABLE)
        self.assertEqual(denied.start, end)

    def test_identical_facts_collapse_but_conflicts_and_multiple_matches_do_not_pair(self):
        stamp = "2026-12-16T09:00:00Z"
        start = self.event(stamp)
        copy = self.event("2026-12-16T10:00:00+01:00")
        end = self.event(stamp, kind="closed_at")
        row = duration.interval("Review", "1", [start, copy], [end, end])
        self.assertEqual(row.result, Decimal(0))
        for other in (self.event("2026-12-16T08:00:00Z"), self.event(stamp, 3),
                      self.event(stamp, revision="a" * 40), self.event(stamp, occurrence="2")):
            with self.subTest(other=other):
                row = duration.interval("Review", "1", [start, other], [end])
                self.assertEqual(row.result, duration.Gap.AMBIGUOUS)
                self.assertIsNone(row.start)
                self.assertEqual(row.end, end)
        for other in (self.event("2026-12-16T08:00:00Z", 2), self.event(stamp, 2, change_id=43),
                      self.event("2026-12-16T10:00:00Z")):
            row = duration.interval("Review", "1", [start], [other])
            self.assertEqual(row.result, duration.Gap.AMBIGUOUS)

    def test_overlap_marks_both_components_not_delivery_gaps_zero_or_touching(self):
        def row(start, end, stage="Job"):
            def endpoint(second, kind):
                return self.event(f"2026-12-16T09:00:{second:02}Z", second + 1, kind)

            return duration.interval(stage, str(start), [endpoint(start, "start")], [endpoint(end, "end")])

        rows = [row(0, 50, "Delivery"), row(2, 5), row(1, 10), row(6, 9),
                row(10, 12), row(4, 4), row(7, 6), row(15, 20), row(19, 21)]
        marked = duration.mark_overlaps(rows)
        self.assertEqual([r.overlap for r in marked],
                         [False, True, True, True, False, False, False, True, True])
        self.assertEqual(marked[0].result, 50)
        self.assertEqual(marked[5].result, 0)
        self.assertEqual(marked[6].result, duration.Gap.AMBIGUOUS)


class GitHubTestCase(unittest.TestCase):
    def setUp(self):
        runner = patch("tooling.repo.sdlc_github.subprocess.run")
        self.run = runner.start()
        self.addCleanup(runner.stop)

    def respond(self, *pages):
        self.run.side_effect = [
            subprocess.CompletedProcess([], 0, json.dumps(page).encode()) for page in pages
        ]


class ChangeFixture(GitHubTestCase):
    def setUp(self):
        super().setUp()
        self.args = ["--repo", "org/project", "--issue", "42", "--pr", "7"]
        self.repo = {"full_name": "Org/Project", "id": 10, "node_id": "R_10"}
        self.issue = {"number": 42, "id": 100, "node_id": "I_100",
                      "repository_url": "https://api.github.com/repos/Org/Project",
                      "created_at": "2026-12-16T09:00:00Z"}
        self.pr = {"number": 7, "id": 200, "node_id": "PR_200", "base": {"repo": self.repo},
                   "head": {"sha": "a" * 40}, "merge_commit_sha": "b" * 40,
                   "changed_files": 2, "merged": False, "merged_at": None}
        self.files = [{"filename": "specs/042-example/gates.md", "status": "added"},
                      {"filename": "source.py", "status": "modified"}]
        self.link = {"number": 42, "id": "I_100",
                     "repository": {"nameWithOwner": "Org/Project", "id": "R_10"}}

    def links(self, *nodes, head="a" * 40, pr_id="PR_200", more=False):
        page = {"totalCount": len(nodes) + int(more), "nodes": nodes,
                "pageInfo": {"hasNextPage": more, "endCursor": "next"}}
        return {"data": {"repository": {"id": "R_10", "pullRequest": {
            "id": pr_id, "headRefOid": head, "closingIssuesReferences": page}}}}

    def resolve(self, *responses):
        args = duration.parse_args(self.args)
        self.respond(self.issue, self.pr, *responses)
        issue = github.read_issue(args.repo, args.issue)
        pull = github.read_pull(args.repo, args.pr)
        return github.resolve_change(issue, pull)


class IdentityTest(ChangeFixture):
    def test_bad_arguments_fail_safely_before_reads(self):
        invalid = [[], self.args[:-1], self.args + ["--private"], self.args + ["--issue", "1"]]
        for repo in ("https://github.com/org/project", "o/..", "../p", "o/p/../q", "-o/p",
                     "o/-p", "o/p\n", "o/p?token=private", "o/p\x00", "o/.", "o/%2e"):
            invalid.append(["--repo", repo, *self.args[2:]])
        for number in ("0", "٠١", "+7", "-1", "1\n", "1.1", "private", "9" * 5000):
            invalid.extend([self.args[:-1] + [number], [*self.args[:3], number, *self.args[4:]]])
        for argv in invalid:
            output = StringIO()
            with self.subTest(argv=argv), redirect_stderr(output), redirect_stdout(output):
                with self.assertRaises(SystemExit) as error:
                    duration.parse_args(argv)
                self.assertEqual(error.exception.code, 2)
                self.assertIn("usage:", output.getvalue())
                self.assertNotIn("private", output.getvalue())
        self.run.assert_not_called()

    def test_identifies_one_feature_and_pr_head_not_test_merge(self):
        self.args[3] = "042"
        change = self.resolve(self.links(self.link), self.files, self.pr, self.links(self.link))
        self.assertEqual(change.identity, (10, "org/project", 42, 100, 7, 200, "specs/042-example"))
        self.assertEqual(change.head, "a" * 40)
        self.assertEqual(change.pull.node_id, "PR_200")
        self.assertEqual(change.issue.created_at, self.issue["created_at"])
        github.recheck(change)
        calls = self.run.call_args_list
        self.assertEqual([call.args[0][-1] for call in calls], [
            "repos/org/project/issues/42", "repos/org/project/pulls/7", "-",
            "repos/org/project/pulls/7/files?per_page=100&page=1", "repos/org/project/pulls/7", "-"])
        self.assertEqual(json.loads(calls[2].kwargs["input"])["variables"],
                         {"owner": "org", "name": "project", "pr": 7, "after": None})

    def test_rejects_wrong_targets_and_malformed_ids(self):
        for changes in ({"pull_request": {}}, {"number": 7}, {"id": True}, {"node_id": None},
                        {"repository_url": "https://api.github.com/repos/another/project"}):
            self.respond(dict(self.issue, **changes))
            with self.subTest(changes=changes), self.assertRaises((github.Ambiguous, github.Unavailable)):
                github.read_issue("org/project", 42)
        for changes in ({"number": 42}, {"id": 0}, {"head": None}, {"head": {"sha": "../other"}},
                        {"base": {"repo": dict(self.repo, full_name="org/other")}},
                        {"changed_files": False}, {"merged": "false"}):
            self.respond(dict(self.pr, **changes))
            with self.subTest(changes=changes), self.assertRaises((github.Ambiguous, github.Unavailable)):
                github.read_pull("org/project", 7)

    def test_closing_reference_must_match_by_id_repository_and_number_on_same_head(self):
        for page in (self.links(), self.links(self.link, self.link), self.links(self.link, head="b" * 40),
                     self.links(self.link, pr_id="PR_201"), self.links(dict(self.link, number=43)),
                     self.links(dict(self.link, id="I_101")),
                     self.links(dict(self.link, repository=dict(self.link["repository"], id="R_11"))),
                     self.links(dict(self.link, repository=dict(self.link["repository"], nameWithOwner="o/r")))):
            with self.subTest(page=page), self.assertRaises(github.Ambiguous):
                self.resolve(page)
        with self.assertRaises(github.Ambiguous):
            self.resolve(self.links(self.link, more=True), self.links(self.link, head="c" * 40))
        with self.assertRaises(github.Unavailable):
            self.resolve({"data": {"repository": None}})

    def test_feature_ownership_includes_previous_paths_and_requires_complete_file_list(self):
        with self.assertRaises(github.Ambiguous):
            self.resolve(self.links(self.link), [dict(self.files[0], status="removed"), self.files[1]])
        for path in ("specs/041-other/gates.md", "specs/042-other/gates.md", "specs/042-../gates.md",
                     ".specify/assessments/042-example/intake.md"):
            with self.subTest(path=path), self.assertRaises(github.Ambiguous):
                self.resolve(self.links(self.link), [self.files[0], dict(self.files[1], status="renamed",
                                                                         previous_filename=path)])
        for path in ("specs/041-example/gates.md", "specs/042-example/spec.md", "specs/42-example/gates.md"):
            with self.subTest(path=path), self.assertRaises(github.Ambiguous):
                self.resolve(self.links(self.link), [dict(self.files[0], filename=path), self.files[1]])
        for files in (self.files[:1], [self.files[0]] * 2, [self.files[0], {}]):
            with self.assertRaises(github.Unavailable):
                self.resolve(self.links(self.link), files)

    def test_recheck_refuses_head_identity_or_merge_drift(self):
        change = self.resolve(self.links(self.link), self.files, self.pr, self.links())
        with self.assertRaises(github.Ambiguous):
            github.recheck(change)
        for changes in ({"head": {"sha": "c" * 40}}, {"id": 201},
                        {"base": {"repo": dict(self.repo, id=11)}},
                        {"merged": True, "merged_at": "2026-12-16T12:00:00Z"}):
            change = self.resolve(self.links(self.link), self.files, dict(self.pr, **changes))
            with self.subTest(changes=changes), self.assertRaises(github.Ambiguous):
                github.recheck(change)

    def test_merged_pull_keeps_head_and_actual_merge_time(self):
        self.pr.update(merged=True, merged_at="2026-12-16T12:00:00Z")
        change = self.resolve(self.links(self.link), self.files, self.pr, self.links(self.link))
        github.recheck(change)
        self.assertEqual(change.head, "a" * 40)
        self.assertEqual(change.pull.merged_at, "2026-12-16T12:00:00Z")


def stamp(time):
    return f"2026-12-16T{time}:00Z"


class ReportFixture(ChangeFixture):
    def setUp(self):
        super().setUp()
        self.shas = [c * 40 for c in "bcdefa"]
        self.pr.update(head={"sha": self.shas[-1], "ref": "topic", "repo": self.repo},
                       commits=5, merged=True, merged_at=stamp("12:00"))
        self.commits = [{"sha": sha, "parents": [{"sha": prev}]} for prev, sha in
                        zip(self.shas, self.shas[1:])]
        self.pushes = [
            {"type": "PushEvent", "id": str(i), "repo": self.repo, "created_at": stamp(time),
             "payload": {"ref": "refs/heads/topic", "before": self.shas[i-1], "head": self.shas[i]}}
            for i, time in enumerate(["09:12", "09:40", "10:00", "10:15", "10:30"], 1)]
        self.snapshots = {self.shas[0]: dict.fromkeys(("spec", "gates", "tasks", "questions"))}
        for sha, state in zip(self.shas[1:], ["pending", "in-progress", "done", "in-progress", "done"]):
            finished = state == "done"
            ledger = ("---\nfeature: 042-example\nissue: 42\n"
                      f"implement: {state}\nconverge: {'converged' if finished else 'pending'}\n---\n")
            self.snapshots[sha] = {"spec": {"oid": "1" * 40}, "gates": self.blob(ledger),
                                   "tasks": self.blob("- [X] T001 task" if finished else "- [ ] T001 task"),
                                   "questions": None}
        self.rest = {"issues/42": self.issue, "pulls/7": self.pr, "pulls/7/files": self.files,
                     "pulls/7/commits": self.commits, "events": self.pushes, "issues/7/comments": [],
                     "issues/7/timeline": [], "pulls/7/reviews": [], "pulls/7/comments": []}
        self.runs = {}
        self.tasks = {"false": [], "true": []}
        self.run.side_effect = self.request

    @staticmethod
    def blob(text):
        return {"isTruncated": False, "text": text}

    def query(self, query, variables):
        if query == github.Query.CLOSING_ISSUES.value:
            return self.links(self.link)
        if query == github.Query.QUEUE.value:
            return {"data": {"repository": None}}
        self.assertEqual(query, github.Query.ARTIFACTS.value)
        sha = variables["spec"].split(":")[0]
        for key in self.snapshots[sha]:
            self.assertEqual(variables[key], f"{sha}:specs/042-example/{key}.md")
        return {"data": {"repository": self.snapshots[sha]}}

    def request(self, args, **options):
        if "graphql" in args:
            body = json.loads(options["input"])
            response = self.query(body["query"], body["variables"])
        else:
            self.assertIn("GET", args)
            url = urlsplit(args[-1])
            path = url.path.removeprefix("repos/org/project/")
            params = parse_qs(url.query)
            if path == "agents/repos/org/project/tasks":
                archived, = params["is_archived"]
                response = {"total_active_count": len(self.tasks["false"]),
                            "total_archived_count": len(self.tasks["true"]),
                            "tasks": self.tasks[archived]}
            elif path == "actions/runs":
                sha, = params["head_sha"]
                self.assertIn(sha, self.shas[1:])
                runs = self.runs.get(sha, [])
                response = {"total_count": len(runs), "workflow_runs": runs}
            else:
                response = self.rest[path]
        return subprocess.CompletedProcess(args, 0, json.dumps(response).encode())

    def report(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(duration.main(self.args), 0)
        return output.getvalue()

    def row(self, report, label):
        rows = [line for line in report.splitlines() if line.startswith(f"| {label} |")]
        self.assertEqual(len(rows), 1, report)
        return rows[0]


class PublicationTest(ReportFixture):
    def test_undated_final_push_preserves_known_endpoints(self):
        self.pushes[-1]["created_at"] = "2026-12-16"
        report = self.report()
        self.assertIn("12 min", self.row(report, "Specification"))
        row = self.row(report, "Implementation")
        self.assertIn("09:40:00Z", row)
        self.assertIn("incomplete:", row)
        self.assertNotIn("00:00:00Z", row)

    def test_truncated_artifact_does_not_discard_other_sources(self):
        final = self.snapshots[self.shas[-1]]
        final["tasks"] = {"isTruncated": True, "text": "- [X] T001 private"}
        report = self.report()
        self.assertIn("12 min", self.row(report, "Specification"))
        implementation = self.row(report, "Implementation")
        self.assertIn("09:40:00Z", implementation)
        self.assertIn("unavailable:", implementation)
        self.assertNotIn("private", report)
        final["tasks"] = self.blob("- [X] T001 task")
        final["questions"] = {"isTruncated": True, "text": "private"}
        self.assertIn("50 min", self.row(self.report(), "Implementation"))

    def test_conflicting_ledger_does_not_hide_specification(self):
        self.snapshots[self.shas[-1]]["gates"] = self.blob("---\nissue: 43\n---\n")
        report = self.report()
        self.assertIn("12 min", self.row(report, "Specification"))
        self.assertIn("ambiguous:", self.row(report, "Implementation"))

    def test_delivery_first_and_first_start_through_final_verification(self):
        report = self.report()
        self.assertLess(report.index("Delivery"), report.index("## Stages"))
        self.assertIn("3 hours", self.row(report, "Delivery"))
        self.assertIn("issue #42 created_at", report)
        self.assertIn("PR #7 merged_at", report)
        spec = self.row(report, "Specification")
        self.assertIn("12 min", spec)
        self.assertIn("push #1", spec)
        implementation = self.row(report, "Implementation")
        self.assertIn("50 min", implementation)
        self.assertIn(self.shas[2], implementation)
        self.assertIn(self.shas[5], implementation)

    def test_later_convergence_pass_advances_final_verification(self):
        def converged(passes):
            ledger = ("---\nfeature: 042-example\nissue: 42\nimplement: done\n"
                      f"converge: converged\nconverge_passes: {passes}\n---\n")
            return {"spec": {"oid": "1" * 40}, "gates": self.blob(ledger),
                    "tasks": self.blob("- [X] T001 task"), "questions": None}
        for sha, passes in zip(self.shas[3:], ("1", "1", "2")):
            self.snapshots[sha] = converged(passes)
        self.assertIn("50 min", self.row(self.report(), "Implementation"))
        self.snapshots[self.shas[-1]] = converged("1")
        self.assertIn("20 min", self.row(self.report(), "Implementation"))

    def test_missing_publication_and_reopened_work_leave_gaps(self):
        self.pushes.pop(0)
        self.snapshots[self.shas[-1]]["tasks"] = self.blob("- [ ] T002 follow-up")
        report = self.report()
        self.assertIn("unavailable", self.row(report, "Specification"))
        self.assertNotIn("50 min", self.row(report, "Implementation"))
        self.assertIn("3 hours", self.row(report, "Delivery"))
        self.pushes.clear()
        self.pr.update(merged=False, merged_at=None)
        report = self.report()
        self.assertIn("incomplete", self.row(report, "Delivery"))
        self.assertIn("unavailable", self.row(report, "Implementation"))

    def test_batch_push_publishes_only_final_tree_and_requires_correct_branch(self):
        self.pushes[0]["payload"]["ref"] = "refs/heads/other"
        self.pushes[1]["payload"]["before"] = self.shas[0]
        self.assertIn("40 min", self.row(self.report(), "Specification"))
        self.pushes.append(dict(self.pushes[-1], created_at=stamp("10:31")))
        self.assertIn("ambiguous", self.row(self.report(), "Implementation"))


def comment(key, time, body, bot=False):
    user = {"type": "Bot", "login": "github-actions[bot]"} if bot else {"type": "User", "login": "owner"}
    return {"id": key, "user": user, "created_at": stamp(time), "updated_at": stamp(time), "body": body}


class HumanWaitTest(ReportFixture):
    def setUp(self):
        super().setUp()
        self.comments = self.rest["issues/7/comments"]
        self.questions = ("---\nfeature: 042-example\ngate: clarify\nround: 1\nstatus: open\n---\n"
                          "## Q1: private question\n## Q2: another\n")
        for i, (number, state, refs) in enumerate([(1, "open", []), (1, "answered", [11, 12]),
                                                   (2, "open", []), (2, "answered", [13])], 1):
            text = self.questions.replace("round: 1", f"round: {number}").replace("open", state)
            for ref in refs:
                text += f"https://github.com/org/project/pull/7#issuecomment-{ref}\n"
            self.snapshots[self.shas[i]]["questions"] = self.blob(text)
        notice = "<!-- sdd-notify:waiting:sdd:needs-input round=sdd:clarify|1|0|pending||clarify|1 -->"
        self.comments.extend([comment(9, "09:12", notice, True), comment(10, "09:13", notice, True),
                              comment(11, "09:13", "@copilot Q1: A"), comment(12, "09:16", "@copilot Q2: B"),
                              comment(13, "10:07", "@copilot Q1: C, Q2: yes")])

    def test_conflicting_final_push_keeps_prior_intervals_and_start(self):
        for duplicate in (dict(self.pushes[-1], created_at=stamp("10:31")),
                          dict(self.pushes[-1], id="6")):
            with self.subTest(push=duplicate["id"]):
                self.pushes.append(duplicate)
                report = self.report()
                self.assertIn("12 min", self.row(report, "Specification"))
                self.assertIn("4 min", self.row(report, "Clarify 1"))
                self.assertIn("7 min", self.row(report, "Clarify 2"))
                row = self.row(report, "Implementation")
                self.assertIn("09:40:00Z", row)
                self.assertIn("ambiguous", row)
                self.assertNotIn("10:30:00Z", row)
                self.assertIn("ambiguous", self.row(report, "Push history"))
                self.pushes.pop()

    def test_reversed_late_push_times_do_not_erase_independent_prefix(self):
        self.pushes[-1]["created_at"] = stamp("10:14")
        report = self.report()
        self.assertIn("12 min", self.row(report, "Specification"))
        self.assertIn("4 min", self.row(report, "Clarify 1"))
        self.assertIn("09:40:00Z", self.row(report, "Implementation"))
        self.assertIn("ambiguous", self.row(report, "Implementation"))
        self.assertNotIn("7 min", self.row(report, "Clarify 2"))

    def test_missing_middle_push_keeps_verified_prefix_without_bridging(self):
        self.pushes.pop(2)
        report = self.report()
        self.assertIn("12 min", self.row(report, "Specification"))
        self.assertIn("4 min", self.row(report, "Clarify 1"))
        self.assertNotIn("7 min", report)
        row = self.row(report, "Implementation")
        self.assertIn("09:40:00Z", row)
        self.assertIn("unavailable", row)
        self.assertNotIn("10:30:00Z", row)
        self.assertIn("unavailable", self.row(report, "Push history"))
        self.assertIn("3 hours", self.row(report, "Delivery"))

    def test_missing_push_while_waiting_does_not_pair_later_answer(self):
        self.pushes.pop(1)
        self.snapshots[self.shas[3]]["questions"] = self.snapshots[self.shas[2]]["questions"]
        row = self.row(self.report(), "Clarify 1")
        self.assertIn("09:12:00Z", row)
        self.assertIn("unavailable", row)
        self.assertNotIn("4 min", row)

    def test_rounds_without_retained_pushes_match_notices_without_publication(self):
        del self.pushes[:-1]
        report = self.report()
        first = self.row(report, "Clarify 1")
        self.assertIn("4 min", first)
        self.assertNotIn("push #", first)
        self.assertIn("unavailable", self.row(report, "Clarify 2"))
        self.assertIn("unavailable", self.row(report, "Specification"))
        self.assertIn("unavailable", self.row(report, "Push history"))

    def test_changed_options_are_a_new_request(self):
        options = "**Question:** pick one\n| A | Keep |\n| B | Drop |\n"
        self.snapshots[self.shas[1]]["questions"]["text"] += options
        self.snapshots[self.shas[2]]["questions"] = self.blob(self.questions + options.replace("Keep", "Rename"))
        report = self.report()
        for i in (1, 2):
            self.assertIn("ambiguous", self.row(report, f"Clarify 1 at {self.shas[i]}"))

    def test_conflicting_comment_copy_affects_only_its_round(self):
        self.comments.append(dict(self.comments[-1], body="@copilot Q1: D, Q2: no"))
        report = self.report()
        self.assertIn("4 min", self.row(report, "Clarify 1"))
        self.assertIn("ambiguous", self.row(report, "Clarify 2"))
        self.assertNotIn("PR comments", report)

    def test_snapshot_after_gap_is_not_a_request_publication(self):
        self.pushes.pop(1)
        row = self.row(self.report(), "Clarify 2")
        self.assertIn("unavailable", row)
        self.assertNotIn("push #3", row)
        self.assertIn("10:07:00Z", row)
        notice = self.comments[0]["body"].replace("clarify|1 -->", "clarify|2 -->")
        self.comments.append(comment(14, "10:01", notice, True))
        self.assertIn("6 min", self.row(self.report(), "Clarify 2"))

    def test_partial_record_keeps_original_request_and_each_answer_reference(self):
        self.pushes[1]["created_at"] = stamp("09:14")
        prefix = "https://github.com/org/project/pull/7#issuecomment-"
        partial = self.questions + f"Q1 answered: {prefix}11\n"
        self.snapshots[self.shas[2]]["questions"] = self.blob(partial)
        final = self.questions.replace("status: open", "status: answered") + f"{prefix}12\n"
        self.snapshots[self.shas[3]]["questions"] = self.blob(final)
        row = self.row(self.report(), "Clarify 1")
        for value in ("4 min", "09:12:00Z", "09:16:00Z", "push #1", "comment #11", "comment #12"):
            self.assertIn(value, row)
        self.snapshots[self.shas[3]]["questions"] = self.blob(partial)
        row = self.row(self.report(), "Clarify 1")
        self.assertIn("incomplete", row)
        self.assertIn("comment #11", row)

    def test_reopened_or_changed_questions_do_not_merge_with_original_request(self):
        for index, text in ((3, self.questions), (2, self.questions.replace("another", "revised"))):
            with self.subTest(index=index):
                self.snapshots[self.shas[index]]["questions"] = self.blob(text)
                report = self.report()
                for i in (1, index):
                    row = self.row(report, f"Clarify 1 at {self.shas[i]}")
                    self.assertIn("ambiguous", row)
                    self.assertIn(f"push #{i}", row)
                self.snapshots[self.shas[index]]["questions"] = None

    def test_denied_comments_preserve_published_requests(self):
        self.rest["issues/7/comments"] = {"message": "private denial"}
        report = self.report()
        for number, start in ((1, "09:12"), (2, "10:00")):
            row = self.row(report, f"Clarify {number}")
            self.assertIn("unavailable:", row)
            self.assertIn(start, row)
        self.assertNotIn("private", report)

    def test_truncated_answer_preserves_prior_round_and_current_request(self):
        self.snapshots[self.shas[4]]["questions"]["isTruncated"] = True
        report = self.report()
        self.assertIn("4 min", self.row(report, "Clarify 1"))
        self.assertIn("10:00:00Z", self.row(report, "Clarify 2"))
        self.assertIn("unavailable:", self.row(report, "Clarify 2"))

    def test_unreadable_ledger_does_not_erase_human_evidence(self):
        self.snapshots[self.shas[1]]["gates"]["isTruncated"] = True
        report = self.report()
        self.assertIn("4 min", self.row(report, "Clarify 1"))
        self.assertIn("7 min", self.row(report, "Clarify 2"))
        self.assertIn("unavailable:", self.row(report, "Implementation"))

    def test_final_required_reply_not_agent_processing_or_duplicate_notification(self):
        report = self.report()
        first = self.row(report, "Clarify 1")
        self.assertIn("4 min", first)
        self.assertIn("comment #12", first)
        self.assertIn("comment #11", first)
        self.assertLess(first.index("comment #11"), first.index("comment #12"))
        self.assertIn("7 min", self.row(report, "Clarify 2"))
        self.assertNotIn("private", report)
        self.pushes.clear()
        self.assertIn("4 min", self.row(self.report(), "Clarify 1"))
        self.rest["events"] = {"message": "unavailable"}
        self.assertIn("4 min", self.row(self.report(), "Clarify 1"))

    def test_reply_after_published_decision_is_not_a_wait(self):
        self.comments[3].update(created_at=stamp("10:05"), updated_at=stamp("10:05"))
        report = self.report()
        row = self.row(report, "Clarify 1")
        self.assertIn("ambiguous", row)
        self.assertNotIn("53 min", row)
        for ref in ("push #2", "comment #11", "comment #12"):
            self.assertIn(ref, row)
        self.assertIn("7 min", self.row(report, "Clarify 2"))

    def test_repeated_reference_keeps_first_partial_decision_bound(self):
        self.snapshots[self.shas[3]]["questions"] = self.snapshots[self.shas[2]]["questions"]
        self.snapshots[self.shas[2]]["questions"] = self.blob(
            self.questions + "Q1 answered https://github.com/org/project/pull/7#issuecomment-11\n")
        self.pushes[1]["created_at"] = stamp("09:12")
        self.assertIn("ambiguous", self.row(self.report(), "Clarify 1"))
        self.pushes[1]["created_at"] = stamp("09:13")
        self.assertIn("4 min", self.row(self.report(), "Clarify 1"))

    def test_unanswered_and_edited_replies(self):
        self.comments[3]["updated_at"] = stamp("09:20")
        self.assertIn("ambiguous", self.row(self.report(), "Clarify 1"))
        self.comments.pop(3)
        self.assertIn("incomplete", self.row(self.report(), "Clarify 1"))

    def test_explicit_approval_and_analysis_are_distinct_even_with_same_round(self):
        for i in range(1, 5):
            blob = self.snapshots[self.shas[i]]["questions"]
            text = blob["text"].replace("clarify", "analyze")
            if i > 2:
                text = text.replace("round: 2", "round: 1").replace("private question", "Approval to implement")
                text = text.replace("## Q2: another", "| A | Approve: start implementation |\n"
                                    "| B | Request changes (describe them) |")
            blob["text"] = text
        self.comments[-1]["body"] = "@copilot+model:high approve"
        report = self.report()
        self.assertIn("4 min", self.row(report, "Analyze 1"))
        self.assertIn("7 min", self.row(report, "Approval 1"))
        self.comments[-1]["body"] = "@copilot Q1: A"
        self.assertIn("7 min", self.row(self.report(), "Approval 1"))
        self.comments[-1]["body"] = "@copilot Q1: B"
        self.assertIn("incomplete", self.row(self.report(), "Approval 1"))
        self.comments[-1]["body"] = "looks good"
        self.assertIn("incomplete", self.row(self.report(), "Approval 1"))
        self.comments[-1]["body"] = "@copilot approve"
        for i in (3, 4):
            blob = self.snapshots[self.shas[i]]["questions"]
            blob["text"] = blob["text"].replace("Approval to implement", "Implementation approval")
        self.assertIn("7 min", self.row(self.report(), "Approval 1"))


class ReviewTest(ReportFixture):
    def setUp(self):
        super().setUp()
        self.timeline = self.rest["issues/7/timeline"]
        self.reviews = self.rest["pulls/7/reviews"]
        self.threads = self.rest["pulls/7/comments"]
        self.footer = "<!-- gh-aw-agentic-workflow: workflow_id: sdd-review-triage, run: /runs/41 -->"
        for i, minute in enumerate((30, 40), 1):
            self.timeline.append({"event": "review_requested", "id": i,
                                  "requested_reviewer": {"id": 8, "login": "reviewer"},
                                  "created_at": stamp(f"10:{minute}")})
            self.reviews.append({"id": i + 10, "user": {"id": 8, "login": "reviewer"},
                                 "submitted_at": stamp(f"10:{minute+2}"), "state": "COMMENTED",
                                 "commit_id": self.shas[-1]})
        self.threads.extend([dict(comment(21, "10:32", "private"), pull_request_review_id=11),
                             dict(comment(22, "10:32", "private"), pull_request_review_id=11),
                             dict(comment(23, "10:33", self.footer, True), in_reply_to_id=21),
                             dict(comment(24, "10:35", self.footer, True), in_reply_to_id=22)])
        self.rest["issues/7/comments"].append(comment(
            25, "10:46", "### Review triage: round 2\nhttps://github.com/org/project/pull/7"
                         "#pullrequestreview-12\n" + self.footer, True))

    def test_conflicting_push_never_establishes_a_review_head(self):
        self.pushes.append(dict(self.pushes[-1], created_at=stamp("10:31")))
        self.reviews[0]["commit_id"] = self.shas[-2]
        report = self.report()
        for review in (11, 12):
            self.assertNotIn("2 min", self.row(report, f"Review {review}"))
        self.assertIn("3 min", self.row(report, "Triage 11 / 41"))

    def test_conflicting_middle_push_retains_later_independent_head(self):
        self.pushes.append(dict(self.pushes[2], created_at=stamp("10:01")))
        self.timeline[0]["created_at"] = stamp("10:03")
        self.reviews[0]["commit_id"] = self.shas[2]
        report = self.report()
        self.assertIn("unavailable", self.row(report, "Review 11"))
        self.assertIn("2 min", self.row(report, "Review 12"))
        self.assertIn("ambiguous", self.row(report, "Implementation"))

    def test_missing_final_push_cannot_imply_previous_review_head(self):
        self.pushes.pop()
        self.reviews[0]["commit_id"] = self.shas[-2]
        self.timeline[1]["commit_id"] = self.shas[-1]
        report = self.report()
        row = self.row(report, "Review 11")
        self.assertIn("unavailable", row)
        self.assertIn("timeline #1", row)
        self.assertIn("review #11", row)
        self.assertIn("3 min", self.row(report, "Triage 11 / 41"))
        self.assertIn("2 min", self.row(report, "Review 12"))

    def test_review_in_missing_middle_cannot_use_preceding_head(self):
        self.pushes.pop(2)
        self.timeline[0]["created_at"] = stamp("10:01")
        self.reviews[0].update(commit_id=self.shas[2], submitted_at=stamp("10:03"))
        report = self.report()
        self.assertIn("unavailable", self.row(report, "Review 11"))
        self.assertIn("2 min", self.row(report, "Review 12"))

    def test_later_gap_does_not_invalidate_a_bounded_request(self):
        self.pushes.pop()
        self.timeline[0]["created_at"] = stamp("10:01")
        self.reviews[0].update(commit_id=self.shas[3], submitted_at=stamp("10:03"))
        self.assertIn("2 min", self.row(self.report(), "Review 11"))

    def test_conflicting_timeline_keeps_submissions_and_triage(self):
        self.timeline.append(dict(self.timeline[0], created_at=stamp("10:31")))
        report = self.report()
        row = self.row(report, "Review 11")
        self.assertIn("10:32:00Z", row)
        self.assertIn("ambiguous:", row)
        self.assertIn("3 min", self.row(report, "Triage 11 / 41"))
        self.assertIn("2 min", self.row(report, "Review 12"))
        self.assertNotIn("Review timeline", report)

    def test_cancellation_tied_with_request_is_not_ordered_by_kind(self):
        self.timeline.append(dict(self.timeline[0], event="review_request_removed", id=4))
        report = self.report()
        self.assertIn("ambiguous", self.row(report, "Review 11"))
        self.assertNotIn("2 min", self.row(report, "Review 11"))
        self.assertIn("2 min", self.row(report, "Review 12"))

    def test_explain_answers_are_not_triage_outcomes(self):
        for reply in self.threads[2:]:
            reply["body"] = "💬 **Explained** ([question](https://example.test)): why\n" + self.footer
        report = self.report()
        self.assertIn("incomplete", self.row(report, "Triage 11"))
        self.assertNotIn("Triage 11 / 41", report)

    def test_invalid_review_revision_keeps_independent_cycles_and_submission(self):
        self.reviews[-1]["commit_id"] = "private | invalid"
        report = self.report()
        self.assertIn("2 min", self.row(report, "Review 11"))
        self.assertIn("10:42:00Z", self.row(report, "Review 12"))
        self.assertIn("unavailable:", self.row(report, "Review 12"))
        self.assertIn("4 min", self.row(report, "Triage 12 / 41"))
        self.assertNotIn("private", report)

    def test_undated_request_does_not_affect_another_reviewer(self):
        self.timeline[0].update(requested_reviewer={"id": 9}, created_at=None)
        self.reviews[0]["user"] = {"id": 9}
        report = self.report()
        self.assertIn("incomplete:", self.row(report, "Review 11"))
        self.assertIn("2 min", self.row(report, "Review 12"))
        self.assertIn("3 min", self.row(report, "Triage 11 / 41"))

    def test_unreadable_threads_preserve_explicit_summary(self):
        self.rest["pulls/7/comments"] = {"message": "private"}
        report = self.report()
        self.assertIn("2 min", self.row(report, "Review 11"))
        self.assertIn("unavailable:", self.row(report, "Triage 11"))
        self.assertIn("4 min", self.row(report, "Triage 12 / 41"))

    def test_two_cycles_and_last_required_thread_outcome(self):
        report = self.report()
        for review in (11, 12):
            self.assertIn("2 min", self.row(report, f"Review {review}"))
        self.assertIn("3 min", self.row(report, "Triage 11 / 41"))
        self.assertIn("4 min", self.row(report, "Triage 12 / 41"))
        self.assertNotIn("private", report)

    def test_imitations_and_quoted_footers_are_not_outcomes(self):
        self.threads[-1]["user"]["type"] = "User"
        self.rest["issues/7/comments"][0]["body"] += self.footer.replace("sdd-review-triage", "other")
        report = self.report()
        self.assertIn("incomplete", self.row(report, "Triage 11 / 41"))
        self.assertIn("incomplete", self.row(report, "Triage 12"))

    def test_edited_triage_outcomes_cannot_date_their_round(self):
        self.threads[-1]["updated_at"] = stamp("10:50")
        report = self.report()
        self.assertIn("ambiguous", self.row(report, "Triage 11 / 41"))
        self.assertIn("reply #24", self.row(report, "Triage 11 / 41"))
        self.assertNotIn("3 min", self.row(report, "Triage 11 / 41"))
        self.threads[-1]["updated_at"] = self.threads[-1]["created_at"]
        self.rest["issues/7/comments"][0]["updated_at"] = stamp("10:50")
        self.assertIn("ambiguous", self.row(self.report(), "Triage 12 / 41"))
        self.assertNotIn("4 min", self.row(self.report(), "Triage 12 / 41"))

    def test_repeated_triage_runs_and_unordered_replies(self):
        self.threads.insert(0, dict(comment(26, "10:36", self.footer, True), in_reply_to_id=22))
        for parent in (21, 22):
            self.threads.append(dict(comment(parent + 10, "10:37", self.footer.replace("41", "42"), True),
                                     in_reply_to_id=parent))
        report = self.report()
        self.assertIn("4 min", self.row(report, "Triage 11 / 41"))
        self.assertIn("5 min", self.row(report, "Triage 11 / 42"))

    def test_later_round_needs_only_reopened_or_undecided_threads(self):
        later = self.footer.replace("41", "42")
        self.threads.extend([dict(comment(30, "10:36", "triage: apply"), in_reply_to_id=22),
                             dict(comment(31, "10:38", later, True), in_reply_to_id=22)])
        self.assertIn("6 min", self.row(self.report(), "Triage 11 / 42"))
        self.threads.append(dict(comment(32, "10:36", "triage: explain why"), in_reply_to_id=21))
        self.assertIn("6 min", self.row(self.report(), "Triage 11 / 42"))
        self.threads[-1]["body"] = "triage: reject not needed"
        self.assertIn("incomplete", self.row(self.report(), "Triage 11 / 42"))
        self.assertIn("3 min", self.row(self.report(), "Triage 11 / 41"))

    def test_ambiguous_unrequested_and_unanswered_reviews(self):
        self.timeline.append(dict(self.timeline[0], id=3, created_at=stamp("10:31")))
        self.timeline[1]["requested_reviewer"] = {"id": 7}
        report = self.report()
        self.assertIn("ambiguous", self.row(report, "Review 11"))
        self.assertIn("timeline #1", self.row(report, "Review 11"))
        self.assertIn("timeline #3", self.row(report, "Review 11"))
        self.assertIn("3 min", self.row(report, "Triage 11 / 41"))
        self.assertIn("incomplete", self.row(report, "Review 12"))
        self.assertIn("incomplete", self.row(report, "Review request 2"))

    def test_removed_request_and_different_revision_are_not_matched(self):
        self.timeline.append(dict(self.timeline[0], event="review_request_removed", id=4,
                                  created_at=stamp("10:31")))
        self.reviews[-1]["commit_id"] = self.shas[2]
        report = self.report()
        self.assertIn("incomplete", self.row(report, "Review 11"))
        self.assertNotIn("2 min", self.row(report, "Review 12"))


class ReadinessTest(ReportFixture):
    def setUp(self):
        super().setUp()
        self.pr["base"]["ref"] = "main"
        self.pr["created_at"] = stamp("09:12")
        self.queue = [self.queue_event("Added", "11:50")]
        self.rules = [
            {"type": "required_status_checks", "parameters": {
                "strict_required_status_checks_policy": False,
                "required_status_checks": [{"context": "test", "integration_id": 7}]}},
            {"type": "pull_request", "parameters": {
                "required_approving_review_count": 1, "required_review_thread_resolution": True,
                "require_code_owner_review": False, "require_last_push_approval": False,
                "dismiss_stale_reviews_on_push": True}},
        ]
        self.suite = {"id": 80, "repository_id": 10, "ref": "refs/heads/main", "result": "pass",
                      "after_sha": self.pr["merge_commit_sha"], "pushed_at": stamp("12:00"),
                      "rule_evaluations": [
                          {"rule_source": {"type": "ruleset", "id": 81}, "enforcement": "active",
                           "rule_type": rule["type"], "result": "pass"} for rule in self.rules]}
        self.suite["rule_evaluations"][1]["metadata"] = {"pull_request": {
            "id": 200, "number": 7, "reviews": [{"id": 91, "state": "APPROVED"}]}}
        version = {"version_id": 1, "updated_at": stamp("08:00")}
        self.checks = [self.check(51, "10:50", "11:00"), self.check(52, "11:10", "11:20", "failure"),
                       self.check(53, "11:30", "11:35")]
        self.rest.update({
            "rulesets/rule-suites": [self.suite], "rulesets/rule-suites/80": self.suite,
            "rulesets/81/history": [version],
            "rulesets/81/history/1": dict(version, state={"id": 81, "target": "branch",
                "source_type": "Repository", "source": "org/project", "enforcement": "active",
                "rules": self.rules}),
            f"commits/{self.shas[-1]}/check-runs": {"check_runs": self.checks, "total_count": 3},
            f"commits/{self.shas[-1]}/statuses": [],
            "pulls/7/reviews": [{"id": 91, "user": {"id": 9}, "submitted_at": stamp("10:55"),
                                 "state": "APPROVED", "commit_id": self.shas[-1]}],
        })

    @staticmethod
    def queue_event(action, time):
        return {"__typename": action + ("To" if action == "Added" else "From") + "MergeQueueEvent",
                "id": "Q_" + time.replace(":", ""), "createdAt": stamp(time)}

    def check(self, key, start, end, conclusion="success"):
        return {"id": key, "name": "test", "app": {"id": 7}, "head_sha": self.shas[-1],
                "started_at": stamp(start), "completed_at": stamp(end), "conclusion": conclusion}

    def query(self, query, variables):
        if query == github.Query.QUEUE.value:
            return {"data": {"repository": {"pullRequest": {
                "id": "PR_200", "headRefOid": self.shas[-1], "timelineItems": {
                    "totalCount": len(self.queue), "nodes": self.queue, "pageInfo": {"hasNextPage": False}}}}}}
        return super().query(query, variables)

    def test_missing_earlier_push_keeps_verified_final_head(self):
        self.pushes.pop(2)
        report = self.report()
        self.assertIn("25 min", self.row(report, "Ready to merge"))
        self.assertIn("unavailable", self.row(report, "Implementation"))

    def test_invalid_ref_does_not_break_delivery_or_queue(self):
        self.pr["base"]["ref"] = "private\ud800"
        report = self.report()
        self.assertIn("3 hours", self.row(report, "Delivery"))
        self.assertIn("10 min", self.row(report, "Merge queue"))
        self.assertIn("unavailable:", self.row(report, "Ready to merge"))
        self.assertNotIn("private", report)

    def test_last_sustained_readiness_includes_queue_and_ignores_later_build(self):
        self.checks.append(self.check(54, "11:51", "11:59", "failure"))
        self.rest[f"commits/{self.shas[-1]}/check-runs"]["total_count"] += 1
        report = self.report()
        row = self.row(report, "Ready to merge")
        self.assertIn("25 min", row)
        for ref in ("check #53", "ruleset #81", "review #91", "PR #7 merged_at"):
            self.assertIn(ref, row)
        self.assertIn("10 min", self.row(report, "Merge queue"))
        self.assertNotIn("check #54", row)

    def test_direct_merge_requeue_and_review_dismissal(self):
        self.queue.clear()
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))
        self.queue.extend([self.queue_event("Added", "11:02"), self.queue_event("Removed", "11:12"),
                           self.queue_event("Added", "11:50")])
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))
        self.rest["issues/7/timeline"].append({"event": "review_dismissed", "id": 92,
            "created_at": stamp("11:38"), "dismissed_review": {"review_id": 91, "state": "approved"}})
        self.rest["pulls/7/reviews"][0]["state"] = "DISMISSED"
        self.assertNotIn("25 min", self.row(self.report(), "Ready to merge"))
        self.rest["pulls/7/reviews"].append({"id": 93, "user": {"id": 9}, "state": "APPROVED",
            "commit_id": self.shas[-1], "submitted_at": stamp("11:40")})
        self.suite["rule_evaluations"][1]["metadata"]["pull_request"]["reviews"] = [
            {"id": 93, "state": "APPROVED"}]
        self.assertIn("20 min", self.row(self.report(), "Ready to merge"))

    def test_superseded_prior_revision_review_does_not_block_final_readiness(self):
        reviews = self.rest["pulls/7/reviews"]
        reviews.insert(0, {"id": 90, "user": {"id": 8}, "state": "APPROVED",
                           "commit_id": self.shas[-2], "submitted_at": stamp("10:40")})
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))

    def test_same_reviewer_prior_revision_approval_does_not_block_final_readiness(self):
        reviews = self.rest["pulls/7/reviews"]
        self.assertEqual((9, self.shas[-1]), (reviews[0]["user"]["id"], reviews[0]["commit_id"]))
        reviews.insert(0, {"id": 90, "user": {"id": 9}, "state": "APPROVED",
                           "commit_id": self.shas[-2], "submitted_at": stamp("10:40")})
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))

    def test_dismissed_prior_revision_review_does_not_block_final_readiness(self):
        reviews = self.rest["pulls/7/reviews"]
        reviews.insert(0, {"id": 90, "user": {"id": 8}, "state": "DISMISSED",
                           "commit_id": self.shas[-2], "submitted_at": stamp("10:40")})
        self.rest["issues/7/timeline"].append({"event": "review_dismissed", "id": 92,
            "created_at": stamp("10:45"), "dismissed_review": {"review_id": 90, "state": "approved"}})
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))

    def test_prior_revision_approval_cannot_establish_final_readiness(self):
        self.rest["pulls/7/reviews"][:] = [{"id": 90, "user": {"id": 8}, "state": "APPROVED",
                                           "commit_id": self.shas[-2], "submitted_at": stamp("10:40")}]
        self.suite["rule_evaluations"][1]["metadata"]["pull_request"]["reviews"] = [
            {"id": 90, "state": "APPROVED"}]
        self.assertIn("unavailable", self.row(self.report(), "Ready to merge"))

    def test_conflicting_final_revision_reviews_remain_ambiguous(self):
        reviews = self.rest["pulls/7/reviews"]
        reviews.append(dict(reviews[0], state="CHANGES_REQUESTED"))
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))

    def test_disputed_prior_revision_reviews_do_not_block_final_readiness(self):
        reviews = self.rest["pulls/7/reviews"]
        stale = {"id": 90, "user": {"id": 8}, "state": "APPROVED",
                 "commit_id": self.shas[-2], "submitted_at": stamp("10:40")}
        reviews.extend([stale, dict(stale, state="COMMENTED")])
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))
        reviews[-1]["state"] = "CHANGES_REQUESTED"
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))

    def test_prior_revision_change_request_blocks_until_dismissed_or_superseded(self):
        reviews = self.rest["pulls/7/reviews"]
        reviews.insert(0, {"id": 90, "user": {"id": 8}, "state": "CHANGES_REQUESTED",
                           "commit_id": self.shas[-2], "submitted_at": stamp("10:20")})
        self.assertIn("unavailable", self.row(self.report(), "Ready to merge"))
        reviews[0]["state"] = "DISMISSED"
        self.rest["issues/7/timeline"].append({"event": "review_dismissed", "id": 92,
            "created_at": stamp("11:38"), "dismissed_review": {"review_id": 90, "state": "changes_requested"}})
        self.assertIn("22 min", self.row(self.report(), "Ready to merge"))
        reviews[0]["state"] = "CHANGES_REQUESTED"
        self.rest["issues/7/timeline"].clear()
        reviews.insert(1, {"id": 89, "user": {"id": 8}, "state": "APPROVED",
                           "commit_id": self.shas[-2], "submitted_at": stamp("10:25")})
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))

    def test_dismissing_older_approval_keeps_newer_final_head_approval(self):
        reviews = self.rest["pulls/7/reviews"]
        reviews.append({"id": 93, "user": {"id": 9}, "state": "APPROVED",
                        "commit_id": self.shas[-1], "submitted_at": stamp("11:00")})
        reviews[0]["state"] = "DISMISSED"
        self.rest["issues/7/timeline"].append({"event": "review_dismissed", "id": 92,
            "created_at": stamp("11:38"), "dismissed_review": {"review_id": 91, "state": "approved"}})
        self.suite["rule_evaluations"][1]["metadata"]["pull_request"]["reviews"] = [
            {"id": 93, "state": "APPROVED"}]
        self.assertIn("25 min", self.row(self.report(), "Ready to merge"))

    def test_dismissal_after_admission_keeps_original_review_state(self):
        reviews = self.rest["pulls/7/reviews"]
        reviews.append({"id": 93, "user": {"id": 9}, "state": "APPROVED",
                        "commit_id": self.shas[-1], "submitted_at": stamp("11:00")})
        reviews[0]["state"] = "DISMISSED"
        self.rest["issues/7/timeline"].append({"event": "review_dismissed", "id": 92,
            "created_at": stamp("11:55"), "dismissed_review": {"review_id": 91, "state": "approved"}})
        self.suite["rule_evaluations"][1]["metadata"]["pull_request"]["reviews"] = [
            {"id": 93, "state": "APPROVED"}]
        row = self.row(self.report(), "Ready to merge")
        self.assertIn("25 min", row)
        self.assertNotIn("timeline #92", row)
        self.rest["issues/7/timeline"][-1]["created_at"] = stamp("10:50")
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))

    def test_no_guess_from_merge_or_current_state(self):
        self.rest["rulesets/81/history"].clear()
        report = self.report()
        self.assertIn("unavailable", self.row(report, "Ready to merge"))
        self.assertIn("10 min", self.row(report, "Merge queue"))
        self.assertIn("3 hours", self.row(report, "Delivery"))

    def test_undated_thread_resolution_or_foreign_head_blocks_readiness(self):
        self.rest["pulls/7/comments"] = [dict(comment(101, "11:00", "private"), pull_request_review_id=91)]
        self.assertIn("unavailable", self.row(self.report(), "Ready to merge"))
        self.rest["pulls/7/comments"].clear()
        self.checks[-1]["head_sha"] = self.shas[-2]
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))

    def test_conflicting_thread_copies_block_required_resolution(self):
        first = dict(comment(101, "10:40", "private"), pull_request_review_id=91)
        self.rest["pulls/7/comments"] = [first, dict(first, body="edited")]
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))

    def test_committed_timeline_events_without_ids_are_ignored(self):
        self.rest["issues/7/timeline"] = [
            {"event": "committed", "sha": self.shas[-1], "node_id": "C_1"},
            {"id": 71, "event": "converted_to_draft", "created_at": stamp("11:38")},
            {"id": 72, "event": "ready_for_review", "created_at": stamp("11:43")}]
        self.assertIn("17 min", self.row(self.report(), "Ready to merge"))

    def test_earlier_admission_and_unfinished_retry_cannot_date_final_readiness(self):
        self.queue[:] = [self.queue_event("Added", "10:20")]
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))
        self.queue[:] = [self.queue_event("Added", "11:50")]
        self.checks.append(dict(self.check(54, "11:40", "11:52"), completed_at=None, conclusion=None))
        self.rest[f"commits/{self.shas[-1]}/check-runs"]["total_count"] += 1
        self.assertIn("unavailable", self.row(self.report(), "Ready to merge"))

    def test_parallel_required_checks_may_finish_together(self):
        self.rules[0]["parameters"]["required_status_checks"].append({"context": "build"})
        self.checks.append(dict(self.check(54, "11:30", "11:35"), name="build"))
        self.rest[f"commits/{self.shas[-1]}/check-runs"]["total_count"] += 1
        row = self.row(self.report(), "Ready to merge")
        self.assertIn("25 min", row)
        self.assertIn("check #54", row)
        self.assertIn("check #53", row)

    def test_zero_duration_required_check_establishes_readiness(self):
        self.checks[-1]["completed_at"] = self.checks[-1]["started_at"]
        self.assertIn("30 min", self.row(self.report(), "Ready to merge"))
        self.checks.append(self.check(54, "11:30", "11:30", "failure"))
        self.rest[f"commits/{self.shas[-1]}/check-runs"]["total_count"] += 1
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))

    def test_new_draft_invalidates_readiness_until_ready_again(self):
        self.rest["issues/7/timeline"] = [
            {"id": 71, "event": "converted_to_draft", "created_at": stamp("11:38")},
            {"id": 72, "event": "ready_for_review", "created_at": stamp("11:43")}]
        self.assertIn("17 min", self.row(self.report(), "Ready to merge"))
        self.rest["issues/7/timeline"].pop(0)
        self.assertIn("17 min", self.row(self.report(), "Ready to merge"))

    def test_only_demonstrably_counted_approval_establishes_readiness(self):
        self.rest["pulls/7/reviews"][0]["submitted_at"] = stamp("11:41")
        self.rest["pulls/7/reviews"].append({"id": 94, "user": {"id": 10}, "state": "APPROVED",
            "commit_id": self.shas[-1], "submitted_at": stamp("11:10")})
        self.assertIn("19 min", self.row(self.report(), "Ready to merge"))

    def test_overlapping_attempts_on_one_context_do_not_prove_readiness(self):
        self.checks[1]["completed_at"] = stamp("11:38")
        self.assertIn("ambiguous", self.row(self.report(), "Ready to merge"))


class ConcurrentFixture(ReportFixture):
    def setUp(self):
        super().setUp()
        self.sha = self.shas[3]
        self.linked = {"id": 200, "number": 7, "head": {"sha": self.sha},
                       "base": {"repo": self.repo}}
        self.workflow = {"id": 60, "run_attempt": 2, "repository": self.repo, "head_sha": self.sha,
                         "pull_requests": [self.linked], "name": "private workflow",
                         "created_at": stamp("10:00"), "updated_at": stamp("10:59")}
        self.runs[self.sha] = [self.workflow]
        self.first = {"id": 101, "run_id": 60, "run_attempt": 1, "head_sha": self.sha,
                      "name": "private job", "status": "completed", "conclusion": "failure",
                      "created_at": stamp("10:00"), "started_at": stamp("10:08"),
                      "completed_at": stamp("10:10")}
        self.retry = dict(self.first, id=102, run_attempt=2, created_at=stamp("10:11"),
                          started_at=stamp("10:11"), completed_at=stamp("10:14"), conclusion="success")
        self.jobs(60, 1, self.first)
        self.jobs(60, 2, self.retry)

    def jobs(self, run, attempt, *jobs):
        self.rest[f"actions/runs/{run}/attempts/{attempt}/jobs"] = {"jobs": jobs, "total_count": len(jobs)}


class AttemptTest(ConcurrentFixture):
    def test_each_attempt_uses_its_own_job_times_and_overlaps(self):
        other = dict(self.first, id=103, created_at=stamp("10:07"), completed_at=stamp("10:09"))
        self.jobs(60, 1, self.first, other)
        report = self.report()
        self.assertLess(report.index("## Stages"), report.index("## CI attempts"))
        self.assertIn("3 hours", self.row(report, "Delivery"))
        queue = self.row(report, "Queue run 60 / attempt 1 / job 101")
        self.assertIn("8 min | Yes", queue)
        self.assertIn("job #101 created_at", queue)
        self.assertIn("job #101 started_at", queue)
        self.assertIn(self.sha, queue)
        self.assertIn("2 min | Yes", self.row(report, "Execution run 60 / attempt 1 / job 101"))
        self.assertIn("1 min | Yes", self.row(report, "Execution run 60 / attempt 1 / job 103"))
        self.assertIn("0 s | No", self.row(report, "Queue run 60 / attempt 2 / job 102"))
        self.assertIn("3 min", self.row(report, "Execution run 60 / attempt 2 / job 102"))
        self.assertNotIn("private", report)
        self.assertEqual(sum("pulls/7/commits?" in c.args[0][-1] for c in self.run.call_args_list), 1)

    def test_shared_revision_or_branch_is_not_a_link(self):
        self.runs[self.sha].extend([dict(self.workflow, id=61, head_branch="topic", pull_requests=[]),
                                    dict(self.workflow, id=62, pull_requests=[dict(self.linked, number=8, id=201)])])
        report = self.report()
        self.assertNotIn("run 61", report)
        self.assertNotIn("run 62", report)
        self.assertIn("job 101", report)
        for changes in ({"repository": {"id": 11}}, {"head_sha": self.shas[-1]},
                        {"pull_requests": [dict(self.linked, id=201)]},
                        {"pull_requests": [dict(self.linked, head={"sha": self.shas[-1]})]}):
            self.runs[self.sha] = [dict(self.workflow, **changes)]
            with self.subTest(changes=changes):
                report = self.report().split("## CI attempts")[1]
                self.assertNotIn("job 101", report)
                self.assertIn("ambiguous", report)

    def test_held_skipped_and_pending_are_not_zero_execution(self):
        self.runs[self.sha].append(dict(self.workflow, id=63, run_attempt=1, conclusion="action_required"))
        self.jobs(63, 1)
        self.first.update(conclusion="skipped", started_at=stamp("10:00"), completed_at=stamp("10:00"))
        self.retry.update(conclusion=None, status="queued", completed_at=None)
        report = self.report()
        self.assertIn("unavailable", self.row(report, "CI run 63 / attempt 1"))
        self.assertIn("incomplete", self.row(report, "Execution run 60 / attempt 1 / job 101"))
        self.assertIn("incomplete", self.row(report, "Queue run 60 / attempt 2 / job 102"))
        self.assertNotIn("0 s", report.split("## CI attempts")[1])

    def test_bad_or_missing_retry_does_not_erase_first_attempt(self):
        for wrong in ({"run_id": 63}, {"run_attempt": 1}, {"head_sha": self.shas[-1]}):
            self.jobs(60, 2, dict(self.retry, **wrong))
            report = self.report()
            self.assertIn("ambiguous", self.row(report, "CI run 60 / attempt 2"))
            self.assertNotIn("job 102", report)
            self.assertIn("8 min", self.row(report, "Queue run 60 / attempt 1 / job 101"))
        self.rest["actions/runs/60/attempts/2/jobs"] = {"total_count": 1, "jobs": []}
        self.assertIn("unavailable", self.row(self.report(), "CI run 60 / attempt 2"))

    def test_independent_runs_survive_a_conflicting_link_and_partial_job(self):
        self.runs[self.sha].append(dict(self.workflow, id=61, repository={"id": 11}))
        self.retry.update(status="in_progress", conclusion=None, completed_at=None)
        report = self.report()
        self.assertIn("ambiguous", self.row(report, "CI run 61"))
        self.assertIn("8 min", self.row(report, "Queue run 60 / attempt 1 / job 101"))
        self.assertIn("incomplete", self.row(report, "Execution run 60 / attempt 2 / job 102"))
        self.assertLess(report.index("Queue run 60 / attempt 2"), report.index("Execution run 60 / attempt 2"))

    def test_conflicting_job_does_not_hide_valid_sibling_or_retry(self):
        other = dict(self.first, id=103)
        for conflict in (dict(other, started_at=stamp("10:01")), dict(other, run_id=61),
                         dict(other, run_attempt=2), dict(other, head_sha=self.shas[-1])):
            with self.subTest(conflict=conflict):
                self.jobs(60, 1, other, self.first, conflict, other, dict(self.first))
                report = self.report()
                self.assertIn("ambiguous", self.row(report, "CI run 60 / attempt 1"))
                self.assertNotIn("job 103", report)
                self.assertIn("8 min", self.row(report, "Queue run 60 / attempt 1 / job 101"))
                self.assertIn("2 min", self.row(report, "Execution run 60 / attempt 1 / job 101"))
                self.assertIn("3 min", self.row(report, "Execution run 60 / attempt 2 / job 102"))

    def test_conflicting_job_copies_are_not_measured(self):
        self.jobs(60, 1, self.first, dict(self.first, started_at=stamp("10:01")))
        report = self.report()
        self.assertIn("ambiguous", self.row(report, "CI run 60 / attempt 1"))
        self.assertNotIn("job 101", report)


class SessionTest(ConcurrentFixture):
    def setUp(self):
        super().setUp()
        self.task_id = "12345678-abcd-4abc-9111-123456789012"
        self.session_id = "22345678-abcd-4abc-9111-123456789012"
        self.artifact = {"provider": "github", "type": "pull", "data": {"id": 200, "global_id": "PR_200"}}
        self.task = {"id": self.task_id, "repository": {"id": 10}, "artifacts": [self.artifact],
                     "name": "private task", "session_count": 1, "state": "completed",
                     "created_at": stamp("09:25"), "updated_at": stamp("10:20")}
        self.session = {"id": self.session_id, "repository": {"id": 10}, "task_id": self.task_id,
                        "state": "completed", "created_at": stamp("10:05"), "completed_at": stamp("10:12"),
                        "prompt": "private prompt", "error": {"message": "private error"}}
        self.tasks["false"].append(self.task)
        self.detail = dict(self.task, sessions=[self.session])
        self.path = f"agents/repos/org/project/tasks/{self.task_id}"
        self.rest[self.path] = self.detail

    def test_session_overlaps_attempts_without_changing_delivery(self):
        self.pushes.clear()
        report = self.report()
        self.assertLess(report.index("## CI attempts"), report.index("## Agent sessions"))
        self.assertIn("3 hours", self.row(report, "Delivery"))
        self.assertIn("8 min | Yes", self.row(report, "Queue run 60 / attempt 1 / job 101"))
        self.assertIn("2 min | Yes", self.row(report, "Execution run 60 / attempt 1 / job 101"))
        row = self.row(report, f"Session {self.session_id} / task {self.task_id}")
        self.assertIn("7 min | Yes", row)
        self.assertIn("10:05:00Z", row)
        self.assertIn("10:12:00Z", row)
        self.assertNotIn("private", report)
        reads = [c.args[0][-1] for c in self.run.call_args_list if c.args[0][-1].startswith("agents/")]
        self.assertEqual([path for path in reads if "?" not in path], [self.path])

    def test_nonterminal_session_with_completion_is_ambiguous_only_for_that_session(self):
        other = dict(self.session, id="32345678-abcd-4abc-9111-123456789012",
                     created_at=stamp("10:12"), completed_at=stamp("10:15"))
        self.task["session_count"] = self.detail["session_count"] = 2
        self.detail["sessions"].append(other)
        for state in ("in_progress", "queued", "pending", "running"):
            with self.subTest(state=state):
                self.session["state"] = state
                report = self.report()
                row = self.row(report, f"Session {self.session_id} / task {self.task_id}")
                self.assertIn("ambiguous", row)
                self.assertIn("nonterminal_state", row)
                self.assertIn("10:05:00Z", row)
                self.assertNotIn("7 min", row)
                self.assertIn("3 min", self.row(report, f"Session {other['id']} / task {self.task_id}"))
                self.assertIn("8 min", self.row(report, "Queue run 60 / attempt 1 / job 101"))
                self.assertIn("3 hours", self.row(report, "Delivery"))
                self.assertNotIn("private", report)

    def test_session_timestamps_do_not_require_a_success_state(self):
        self.session.pop("state")
        label = f"Session {self.session_id} / task {self.task_id}"
        self.assertIn("7 min", self.row(self.report(), label))
        self.session["state"] = "failed"
        self.assertIn("7 min", self.row(self.report(), label))
        self.session["completed_at"] = None
        self.assertIn("incomplete", self.row(self.report(), label))

    def test_archived_and_node_only_artifact_and_missing_completion(self):
        self.tasks["true"].append(self.tasks["false"].pop())
        self.artifact["data"] = {"global_id": "PR_200"}
        self.session.pop("completed_at")
        self.session.update(state="in_progress", updated_at=stamp("10:12"))
        row = self.row(self.report(), f"Session {self.session_id} / task {self.task_id}")
        self.assertIn("incomplete", row)
        self.assertIn("10:05:00Z", row)
        self.assertNotIn("7 min", row)

    def test_never_fetch_details_for_branch_only_or_conflicting_artifacts(self):
        branch = {"provider": "github", "type": "branch", "data": {"head_ref": "topic", "base_ref": "main"}}
        for changes in ({"artifacts": [branch]}, {"artifacts": [dict(self.artifact, data={"id": 7})]},
                        {"artifacts": [dict(self.artifact, data={"id": 200, "global_id": "PR_201"})]},
                        {"repository": {"id": 11}}, {"id": "../private"}, {"id": "private"}):
            with self.subTest(changes=changes):
                self.tasks["false"] = [dict(self.task, **changes)]
                report = self.report().split("## Agent sessions")[1]
                self.assertNotIn(self.session_id, report)
                self.assertNotIn("private", report)
                self.assertNotIn("7 min", report)
        self.assertFalse(any("/tasks/" in c.args[0][-1] for c in self.run.call_args_list))

    def test_denied_truncated_or_mismatched_details_are_not_durations(self):
        for detail in ({"message": "private denial"}, dict(self.detail, session_count=2),
                       dict(self.detail, artifacts=[]), dict(self.detail, repository={"id": 11}),
                       dict(self.detail, sessions=[dict(self.session, task_id="other")]),
                       dict(self.detail, sessions=[dict(self.session, repository={"id": 11})])):
            with self.subTest(fields=list(detail)):
                self.rest[self.path] = detail
                report = self.report()
                self.assertIn("3 hours", self.row(report, "Delivery"))
                section = report.split("## Agent sessions")[1]
                self.assertRegex(section, "ambiguous|unavailable")
                self.assertNotIn("7 min", section)
                self.assertNotIn("private", report)

    def test_foreign_session_keeps_verified_sibling_without_disclosing_foreign_details(self):
        other = "32345678-abcd-4abc-9111-123456789012"
        self.task["session_count"] = self.detail["session_count"] = 2
        for changes in ({"repository": {"id": 11}}, {"task_id": "private task"}):
            with self.subTest(changes=changes):
                foreign = dict(self.session, id=other, created_at=stamp("10:09"), **changes)
                self.detail["sessions"] = [foreign, self.session]
                report = self.report()
                section = report.split("## Agent sessions")[1]
                self.assertIn("7 min", self.row(section, f"Session {self.session_id} / task {self.task_id}"))
                self.assertIn("ambiguous", self.row(section, f"Task {self.task_id}"))
                self.assertNotIn(other, report)
                self.assertNotIn("10:09:00Z", section)
                self.assertNotIn("private", report)
                self.assertIn("3 hours", self.row(report, "Delivery"))

    def test_foreign_copy_cannot_satisfy_distinct_session_count(self):
        self.task["session_count"] = self.detail["session_count"] = 2
        self.detail["sessions"].append(dict(self.session, repository={"id": 11}))
        section = self.report().split("## Agent sessions")[1]
        self.assertIn("ambiguous", section)
        self.assertNotIn(self.session_id, section)

    def test_distinct_sessions_and_conflicting_copies(self):
        other = dict(self.session, id="32345678-abcd-4abc-9111-123456789012",
                     created_at=stamp("10:12"), completed_at=stamp("10:12"))
        self.task["session_count"] = self.detail["session_count"] = 2
        self.detail["sessions"].append(other)
        section = self.report().split("## Agent sessions")[1]
        self.assertIn("7 min", section)
        self.assertIn("0 s | No", section)
        other["id"] = self.session_id
        section = self.report().split("## Agent sessions")[1]
        self.assertIn("ambiguous", section)
        self.assertNotIn("7 min", section)

    def test_same_session_claimed_by_different_tasks_is_ambiguous(self):
        other = "42345678-abcd-4abc-9111-123456789012"
        self.tasks["true"].append(dict(self.task, id=other))
        self.rest[f"agents/repos/org/project/tasks/{other}"] = dict(
            self.detail, id=other, sessions=[dict(self.session, task_id=other)])
        section = self.report().split("## Agent sessions")[1]
        self.assertIn("ambiguous", section)
        self.assertNotIn("7 min", section)

    def test_unavailable_archive_keeps_independent_active_sessions(self):
        def request(args, **options):
            if "is_archived=true" in args[-1]:
                raise subprocess.CalledProcessError(1, args, stderr=b"private error")
            return self.request(args, **options)

        self.run.side_effect = request
        section = self.report().split("## Agent sessions")[1]
        self.assertIn("7 min", section)
        self.assertIn("unavailable", self.row(section, "Archived tasks"))
        self.assertNotIn("private", section)

    def test_agent_task_paging_checks_archive_count_and_progress(self):
        self.tasks["false"].clear()
        self.tasks["true"].extend(dict(self.task, id=f"52345678-abcd-4abc-9111-{i:012}", artifacts=[])
                                  for i in range(100))
        self.tasks["true"].append(self.task)

        def request(args, **options):
            if "is_archived=true" in args[-1]:
                page = int(parse_qs(urlsplit(args[-1]).query)["page"][0])
                result = {"tasks": self.tasks["true"][(page - 1) * 100:page * 100],
                          "total_active_count": 0, "total_archived_count": 101}
                return subprocess.CompletedProcess(args, 0, json.dumps(result).encode())
            return self.request(args, **options)

        self.run.side_effect = request
        self.assertIn("7 min", self.report().split("## Agent sessions")[1])


class CoverageTest(ConcurrentFixture):
    def invoke(self, args, expected):
        output, errors = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(errors), patch("builtins.open") as local:
            try:
                code = duration.main(args)
            except SystemExit as exit_status:
                code = exit_status.code
        local.assert_not_called()
        self.assertEqual(code, expected)
        self.assertNotIn("private", output.getvalue() + errors.getvalue())
        for call in self.run.call_args_list:
            command = call.args[0]
            self.assertEqual(command[:5], ["gh", "api", "--hostname", "github.com", "--method"])
            self.assertFalse(call.kwargs.get("shell"))
            if command[5] == "GET":
                self.assertRegex(command[6], r"^(agents/)?repos/org/project/")
            else:
                self.assertEqual(command[5:], ["POST", "graphql", "--input", "-"])
                self.assertIn(json.loads(call.kwargs["input"])["query"], [q.value for q in github.Query])
        if expected:
            self.assertEqual(output.getvalue(), "")
            self.assertTrue(errors.getvalue())
        else:
            self.assertEqual(errors.getvalue(), "")
        return output.getvalue()

    def test_safe_usage_and_client_failure(self):
        self.invoke(self.args + ["--private"], 2)
        self.run.assert_not_called()
        for failure in (FileNotFoundError("private"), subprocess.TimeoutExpired("private", 20),
                        subprocess.CalledProcessError(1, "gh", stderr=b"private")):
            self.run.side_effect = failure
            self.invoke(self.args, 1)

    def test_missing_commit_page_preserves_verified_head_and_delivery(self):
        self.commits.pop(0)
        self.workflow["head_sha"] = self.linked["head"]["sha"] = self.pr["head"]["sha"]
        self.runs[self.pr["head"]["sha"]] = [self.workflow]
        self.first["head_sha"] = self.retry["head_sha"] = self.pr["head"]["sha"]
        report = self.invoke(self.args, 0)
        self.assertIn("3 hours", self.row(report, "Delivery"))
        self.assertIn("unavailable:", self.row(report, "CI history"))
        self.assertIn("8 min", self.row(report, "Queue run 60 / attempt 1 / job 101"))

    def test_unlinked_targets_show_only_independent_facts(self):
        self.link["number"] = 43
        report = self.invoke(self.args, 0)
        self.assertIn("ambiguous:", report)
        self.assertIn("09:00:00Z", report)
        self.assertIn("12:00:00Z", report)
        self.assertNotIn("3 hours", report)
        self.assertNotIn("push #", report)
        self.assertEqual(self.run.call_count, 3)

    def test_changed_head_discards_dependent_measurements(self):
        def request(args, **options):
            if args[-1].startswith("agents/"):
                self.pr["head"]["sha"] = "1" * 40
            return self.request(args, **options)

        self.run.side_effect = request
        report = self.invoke(self.args, 0)
        self.assertIn("ambiguous:", report)
        self.assertIn("09:00:00Z", report)
        self.assertNotIn("3 hours", report)
        self.assertNotIn("job #", report)

    def test_denied_sessions_rate_limited_history_and_unfinished_job(self):
        def request(args, **options):
            if args[-1].startswith("agents/") or "/events?" in args[-1]:
                raise subprocess.CalledProcessError(1, args, stderr=b"private rate limit")
            return self.request(args, **options)

        self.run.side_effect = request
        self.pr.update(merged=False, merged_at=None, title="private")
        self.retry.update(status="in_progress", completed_at=None)
        self.first["started_at"] = stamp("09:59")
        report = self.invoke(self.args, 0)
        self.assertIn("incomplete:", self.row(report, "Delivery"))
        self.assertIn("unavailable:", self.row(report, "Active tasks"))
        self.assertIn("unavailable:", self.row(report, "Specification"))
        self.assertIn("ambiguous:", self.row(report, "Queue run 60 / attempt 1 / job 101"))
        self.assertIn("0 s |", self.row(report, "Queue run 60 / attempt 2 / job 102"))
        execution = self.row(report, "Execution run 60 / attempt 2 / job 102")
        self.assertIn("incomplete:", execution)
        self.assertIn("10:11:00Z", execution)

    def test_failed_artifact_read_stops_source_not_other_sections(self):
        original = self.query
        reads = []

        def query(operation, variables):
            if operation == github.Query.ARTIFACTS.value:
                reads.append(variables["spec"])
                if len(reads) >= 4:
                    return {"errors": [{"message": "private rate limit"}]}
            return original(operation, variables)

        self.query = query
        report = self.invoke(self.args, 0)
        self.assertEqual(len(reads), 4)
        self.assertIn("12 min", self.row(report, "Specification"))
        self.assertIn("09:40:00Z", self.row(report, "Implementation"))
        self.assertIn("unavailable:", self.row(report, "Implementation"))
        self.assertIn("8 min", self.row(report, "Queue run 60 / attempt 1 / job 101"))


class TransportTest(GitHubTestCase):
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

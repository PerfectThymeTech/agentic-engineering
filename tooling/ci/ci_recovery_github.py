"""Bounded GitHub observations for CI recovery. The caller supplies the trusted sweep and transport."""

from __future__ import annotations

import json
import re
import subprocess
import time
from collections.abc import Callable, Iterator
from functools import cache
from types import ModuleType
from urllib.parse import quote

import auto_continue
import ci_recovery as recovery
import notify
from ci_recovery import Ineligible

FEATURE_QUERY = """query($owner:String!, $name:String!, $pr:Int!, $gates:String!, $tasks:String!, $questions:String!) {
  repository(owner:$owner, name:$name) {
    pullRequest(number:$pr) { headRefOid closingIssuesReferences(first:2) {
      totalCount nodes { number repository { nameWithOwner } } } }
    gates:object(expression:$gates) { ... on Blob { text isTruncated } }
    tasks:object(expression:$tasks) { ... on Blob { text isTruncated } }
    questions:object(expression:$questions) { ... on Blob { text isTruncated } }
  }
}"""


def _rows(items: object) -> list[dict]:
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise Ineligible("Incomplete GitHub evidence")
    return items


class GitHub:
    def __init__(self, repo: str, gh: Callable[..., str], sweep: ModuleType, *,
                 blocked_users: str = "", timeout: float = 120):
        self.repo = repo
        self.gh = gh
        self.sweep = sweep
        self.blocked = {name.lower().removesuffix("[bot]") for name in re.split(r"[\s,]+", blocked_users)}
        self.deadline = time.monotonic() + timeout

    def request(self, args: list[str]):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise Ineligible("Recovery observation deadline reached")
        try:
            return json.loads(self.gh(["api", *args], timeout=min(20, remaining)))
        except (subprocess.SubprocessError, OSError, ValueError, RecursionError):
            raise Ineligible("GitHub evidence unavailable") from None

    def pages(self, path: str, key: str = "") -> list[dict]:
        separator = "&" if "?" in path else "?"
        pages = self.request(["--paginate", "--slurp", f"repos/{self.repo}/{path}{separator}per_page=100"])
        if not isinstance(pages, list) or not pages:
            raise Ineligible("Missing GitHub pages")
        if not key:
            return [item for page in pages for item in _rows(page)]
        items = [item for page in _rows(pages) for item in _rows(page.get(key))]
        if any(page.get("total_count") != len(items) for page in pages):
            raise Ineligible("Incomplete or changing GitHub result")
        return items

    def graphql(self, query: str, **variables) -> dict:
        args = ["graphql", "-f", f"query={query}"]
        for key, value in variables.items():
            args.extend(["-F" if isinstance(value, int) else "-f", f"{key}={value}"])
        result = self.request(args)
        if not isinstance(result, dict) or result.get("errors") or not isinstance(result.get("data"), dict):
            raise Ineligible("Incomplete GraphQL response")
        return result["data"]

    def connection(self, load: Callable[..., dict]) -> Iterator[dict]:
        cursor = {}
        seen = set()
        while True:
            result = load(**cursor)
            yield from _rows(result["nodes"])
            info = result["pageInfo"]
            if info["hasNextPage"] is False:
                return
            after = info["endCursor"]
            if info["hasNextPage"] is not True or not after or after in seen:
                raise Ineligible("Incomplete GitHub pagination")
            seen.add(after)
            cursor = {"after": after}

    def threads(self, number: int) -> list[dict]:
        owner, name = self.repo.split("/")

        def page(**cursor):
            data = self.graphql(self.sweep.THREADS_QUERY, owner=owner, name=name, pr=number, **cursor)
            return data["repository"]["pullRequest"]["reviewThreads"]

        threads = []
        for thread in self.connection(page):
            def replies(**cursor):
                if not cursor:
                    return thread["comments"]
                return self.graphql(self.sweep.COMMENTS_QUERY, id=thread["id"], **cursor)["node"]["comments"]

            threads.append(dict(thread, comments=list(self.connection(replies))))
        return threads

    def feature(self, pr: dict) -> tuple[str, int, str]:
        number, head = pr["number"], pr["head"]["sha"]
        feature = recovery.feature_directory(self.pages(f"pulls/{number}/files"), pr["changed_files"])
        refs = {key: f"{head}:specs/{feature}/{key}.md" for key in ("gates", "tasks", "questions")}
        owner, name = self.repo.split("/")
        data = self.graphql(FEATURE_QUERY, owner=owner, name=name, pr=number, **refs)["repository"]
        current = data["pullRequest"]
        links = current["closingIssuesReferences"]
        if (current["headRefOid"] != head or links["totalCount"] != 1 or len(links["nodes"]) != 1
                or links["nodes"][0]["repository"]["nameWithOwner"] != self.repo):
            raise Ineligible("Changed head or ambiguous issue")
        issue = links["nodes"][0]["number"]
        for field in refs:
            blob = data[field]
            if field == "questions" and blob is None:
                continue
            if blob["isTruncated"] is not False or not isinstance(blob["text"], str):
                raise Ineligible("Incomplete feature artifacts")
        approver = recovery.approved_feature(feature, issue, pr["body"], data["gates"]["text"],
                                             data["tasks"]["text"], (data["questions"] or {}).get("text"))
        return feature, issue, approver

    def snapshot(self, number: int) -> recovery.Snapshot:
        """Read afresh on every invocation, including permissions and pending work."""
        @cache
        def can_write(login: str) -> bool:
            if not re.fullmatch(r"[a-zA-Z0-9-]+", login) or login.lower() in self.blocked:
                return False
            access = self.request([f"repos/{self.repo}/collaborators/{login}/permission"])
            return access["permission"] in auto_continue.WRITE_ROLES

        try:
            pr = self.request([f"repos/{self.repo}/pulls/{number}"])
            recovery.check_pr(self.repo, number, pr)
            feature, issue, approver = self.feature(pr)
            if not can_write(approver):
                raise Ineligible("Cannot verify implementation approver")
            head, base = pr["head"], pr["base"]
            branch = quote(head["ref"], safe="")
            runs = self.pages(f"actions/runs?event=dynamic&branch={branch}", "workflow_runs")
            unique = False
            if any(not run.get("pull_requests") and run.get("path") == auto_continue.AGENT_PATH for run in runs):
                prs = self.pages(f"pulls?state=all&head={self.repo.split('/')[0]}:{branch}")
                unique = [item["number"] for item in prs] == [number]
            comments = self.pages(f"issues/{number}/comments")
            agent = recovery.implementing_agent(pr, runs, comments, unique)
            timeline = self.pages(f"issues/{number}/timeline")
            if (notify.copilot_working(timeline) or self.sweep.review_pending(timeline)
                    or any(r["login"] in self.sweep.COPILOT_REVIEWERS for r in pr["requested_reviewers"])):
                raise Ineligible("Pending Copilot work or review")
            threads = self.threads(number)
            if self.sweep.review_thread_counts(threads, can_write, self.sweep.lock_times(timeline))[0]:
                raise Ineligible("Unresolved review or pending triage decision")
            path = f"actions/workflows/{self.sweep.TRIAGE_WORKFLOW}/runs"
            triage = self.pages(f"{path}?created=%3E%3D{quote(pr['created_at'])}", "workflow_runs")
            for run in triage:
                if run.get("status") == "completed":
                    continue
                match = self.sweep.RUN_TITLE.search(run.get("display_title") or "")
                if (not match or int(match[1]) == number
                        or any(p["number"] == number for p in run.get("pull_requests", []))):
                    raise Ineligible("Queued, active or ambiguous review triage")
            return recovery.Snapshot(head["repo"]["id"], number, head["ref"], head["sha"], base["sha"],
                                     base["ref"], issue, feature, agent, approver)
        except (KeyError, TypeError, AttributeError, IndexError):
            raise Ineligible("Malformed GitHub evidence") from None

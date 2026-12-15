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


EDIT_QUERY = """query($id:ID!, $after:String) {
  node(id:$id) { ... on IssueComment {
    fullDatabaseId body author { login __typename } includesCreatedEdit
    userContentEdits(first:100, after:$after) { totalCount pageInfo { hasNextPage endCursor }
      nodes { id deletedAt editedAt editor { login __typename } } }
  } }
}"""


def _actions_bot(actor: dict) -> bool:
    return (actor.get("login") == "github-actions[bot]" and actor.get("type") == "Bot"
            or actor.get("login") == "github-actions" and actor.get("__typename") == "Bot")


class RecoveryStore:
    """Use only under the repository's serialized per-PR recovery job."""

    def __init__(self, api: GitHub, snapshot: recovery.Snapshot, key: bytes, current: Callable[[], bool]):
        if not key:
            raise Ineligible("Missing recovery signing key")
        self.api = api
        self.snapshot = snapshot
        self.key = key
        self.current = current
        self.issue = f"issues/{snapshot.number}"

    def _recheck(self) -> None:
        if self.api.snapshot(self.snapshot.number) != self.snapshot or not self.current():
            raise Ineligible("PR ownership, settings or CI evidence changed")

    def _edit_count(self, comment: dict) -> int:
        metadata = None

        def load(**cursor):
            nonlocal metadata
            node = self.api.graphql(EDIT_QUERY, id=comment["node_id"], **cursor)["node"]
            history = node["userContentEdits"]
            page = (history["totalCount"], node["includesCreatedEdit"])
            if (str(node["fullDatabaseId"]) != str(comment["id"]) or node["body"] != comment["body"]
                    or not _actions_bot(node["author"]) or type(page[1]) is not bool
                    or metadata is not None and metadata != page):
                raise Ineligible("Recovery comment changed during inspection")
            metadata = page
            return history

        edits = list(self.api.connection(load))
        if (metadata is None or metadata[0] != len(edits) or len({e["id"] for e in edits}) != len(edits)
                or any(e["deletedAt"] is not None or not _actions_bot(e["editor"]) for e in edits)):
            raise Ineligible("Incomplete or untrusted recovery edit history")
        times = [e["editedAt"] for e in edits]
        if not all(times) or times != sorted(times, reverse=True):
            raise Ineligible("Out-of-order recovery edit history")
        return len(edits) - int(metadata[1])

    def _observe(self) -> tuple[bool, dict | None, int]:
        try:
            pr = self.api.request([f"repos/{self.api.repo}/pulls/{self.snapshot.number}"])
            if (pr["number"] != self.snapshot.number or pr["state"] != "open" or pr["draft"] is not False
                    or pr["head"]["repo"]["id"] != self.snapshot.repo_id or pr["head"]["ref"] != self.snapshot.branch
                    or pr["head"]["sha"] != self.snapshot.head):
                raise Ineligible("Recovery PR identity changed")
            tracked = any(label["name"] == recovery.TRACKED for label in _rows(pr["labels"]))
            events = [e for e in self.api.pages(f"{self.issue}/timeline")
                      if e["event"] in ("labeled", "unlabeled") and e["label"]["name"] == recovery.TRACKED]
            if (tracked != bool(events) or events and (len(events) != 1 or events[0]["event"] != "labeled"
                                                       or not _actions_bot(events[0]["actor"]))):
                raise Ineligible("Recovery tracking label or history changed")
            comments = [c for c in self.api.pages(f"{self.issue}/comments")
                        if _actions_bot(c["user"]) and recovery.STATE_MARKER in c["body"]]
            if len(comments) > 1 or (comments and not tracked):
                raise Ineligible("Ambiguous recovery comment ownership")
            if not comments:
                return tracked, None, 0
            return tracked, comments[0], self._edit_count(comments[0])
        except (KeyError, TypeError, AttributeError, IndexError):
            raise Ineligible("Malformed recovery comment history") from None

    def _read(self, comment: dict | None, edits: int) -> recovery.State:
        if not comment:
            raise Ineligible("Recovery status disappeared; do not reset the budget")
        return recovery.read_state(comment["body"], self.key, self.snapshot.repo_id, self.snapshot.number,
                                   comment["id"], edits)

    def _write(self, method: str, path: str, field: str):
        return self.api.request(["--method", method, f"repos/{self.api.repo}/{path}", "-f", field])

    def open(self) -> recovery.State:
        tracked, comment, edits = self._observe()
        if tracked:
            return self._read(comment, edits)
        self._recheck()
        self._write("POST", f"{self.issue}/labels", f"labels[]={recovery.TRACKED}")
        if self._observe() != (True, None, 0):
            raise Ineligible("Could not confirm exclusive recovery initialization")
        # The returned comment ID is needed to sign the first record. A crash here must not reset it.
        placeholder = f"CI recovery: initializing\n\n{recovery.STATE_MARKER}pending -->"
        self._recheck()
        created = self._write("POST", f"{self.issue}/comments", f"body={placeholder}")
        _, comment, edits = self._observe()
        if (not comment or not isinstance(created, dict) or created.get("id") != comment["id"]
                or edits != 0 or comment["body"] != placeholder):
            raise Ineligible("Could not verify new recovery comment")
        initial = recovery.State(self.snapshot.repo_id, self.snapshot.number, comment["id"], 1)
        self._recheck()
        return self._persist(initial, "CI recovery: tracking")

    def _persist(self, state: recovery.State, status: str) -> recovery.State:
        body = state.render(status, self.key)
        self._write("PATCH", f"issues/comments/{state.comment_id}", f"body={body}")
        _, comment, edits = self._observe()
        if not comment or self._read(comment, edits) != state or comment["body"] != body:
            raise Ineligible("Could not verify persisted recovery state")
        return state

    def _compare(self, expected: recovery.State) -> None:
        _, comment, edits = self._observe()
        if self._read(comment, edits) != expected:
            raise Ineligible("Recovery state changed; discard this decision")

    def reserve(self, expected: recovery.State, action: recovery.Action, settings: recovery.Settings) -> recovery.State:
        if action.head != self.snapshot.head or action.agent_id != self.snapshot.agent_id:
            raise Ineligible("Reservation no longer matches the observed revision or agent")
        reservation = expected.reserve(action, settings)
        self._recheck()
        self._compare(expected)
        pending = self._persist(reservation, f"CI recovery: {action.kind} reserved")
        self._recheck()
        self._compare(pending)
        return pending

    def confirm(self, pending: recovery.State, receipt: int) -> recovery.State:
        # A successful request can itself make the PR busy. Verify identity and history, not idleness.
        self._compare(pending)
        return self._persist(pending.confirm(receipt), "CI recovery: request accepted; verification pending")

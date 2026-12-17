"""Read-only GitHub evidence for the SDLC report."""

import json
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum
from urllib.parse import urlencode

from tooling.ci.triage_sweep import COPILOT_REVIEWERS, GH_AW_FOOTER, is_triage_reply

MAX_PAGES = 100
PAGE_SIZE = 100


class Unavailable(Exception):
    """A source could not be read reliably. Messages must be safe to display."""


class Ambiguous(Exception):
    """The records cannot be attributed to one stable change."""


class Query(Enum):
    QUEUE = """query($owner:String!, $name:String!, $pr:Int!, $after:String) {
      repository(owner:$owner, name:$name) {
        pullRequest(number:$pr) {
          id headRefOid
          timelineItems(first:100, after:$after) {
            totalCount pageInfo { hasNextPage endCursor }
            nodes {
              __typename
              ... on AddedToMergeQueueEvent { id createdAt }
              ... on RemovedFromMergeQueueEvent { id createdAt }
            }
          }
        }
      }
    }"""
    ARTIFACTS = """query($owner:String!, $name:String!, $spec:String!, $gates:String!,
                          $tasks:String!, $questions:String!) {
      repository(owner:$owner, name:$name) {
        spec:object(expression:$spec) { oid }
        gates:object(expression:$gates) { ... on Blob { text isTruncated } }
        tasks:object(expression:$tasks) { ... on Blob { text isTruncated } }
        questions:object(expression:$questions) { ... on Blob { text isTruncated } }
      }
    }"""
    CLOSING_ISSUES = """query($owner:String!, $name:String!, $pr:Int!, $after:String) {
      repository(owner:$owner, name:$name) {
        id
        pullRequest(number:$pr) {
          id headRefOid
          closingIssuesReferences(first:100, after:$after) {
            totalCount nodes { id number repository { id nameWithOwner } }
            pageInfo { hasNextPage endCursor }
          }
        }
      }
    }"""


def _request(*args: str, body: bytes = b""):
    try:
        response = subprocess.run(
            ["gh", "api", "--hostname", "github.com", *args],
            input=body, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=20,
        )
        return json.loads(response.stdout)
    except subprocess.TimeoutExpired:
        raise Unavailable("GitHub request timed out") from None
    except (OSError, subprocess.SubprocessError):
        raise Unavailable("GitHub request failed") from None
    except (ValueError, RecursionError):
        raise Unavailable("Invalid GitHub response") from None


def _rest(path: str, params: dict):
    if (not re.fullmatch(r"(?:agents/)?repos/[\w.-]+/[\w.-]+(?:/[\w.-]+)*", path, re.ASCII)
            or any(part in (".", "..") for part in path.split("/"))):
        raise Unavailable("Invalid repository endpoint")
    try:
        query = "?" + urlencode(params) if params else ""
    except UnicodeEncodeError:
        raise Unavailable("Invalid GitHub query parameter") from None
    return _request("--method", "GET", path + query)


def get(path: str, **params) -> dict:
    result = _rest(path, params)
    if not isinstance(result, dict):
        raise Unavailable("Expected a GitHub object")
    return result


def graphql(query: Query, **variables) -> dict:
    if not isinstance(query, Query):
        raise Unavailable("Unknown GitHub query")
    body = json.dumps({"query": query.value, "variables": variables}).encode()
    result = _request("--method", "POST", "graphql", "--input", "-", body=body)
    if not isinstance(result, dict) or result.get("errors") or not isinstance(result.get("data"), dict):
        raise Unavailable("Incomplete GitHub query response")
    return result["data"]


def _rows(items: object) -> list[dict]:
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise Unavailable("Invalid GitHub list")
    return items


def _count(value: object, previous: int | None) -> int:
    if type(value) is not int or value < 0 or (previous is not None and value != previous):
        raise Unavailable("Invalid or changing GitHub count")
    return value


def pages(path: str, *, key: str | None = None, count_key: str = "total_count", **params) -> list[dict]:
    """Read numbered REST pages without following URLs supplied by a response."""
    rows = []
    total = None
    for page in range(1, MAX_PAGES + 1):
        result = _rest(path, {**params, "per_page": PAGE_SIZE, "page": page})
        if key is not None:
            if not isinstance(result, dict):
                raise Unavailable("Missing GitHub page")
            total = _count(result.get(count_key), total)
            result = result.get(key)
        batch = _rows(result)
        if len(batch) > PAGE_SIZE or (batch and rows[-len(batch):] == batch):
            raise Unavailable("Invalid or repeated GitHub page")
        rows.extend(batch)
        if len(rows) == total or (total is None and len(batch) < PAGE_SIZE):
            return rows
        if len(batch) < PAGE_SIZE or (total is not None and len(rows) > total):
            raise Unavailable("Incomplete GitHub list")
    raise Unavailable("GitHub page limit reached")


def connection(load: Callable[[str | None], dict]) -> list[dict]:
    """Read a GraphQL connection, passing each opaque cursor back as a variable."""
    rows = []
    cursor = None
    seen = set()
    total = None
    for _ in range(MAX_PAGES):
        page = load(cursor)
        if not isinstance(page, dict) or not isinstance(page.get("pageInfo"), dict):
            raise Unavailable("Missing GitHub connection page")
        if total is not None or "totalCount" in page:
            total = _count(page.get("totalCount"), total)
        batch = _rows(page.get("nodes"))
        rows.extend(batch)
        info = page["pageInfo"]
        if info.get("hasNextPage") is False:
            if total is not None and len(rows) != total:
                raise Unavailable("Incomplete GitHub connection")
            return rows
        cursor = info.get("endCursor")
        if total is not None and len(rows) >= total:
            raise Unavailable("Inconsistent GitHub connection count")
        if (info.get("hasNextPage") is not True or not batch or not isinstance(cursor, str)
                or not cursor or cursor in seen):
            raise Unavailable("Invalid GitHub pagination")
        seen.add(cursor)
    raise Unavailable("GitHub page limit reached")


@dataclass(frozen=True)
class Issue:
    repo: str
    number: int
    id: int
    node_id: str
    created_at: str | None


@dataclass(frozen=True)
class Pull:
    repo: str
    repo_id: int
    repo_node_id: str
    number: int
    id: int
    node_id: str
    head: str
    changed_files: int
    merged: bool
    merged_at: str | None
    branch: str | None
    commits: int | None
    base: str | None
    merge_sha: str | None
    created_at: str | None


@dataclass(frozen=True)
class Change:
    issue: Issue
    pull: Pull
    feature_dir: str

    @property
    def identity(self) -> tuple:
        return (self.pull.repo_id, self.pull.repo, self.issue.number, self.issue.id,
                self.pull.number, self.pull.id, self.feature_dir)

    @property
    def head(self) -> str:
        return self.pull.head


def _object(value: object) -> dict:
    if not isinstance(value, dict):
        raise Unavailable("Missing GitHub identity")
    return value


def _id(value: object) -> int:
    if type(value) is not int or value <= 0:
        raise Unavailable("Invalid GitHub ID")
    return value


def _node_id(record: dict) -> str:
    value = record.get("node_id")
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_=-]+", value):
        raise Unavailable("Invalid GitHub node ID")
    return value


def read_issue(repo: str, number: int) -> Issue:
    record = get(f"repos/{repo}/issues/{number}")
    if ("pull_request" in record or _id(record.get("number")) != number
            or str(record.get("repository_url")).lower() != f"https://api.github.com/repos/{repo.lower()}"):
        raise Ambiguous("Issue does not match the requested repository and number")
    created = record.get("created_at")
    return Issue(repo.lower(), number, _id(record.get("id")), _node_id(record),
                 created if isinstance(created, str) else None)


def read_pull(repo: str, number: int) -> Pull:
    record = get(f"repos/{repo}/pulls/{number}")
    base = _object(_object(record.get("base")).get("repo"))
    if _id(record.get("number")) != number or str(base.get("full_name")).lower() != repo.lower():
        raise Ambiguous("PR does not match the requested repository and number")
    head = _object(record.get("head")).get("sha")
    merged, merged_at = record.get("merged"), record.get("merged_at")
    if not isinstance(head, str) or not re.fullmatch(r"[0-9a-f]{40}", head):
        raise Unavailable("Invalid PR head")
    if not isinstance(merged, bool) or "merged_at" not in record or (
            merged_at is not None and not isinstance(merged_at, str)):
        raise Unavailable("Invalid PR merge state")
    if merged != (merged_at is not None):
        raise Ambiguous("Conflicting PR merge state")
    source = record["head"]
    branch = source.get("ref")
    if (not isinstance(branch, str) or not branch or not isinstance(source.get("repo"), dict)
            or source["repo"].get("id") != base.get("id")):
        branch = None
    commits = record.get("commits")
    return Pull(repo.lower(), _id(base.get("id")), _node_id(base), number, _id(record.get("id")),
                _node_id(record), head, _count(record.get("changed_files"), None), merged, merged_at,
                branch, commits if type(commits) is int else None, record["base"].get("ref"),
                record.get("merge_commit_sha") if merged else None, record.get("created_at"))


def _feature_dir(pull: Pull, issue: int) -> str:
    files = pages(f"repos/{pull.repo}/pulls/{pull.number}/files")
    paths = {}
    features = set()
    for item in files:
        path = item.get("filename")
        if not isinstance(path, str) or not path or path in paths:
            raise Unavailable("Invalid PR file list")
        paths[path] = item.get("status")
        names = [path]
        if item.get("status") == "renamed" or "previous_filename" in item:
            previous = item.get("previous_filename")
            if not isinstance(previous, str) or not previous:
                raise Unavailable("Missing previous PR filename")
            names.append(previous)
        for name in names:
            if name.startswith(".specify/assessments/"):
                raise Ambiguous("PR includes an assessment")
            if name.startswith("specs/") and name.count("/") >= 2:
                features.add(name.split("/")[1])
    if len(paths) != pull.changed_files:
        raise Unavailable("Incomplete PR file list")
    if len(features) != 1:
        raise Ambiguous("Expected one SDD feature")
    feature = features.pop()
    if (not re.fullmatch(rf"{issue:03d}-[a-z0-9][a-z0-9-]*", feature)
            or paths.get(f"specs/{feature}/gates.md") not in ("added", "modified", "renamed", "changed")):
        raise Ambiguous("Feature ledger does not match the issue")
    return f"specs/{feature}"


def _check_link(issue: Issue, pull: Pull) -> None:
    if issue.repo != pull.repo or issue.number == pull.number:
        raise Ambiguous("Incompatible issue and PR")
    owner, name = pull.repo.split("/")

    def load(cursor):
        data = graphql(Query.CLOSING_ISSUES, owner=owner, name=name, pr=pull.number, after=cursor)
        repo = _object(data.get("repository"))
        current = _object(repo.get("pullRequest"))
        if (repo.get("id") != pull.repo_node_id or current.get("id") != pull.node_id
                or current.get("headRefOid") != pull.head):
            raise Ambiguous("PR identity or head changed")
        page = _object(current.get("closingIssuesReferences"))
        if "totalCount" not in page:
            raise Unavailable("Missing closing issue count")
        return page

    links = connection(load)
    if len(links) != 1:
        raise Ambiguous("Expected one closing issue")
    link = links[0]
    repository = _object(link.get("repository"))
    if (_id(link.get("number")) != issue.number or link.get("id") != issue.node_id
            or repository.get("id") != pull.repo_node_id
            or str(repository.get("nameWithOwner")).lower() != issue.repo):
        raise Ambiguous("Closing issue does not match the target")


def resolve_change(issue: Issue, pull: Pull) -> Change:
    _check_link(issue, pull)
    return Change(issue, pull, _feature_dir(pull, issue.number))


def recheck(change: Change) -> None:
    """Discard dependent measurements if the PR changed during collection."""
    if read_pull(change.pull.repo, change.pull.number) != change.pull:
        raise Ambiguous("PR snapshot changed during collection")
    _check_link(change.issue, change.pull)


@dataclass(frozen=True)
class Revision:
    sha: str
    # None means unreadable; a confirmed absent blob is False or empty text.
    spec: bool | None = None
    gates: str | None = None
    tasks: str | None = None
    questions: str | None = None
    push_id: int | None = None
    published: str | None = None
    gap_before: bool = False
    disputed: bool = False
    # The branch head this push replaced, when the push event is retained.
    before: str | None = None


def _revision(change: Change, sha: str) -> Revision:
    owner, name = change.pull.repo.split("/")
    refs = {key: f"{sha}:{change.feature_dir}/{key}.md" for key in ("spec", "gates", "tasks", "questions")}
    data = _object(graphql(Query.ARTIFACTS, owner=owner, name=name, **refs).get("repository"))

    def text(key):
        if key not in data:
            return None
        if data[key] is None:
            return ""
        blob = data[key]
        if (not isinstance(blob, dict) or blob.get("isTruncated") is not False
                or not isinstance(blob.get("text"), str)):
            return None
        return blob["text"]

    spec = data.get("spec")
    present = None
    if "spec" in data and spec is None:
        present = False
    elif (isinstance(spec, dict) and isinstance(spec.get("oid"), str)
          and re.fullmatch("[0-9a-f]{40}", spec["oid"])):
        present = True
    return Revision(sha, present, text("gates"), text("tasks"), text("questions"))


def _sha(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{40}", value):
        raise Unavailable("Invalid revision")
    return value


def commit_history(pull: Pull) -> tuple[str, list[str]]:
    commits = pages(f"repos/{pull.repo}/pulls/{pull.number}/commits")
    if not commits or len(commits) != pull.commits:
        raise Unavailable("Incomplete branch history")
    parents = _rows(commits[0].get("parents"))
    if not parents:
        raise Unavailable("Missing predecessor")
    base = _sha(parents[0].get("sha"))
    heads = [_sha(commit.get("sha")) for commit in commits]
    if heads[-1] != pull.head or len(set(heads)) != len(heads):
        raise Ambiguous("Inconsistent PR history")
    return base, heads


def revisions(change: Change, base: str, heads: list[str]) -> list[Revision]:
    """Follow branch updates, not commit dates. A batch publishes only its final tree."""
    pull = change.pull
    if not pull.branch:
        raise Unavailable("Missing branch identity")
    pushes = {}
    conflicts = set()
    try:
        events = pages(f"repos/{pull.repo}/events")
    except Unavailable:
        events = []
    for event in events:
        if event.get("type") != "PushEvent":
            continue
        payload = _object(event.get("payload"))
        if (payload.get("ref") != f"refs/heads/{pull.branch}" or payload.get("head") not in heads
                or _id(_object(event.get("repo")).get("id")) != pull.repo_id):
            continue
        identifier = str(event.get("id"))
        if not re.fullmatch("[1-9][0-9]{0,19}", identifier):
            raise Unavailable("Invalid push ID")
        fact = (payload["head"], _sha(payload.get("before")), event.get("created_at"))
        prior = pushes.setdefault(int(identifier), fact)
        if prior != fact:
            conflicts.update((prior[0], fact[0]))
    by_head = {}
    for key, (head, before, date) in pushes.items():
        if head in by_head:
            conflicts.add(head)
        by_head[head] = (before, key, date)
    result = [Revision(base)]
    anchor = base
    undated = []
    for head in heads:
        if head in conflicts:
            result.extend(undated)
            result.append(Revision(head, disputed=True))
            anchor, undated = head, []
            continue
        if head not in by_head:
            # A timestamped request notice can still identify these questions, but an
            # undated snapshot never publishes anything or bridges the surrounding gap.
            verified = not undated and bool(result[-1].push_id or result[-1].disputed)
            undated.append(Revision(head, gap_before=verified))
            continue
        before, key, date = by_head[head]
        missing = before != anchor and not (len(result) == 1 and before == "0" * 40)
        if missing:
            result.extend(undated)
        # Otherwise one push published the batch: its earlier trees were never on the branch.
        result.append(Revision(head, push_id=key, published=date, gap_before=missing, before=before))
        anchor, undated = head, []
    result.extend(undated)
    for index, rev in enumerate(result):
        if rev.disputed:
            continue
        try:
            snapshot = _revision(change, rev.sha)
        except Unavailable:
            # Stop this source, retaining earlier artifacts and all verified pushes.
            break
        result[index] = replace(snapshot, push_id=rev.push_id, published=rev.published,
                                gap_before=rev.gap_before, before=rev.before)
    return result


def comments(change: Change) -> list[dict]:
    return unique(pages(f"repos/{change.pull.repo}/issues/{change.pull.number}/comments"))


class Records(list):
    """Unaffected records; `disputed` keeps every copy of each ID whose copies conflict."""

    def __init__(self, records=(), disputed: dict[int, list[dict]] | None = None):
        super().__init__(records)
        self.disputed = disputed or {}


def unique(records: list[dict], *, strict: bool = False) -> Records:
    copies = {}
    for record in records:
        rows = copies.setdefault(_id(record.get("id")), [])
        if record not in rows:
            rows.append(record)
    disputed = {key: rows for key, rows in copies.items() if len(rows) > 1}
    if disputed and strict:
        raise Ambiguous("Conflicting GitHub records")
    return Records((rows[0] for key, rows in copies.items() if key not in disputed), disputed)


TIMELINE_EVENTS = ("review_requested", "review_request_removed", "review_dismissed",
                   "head_ref_force_pushed", "converted_to_draft", "ready_for_review")


def timeline(change: Change) -> Records:
    # Unrelated events such as `committed` carry a SHA instead of a numeric ID.
    records = unique([r for r in pages(f"repos/{change.pull.repo}/issues/{change.pull.number}/timeline")
                      if r.get("event") in TIMELINE_EVENTS or r.get("id") is not None])
    # Deduplicate first: a copy with another event kind still disputes the record.
    return Records([r for r in records if r.get("event") in TIMELINE_EVENTS],
                   {key: rows for key, rows in records.disputed.items()
                    if any(r.get("event") in TIMELINE_EVENTS for r in rows)})


def reviews(change: Change) -> list[dict]:
    return unique(pages(f"repos/{change.pull.repo}/pulls/{change.pull.number}/reviews"))


def review_comments(change: Change) -> list[dict]:
    return unique(pages(f"repos/{change.pull.repo}/pulls/{change.pull.number}/comments"))


def reviewer(actor: object) -> int | str | None:
    if not isinstance(actor, dict):
        return None
    login = actor.get("login")
    if isinstance(login, str) and login in COPILOT_REVIEWERS:
        return "Copilot"
    key = actor.get("id")
    return key if type(key) is int and key > 0 else None


EXPLAINED = "💬 **Explained**"


def triage_round(record: dict) -> str | None:
    user, body = record.get("user"), record.get("body")
    if not isinstance(user, dict) or not isinstance(body, str) or not isinstance(user.get("login"), str):
        return None
    author = {"login": user["login"], "__typename": user.get("type")}
    # An explain answer carries the footer too, but it makes no disposition.
    if not is_triage_reply({"author": author, "body": body}) or body.lstrip().startswith(EXPLAINED):
        return None
    run = re.search(r"/runs/([1-9][0-9]*)\b", GH_AW_FOOTER.findall(body)[-1])
    attempt = re.search(r'<!--\s*gh-aw-execution:[^>]*"run_attempt"\s*:\s*"?([0-9]+)', body)
    if not run:
        return "unknown"
    return run[1] + (f".{attempt[1]}" if attempt else "")


def queue_events(pull: Pull) -> list[dict]:
    owner, name = pull.repo.split("/")

    def load(cursor):
        data = graphql(Query.QUEUE, owner=owner, name=name, pr=pull.number, after=cursor)
        pr = _object(_object(data.get("repository")).get("pullRequest"))
        if pr.get("id") != pull.node_id or pr.get("headRefOid") != pull.head:
            raise Ambiguous("Queue history belongs to another revision")
        page = _object(pr.get("timelineItems"))
        if "totalCount" not in page:
            raise Unavailable("Missing queue event count")
        return page

    # PR timeline totalCount can include types excluded by an itemTypes filter.
    return [item for item in connection(load) if item.get("__typename") in
            ("AddedToMergeQueueEvent", "RemovedFromMergeQueueEvent")]


def merge_rules(pull: Pull) -> tuple[int, dict[int, list[dict]], set[int]]:
    """Identify applied rules from the merge evaluation, not today's branch settings."""
    if not isinstance(pull.base, str) or not pull.base:
        raise Unavailable("Missing merge ref")
    ref = f"refs/heads/{pull.base}"
    sha = _sha(pull.merge_sha)
    path = f"repos/{pull.repo}/rulesets/rule-suites"
    suites = [s for s in pages(path, ref=ref, time_period="month", evaluate_status="active")
              if s.get("ref") == ref and s.get("after_sha") == sha and s.get("result") == "pass"]
    if not suites:
        raise Unavailable("Missing merge rule suite")
    if len(suites) != 1:
        raise Ambiguous("Multiple merge evaluations")
    key = _id(suites[0].get("id"))
    suite = get(f"{path}/{key}", include_metadata="true")
    if (suite.get("ref") != ref or suite.get("after_sha") != sha or suite.get("result") != "pass"
            or suite.get("repository_id") != pull.repo_id or suite.get("id") != key):
        raise Ambiguous("Mismatched rule suite")
    sources = {}
    approvals = set()
    for rule in _rows(suite.get("rule_evaluations")):
        if rule.get("enforcement") == "evaluate":
            continue
        source = _object(rule.get("rule_source"))
        if (rule.get("enforcement") != "active" or rule.get("result") != "pass"
                or str(source.get("type")).lower() != "ruleset"):
            raise Unavailable("Unsupported protection history")
        sources.setdefault(_id(source.get("id")), []).append(rule)
        if rule.get("rule_type") == "pull_request" and rule.get("metadata"):
            pr = _object(_object(rule["metadata"]).get("pull_request"))
            if pr.get("id") != pull.id or pr.get("number") != pull.number:
                raise Ambiguous("Mismatched PR rule evaluation")
            for review in _rows(pr.get("reviews")):
                if str(review.get("state")).upper() == "APPROVED":
                    approvals.add(_id(review.get("id")))
    if not sources:
        raise Unavailable("No applied ruleset")
    return key, sources, approvals


def rule_history(pull: Pull, key: int) -> list[dict]:
    return pages(f"repos/{pull.repo}/rulesets/{key}/history")


def rules_at(pull: Pull, key: int, version: dict) -> list[dict]:
    number = _id(version.get("version_id"))
    result = get(f"repos/{pull.repo}/rulesets/{key}/history/{number}")
    state = _object(result.get("state"))
    if (result.get("version_id") != number or result.get("updated_at") != version.get("updated_at")
            or state.get("id") != key or state.get("target") != "branch"
            or state.get("enforcement") != "active" or state.get("source_type") != "Repository"
            or str(state.get("source")).lower() != pull.repo):
        raise Ambiguous("Mismatched historical ruleset")
    return _rows(state.get("rules"))


def checks(pull: Pull) -> tuple[list[dict], list[dict]]:
    path = f"repos/{pull.repo}/commits/{pull.head}"
    runs = pages(f"{path}/check-runs", key="check_runs", filter="all")
    return unique(runs, strict=True), unique(pages(f"{path}/statuses"), strict=True)


def workflow_runs(pull: Pull, sha: str) -> list[dict]:
    return unique(pages(f"repos/{pull.repo}/actions/runs", key="workflow_runs", head_sha=sha,
                        exclude_pull_requests="false"), strict=True)


def linked_attempts(pull: Pull, sha: str, run: dict) -> range:
    """The revision narrows the search; only an explicit PR link establishes ownership."""
    refs = _rows(run.get("pull_requests"))
    if not any(ref.get("number") == pull.number or ref.get("id") == pull.id for ref in refs):
        return range(0)
    if (len(refs) != 1 or _id(refs[0].get("number")) != pull.number
            or _id(refs[0].get("id")) != pull.id
            or _id(_object(_object(refs[0].get("base")).get("repo")).get("id")) != pull.repo_id
            or _id(_object(run.get("repository")).get("id")) != pull.repo_id
            or _object(refs[0].get("head")).get("sha") != sha or run.get("head_sha") != sha):
        raise Ambiguous("Conflicting workflow association")
    attempts = _id(run.get("run_attempt"))
    if attempts > 51:
        raise Unavailable("Invalid attempt count")
    return range(1, attempts + 1)


def attempt_jobs(pull: Pull, sha: str, run: int, attempt: int) -> tuple[list[dict], bool]:
    jobs = pages(f"repos/{pull.repo}/actions/runs/{run}/attempts/{attempt}/jobs", key="jobs")
    if not jobs:
        raise Unavailable("No observed jobs")
    indexed = {}
    disputed = set()
    for job in jobs:
        key = _id(job.get("id"))
        prior = indexed.setdefault(key, job)
        if (_id(job.get("run_id")) != run or _id(job.get("run_attempt")) != attempt
                or job.get("head_sha") != sha or prior != job):
            disputed.add(key)
    return [job for key, job in indexed.items() if key not in disputed], bool(disputed)


def agent_tasks(pull: Pull, archived: bool) -> list[dict]:
    return pages(f"agents/repos/{pull.repo}/tasks", key="tasks",
                 count_key="total_archived_count" if archived else "total_active_count",
                 is_archived="true" if archived else "false", sort="created_at")


def _agent_id(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", value, re.I):
        raise Unavailable("Invalid agent identifier")
    return value


def linked_task(pull: Pull, task: dict) -> str | None:
    artifacts = [a for a in _rows(task.get("artifacts", []))
                 if a.get("type") == "pull" and a.get("provider") == "github"]
    links = [_object(a.get("data")) for a in artifacts]
    if not any(data.get("id") == pull.id or data.get("global_id") == pull.node_id for data in links):
        return None
    if len(links) != 1 or _id(_object(task.get("repository")).get("id")) != pull.repo_id:
        raise Ambiguous("Conflicting agent task ownership")
    data = links[0]
    if (("id" in data and _id(data["id"]) != pull.id)
            or ("global_id" in data and data["global_id"] != pull.node_id)):
        raise Ambiguous("Conflicting pull artifact")
    return _agent_id(task.get("id"))


@dataclass(frozen=True)
class Session:
    id: str
    task_id: str
    created_at: str | None
    completed_at: str | None
    nonterminal: bool


def agent_sessions(pull: Pull, task_id: str, summary: dict) -> tuple[list[Session], bool]:
    detail = get(f"agents/repos/{pull.repo}/tasks/{_agent_id(task_id)}")
    if linked_task(pull, detail) != task_id:
        raise Ambiguous("Changed agent task identity")
    expected = _count(summary.get("session_count"), None)
    sessions = _rows(detail.get("sessions"))
    if not sessions or _count(detail.get("session_count"), expected) != len(sessions):
        raise Unavailable("Incomplete agent session list")
    result = {}
    disputed = set()
    for item in sessions:
        key = _agent_id(item.get("id"))
        if item.get("task_id") != task_id or _id(_object(item.get("repository")).get("id")) != pull.repo_id:
            disputed.add(key)
            continue
        state = item.get("state")
        nonterminal = isinstance(state, str) and state.lower() in ("queued", "pending", "in_progress", "running")
        session = Session(key, task_id, item.get("created_at"), item.get("completed_at"), nonterminal)
        if result.setdefault(key, session) != session:
            raise Ambiguous("Conflicting session timestamps")
    if result.keys() & disputed:
        raise Ambiguous("Conflicting session ownership")
    if len(result) + len(disputed) != expected:
        raise Unavailable("Incomplete agent session list")
    return list(result.values()), bool(disputed)

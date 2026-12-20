"""GitHub evidence and guarded transition for cloud SDD draft readiness."""

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from functools import cache
from pathlib import Path
from typing import NoReturn, TextIO
from urllib.parse import quote

import auto_continue
import ci_recovery as recovery
import notify
import readiness
import status_block
import triage_sweep
import validation_evidence as validation
from ci_recovery import Ineligible, Pending, Stop, Unavailable
from ci_recovery_github import TRUSTED_EVENTS, BotCommentStore, GitHub, _actions_bot, _check_run, _id, _rows, _transport

AUTHORITY_QUERY = """query($owner:String!, $name:String!, $pr:Int!) {
  viewer { databaseId }
  repository(owner:$owner, name:$name) {
    databaseId defaultBranchRef { name target { oid } }
    pullRequest(number:$pr) { id headRefOid isDraft state viewerCanUpdate }
  }
}"""


@dataclass(frozen=True)
class Candidate(recovery.Snapshot):
    node_id: str
    author_id: int
    writer_id: int
    agent_attempt: int | None = None


def _writer(api: GitHub, pr: dict) -> int:
    writer = api.relay_actor()
    owner, name = api.repo.split("/")
    result = api.request(["graphql", "-f", f"query={AUTHORITY_QUERY}", "-f", f"owner={owner}",
                          "-f", f"name={name}", "-F", f"pr={pr['number']}"], use_relay=True)
    if result.get("errors") or result["data"]["viewer"]["databaseId"] != writer:
        raise Ineligible("Cannot confirm the acting account", Stop.ACCESS)
    repo = result["data"]["repository"]
    default, current = repo["defaultBranchRef"], repo["pullRequest"]
    base = pr["base"]
    if (repo["databaseId"] != base["repo"]["id"] or default["name"] != base["ref"]
            or default["target"]["oid"] != base["sha"] or current["id"] != pr["node_id"]
            or current["headRefOid"] != pr["head"]["sha"] or current["state"] != "OPEN"
            or current["isDraft"] is not True):
        raise Ineligible("Draft or current default branch does not match")
    if current["viewerCanUpdate"] is not True:
        raise Ineligible("Acting account cannot update this pull request", Stop.ACCESS)
    return writer


class AuthorActivity(Pending):
    """An attributable author session, not generic pending work."""

    def __init__(self, agent: dict):
        super().__init__("Cloud activity is pending", "activity")
        self.agent = agent


def _session(api: GitHub, pr: dict, *, timeline: list[dict] | None = None) -> dict:
    number = pr["number"]
    branch = quote(pr["head"]["ref"], safe="")
    runs = api.pages(f"actions/runs?event=dynamic&branch={branch}", "workflow_runs")
    unique = False
    if any(run.get("path") == auto_continue.AGENT_PATH and not run.get("pull_requests") for run in runs):
        owners = api.pages(f"pulls?state=all&head={api.repo.split('/')[0]}:{branch}")
        unique = [item["number"] for item in owners] == [number]
    trusted = auto_continue.comment_trust(cache(api.can_write))
    comments = api.pages(f"issues/{number}/comments")
    requests = [c for c in comments if "@copilot" in (c.get("body") or "").lower() and trusted(c)]
    if not pr["draft"]:
        # Pending activity alone does not establish that this is a completed cloud feature.
        recovery.implementing_agent(pr, [r for r in runs if r.get("status") == "completed"], [], unique)
    agent = recovery.attributed_agent(pr, runs, requests, unique, observe_running=pr["draft"])
    if timeline is None:
        timeline = api.pages(f"issues/{number}/timeline")
    for event in timeline:
        if event.get("event") == "copilot_work_started" or (event.get("event") or "").startswith("copilot_work_finished"):
            recovery._timestamp(event.get("created_at"))
    path = f"actions/workflows/{api.sweep.TRIAGE_WORKFLOW}/runs"
    for run in api.pages(f"{path}?created=%3E%3D{quote(pr['created_at'])}", "workflow_runs"):
        if run.get("status") != "completed":
            match = api.sweep.RUN_TITLE.search(run.get("display_title") or "")
            if (not match or int(match[1]) == number
                    or any(p["number"] == number for p in run.get("pull_requests", []))):
                raise Pending("Review triage may still be active")
    if agent["status"] != "completed" or notify.copilot_working(timeline):
        raise AuthorActivity(agent)
    return agent


def _draft_labels(pr: dict) -> set[str]:
    labels = {label["name"].casefold() for label in _rows(pr["labels"])}
    if labels.intersection({"sdd:exempt", auto_continue.NEEDS_INPUT_LABEL}):
        raise Ineligible("Draft is exempt or needs human input", Stop.DESIGN)
    if labels.intersection(auto_continue.TRIAGE_BUSY_LABELS):
        raise Pending("Review triage has priority")
    return labels


class UnsupportedAuthor(Ineligible):
    pass


class UnverifiedSession(Ineligible):
    pass


def candidate(api: GitHub, number: int) -> Candidate:
    """Observe the draft afresh, without treating policy, holds or checks as cleared."""
    try:
        pr = api.request([f"repos/{api.repo}/pulls/{_id(number)}"])
        head, base = pr["head"], pr["base"]
        repo_id = _id(base["repo"]["id"])
        if (pr["number"] != number or pr["state"] != "open" or pr["draft"] is not True
                or not isinstance(pr["node_id"], str) or not pr["node_id"]
                or not re.fullmatch(r"copilot/\S+", head["ref"]) or not base["ref"]
                or any(ref["repo"]["full_name"] != api.repo or ref["repo"]["id"] != repo_id
                       or not re.fullmatch(r"[a-f0-9]{40}", ref["sha"]) for ref in (head, base))):
            raise Ineligible("Expected an open same-repository cloud draft")
        _draft_labels(pr)
        author = pr["user"]
        author_id = _id(author["id"])
        if author["login"] in ("Copilot", "copilot-swe-agent[bot]"):
            if author["type"] != "Bot" or author_id != 198982749:
                raise UnsupportedAuthor("Unverified Copilot author")
        elif author["type"] != "User" or not api.can_write(author["login"]):
            raise UnsupportedAuthor("Draft author lacks verified write access", Stop.ACCESS)
        feature, issue, approver, paused = api.feature(pr)
        if paused:
            raise Pending("Implementation has not converged")
        issue_labels = {item["name"] for item in api.pages(f"issues/{_id(issue)}/labels")}
        if "sdd:feature" not in issue_labels or "assess:idea" in issue_labels:
            raise Ineligible("Expected a cloud SDD feature issue")
        if not api.can_write(approver):
            raise Ineligible("Cannot verify implementation approver", Stop.ACCESS)
        try:
            session = _session(api, pr)
        except AuthorActivity:
            raise
        except Pending:
            raise Pending("Cloud activity is pending", "activity") from None
        except Unavailable:
            raise
        except Ineligible:
            raise UnverifiedSession("Cannot verify Copilot involvement") from None
        return Candidate(repo_id, number, head["ref"], head["sha"], base["sha"], base["ref"],
                         issue, feature, session["id"], approver, pr["node_id"], author_id, _writer(api, pr),
                         session.get("run_attempt"))
    except (KeyError, TypeError, AttributeError, IndexError):
        raise Unavailable("Missing or malformed draft evidence") from None


GATES = "SDD gates"
CI_JOBS = {"Project checks", "Harness checks", "Dependency review"}
ACTIONS_APP_ID = 15368
TREE_QUERY = """query($owner:String!, $name:String!, $trusted:String!, $head:String!, $source:String!) {
  repository(owner:$owner, name:$name) {
    trusted:object(expression:$trusted) { ... on Tree { oid } }
    head:object(expression:$head) { ... on Tree { oid } }
    source:object(expression:$source) { ... on Tree { oid } }
  }
}"""


@dataclass(frozen=True)
class Check:
    name: str
    number: int
    head: str
    base: str
    workflow_id: int
    path: str
    source: str
    run_id: int
    attempt: int
    job_id: int


class GateScriptsChanged(Ineligible):
    def __init__(self, names: set[str]):
        super().__init__("Gate scripts differ from the trusted default branch")
        self.scripts = tuple(sorted(names)[:notify.SCRIPT_LIMIT])
        if len(names) > notify.SCRIPT_LIMIT:
            self.scripts += (notify.SCRIPT_OVERFLOW,)


def _gate_files(api: GitHub, oid: str) -> dict[str, tuple[str, str]]:
    tree = api.request([f"repos/{api.repo}/git/trees/{oid}?recursive=1"])
    if tree["sha"] != oid or tree["truncated"] is not False:
        raise Unavailable("Incomplete gate tree")
    modes = {"blob": ("100644", "100755", "120000"), "commit": ("160000",), "tree": ("040000",)}
    files = {}
    seen = set()
    for entry in _rows(tree["tree"]):
        path, mode, sha = entry["path"], entry["mode"], entry["sha"]
        if (not isinstance(path, str) or not path or path in seen or not re.fullmatch(r"[0-9a-f]{40}", sha)
                or mode not in modes.get(entry["type"], ())):
            raise Unavailable("Invalid gate tree entry")
        seen.add(path)
        if entry["type"] != "tree":
            files[path] = (mode, sha)
    return files


def _changed_scripts(api: GitHub, root: str, trusted: str, others: set[str]) -> set[str]:
    # The unequal tree IDs already prove a manual stop. File names are optional evidence.
    try:
        base = _gate_files(api, trusted)
        names = set()
        for oid in others:
            current = _gate_files(api, oid)
            changed = {f"{root}/{path}" for path in base.keys() | current.keys()
                       if base.get(path) != current.get(path)}
            if not changed or not all(map(notify.valid_script_path, changed)):
                return {root + "/"}
            names.update(changed)
        return names
    except notify.REVIEW_READ_ERRORS:
        return {root + "/"}


def _gate_sources(api: GitHub, draft: Candidate, merge: str) -> None:
    # The workflow can load the harness from the merge and the ledger checker from the head.
    owner, name = api.repo.split("/")
    names = set()
    incomplete = None
    for path in notify.GATE_DIRECTORIES:
        try:
            trees = api.graphql(TREE_QUERY, owner=owner, name=name, trusted=f"{draft.base}:{path}",
                                head=f"{draft.head}:{path}", source=f"{merge}:{path}")["repository"]
            trusted, head, source = (trees[key]["oid"] for key in ("trusted", "head", "source"))
            if not all(re.fullmatch(r"[0-9a-f]{40}", oid) for oid in (trusted, head, source)):
                raise Unavailable("Invalid gate tree identity")
        except notify.REVIEW_READ_ERRORS as exc:
            incomplete = exc
            continue
        if others := {head, source} - {trusted}:
            names.update(_changed_scripts(api, path, trusted, others))
    if names:
        raise GateScriptsChanged(names)
    if incomplete is not None:
        raise incomplete


def _latest_run(api: GitHub, draft: Candidate, path: str, workflow_id: int) -> dict:
    runs = api.pages(f"actions/workflows/{workflow_id}/runs?head_sha={draft.head}", "workflow_runs")
    if not runs:
        raise Pending("Missing current draft workflow run")
    if len({_id(run["run_number"]) for run in runs}) != len(runs):
        raise Unavailable("Ambiguous workflow run order")
    run = max(runs, key=lambda item: item["run_number"])
    checked = run
    # A review on the draft also runs SDD gates for the same PR head; identity checks still apply.
    if path == ".github/workflows/sdd-gates.yml" and run["event"] == "pull_request_review":
        checked = {**run, "event": "pull_request"}
    try:
        _check_run(checked, draft, path, workflow_id, _id(run["id"]), _id(run["run_attempt"]), draft.head)
    except Pending as exc:
        # The identity checks passed. CI may still be running optional jobs.
        if path != ".github/workflows/ci.yml" or not exc.running or run["conclusion"] is not None:
            raise
    link = run["pull_requests"][0]
    if (link["head"]["sha"] != draft.head or link["head"]["ref"] != draft.branch
            or link["base"]["sha"] != draft.base or link["base"]["ref"] != draft.base_ref):
        raise Ineligible("Draft workflow tested a different head or base")
    return run


def _evaluated_ledger(job: dict) -> bool:
    steps = _rows(job["steps"])
    evaluation = [s for s in steps if s["name"] == "Evaluate gates"]
    # An exempt run also passes evaluation, but only a ledger_dir output enables this step.
    refresh = [s for s in steps if s["name"] == "Refresh the status block"]
    return (len(evaluation) == len(refresh) == 1 and evaluation[0]["status"] == "completed"
            and evaluation[0]["conclusion"] == "success" and refresh[0]["status"] == "completed"
            and refresh[0]["conclusion"] in ("success", "failure"))


def _workflow_checks(api: GitHub, draft: Candidate, filename: str, required: set[str]) -> list[Check]:
    path = f".github/workflows/{filename}"
    registered = api.request([f"repos/{api.repo}/actions/workflows/{filename}"])
    if registered["path"] != path or registered["state"] != "active":
        raise Ineligible("Draft workflow is missing or disabled")
    workflow_id = _id(registered["id"])
    # Verify both parents and the workflow blob at the head, test merge and default tip.
    _, merge, source, _ = api._revision(draft, path, recovery.Workflow("head", {}), draft.base)
    if GATES in required:
        _gate_sources(api, draft, merge)
    run = _latest_run(api, draft, path, workflow_id)
    run_id, attempt = run["id"], run["run_attempt"]
    jobs = api.pages(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
    checks = []
    for name in sorted(required):
        matches = [job for job in jobs if job["name"] == name]
        if not matches:
            raise Pending(f"{name} has not reported on this attempt")
        if len(matches) != 1:
            raise Ineligible(f"Ambiguous {name} job")
        job = matches[0]
        if job["run_id"] != run_id or job["run_attempt"] != attempt or job["head_sha"] != draft.head:
            raise Ineligible(f"{name} does not belong to the current draft attempt")
        if job["status"] != "completed" or job["conclusion"] != "success":
            raise Pending(f"{name} has not passed")
        if name == GATES and (run["conclusion"] != "success" or not _evaluated_ledger(job)):
            raise Ineligible("No successful draft gate evaluation")
        checks.append(Check(name, draft.number, draft.head, draft.base, workflow_id, path, source,
                            run_id, attempt, _id(job["id"])))
    if len({check.job_id for check in checks}) != len(checks):
        raise Ineligible("Conflicting mandatory job identities")
    if validation.PROJECT in required:
        commit = api.request([f"repos/{api.repo}/git/commits/{merge}"])
        tree = commit["tree"]["sha"]
        if (commit["sha"] != merge or not re.fullmatch("[a-f0-9]{40}", tree)
                or run["display_title"] != f"sdd-ci-merge-{merge}"):
            raise Ineligible("Unverified draft project checkout")
        lifecycle = validation.transition_history(api, draft.number, True)
        target = validation.Target(draft.repo_id, draft.number, draft.branch, draft.head, draft.base,
                                   merge, tree, "pull_request", lifecycle.at(run["created_at"]), True)
        if not validation.confirmed(target, run, jobs, "full"):
            raise Pending("No verified draft project execution and confirmation")
        if validation.transition_history(api, draft.number, True) != lifecycle:
            raise Pending("Draft changed during project verification")
    latest = _latest_run(api, draft, path, workflow_id)
    if any(latest[key] != run[key] for key in ("id", "run_attempt", "check_suite_id", "conclusion")):
        raise Pending("Draft workflow changed during verification")
    return checks


def mandatory_checks(api: GitHub, draft: Candidate) -> tuple[Check, ...]:
    """Require trusted Actions jobs, never a PR summary, advisory result or merge-only check."""
    try:
        branch = quote(draft.base_ref, safe="")
        base = api.request([f"repos/{api.repo}/branches/{branch}"])
        if base["commit"]["sha"] != draft.base:
            raise Ineligible("Required checks target a different base")
        rules = api.pages(f"rules/branches/{branch}")
        expected = recovery.expected_checks(rules, base["protection"]["required_status_checks"])
        if (expected.keys() - CI_JOBS - {GATES} or any(app not in (None, ACTIONS_APP_ID) for app in expected.values())
                or any(rule["type"] in ("workflows", "code_scanning") for rule in rules)):
            raise Ineligible("Unsupported mandatory check or provider")
        checks = _workflow_checks(api, draft, "sdd-gates.yml", {GATES})
        required = CI_JOBS.intersection(expected)
        if required:
            checks.extend(_workflow_checks(api, draft, "ci.yml", required))
        return tuple(checks)
    except (KeyError, TypeError, AttributeError, IndexError):
        raise Unavailable("Missing or malformed draft check evidence") from None


READY_MUTATION = """mutation($id:ID!) {
  markPullRequestReadyForReview(input:{pullRequestId:$id}) {
    pullRequest { id isDraft headRefOid }
  }
}"""

HoldReader = Callable[[GitHub, dict], readiness.Holds]


def read_holds(api: GitHub, pr: dict, *, timeline: list[dict] | None = None) -> readiness.Holds:
    """Read the complete timeline in GitHub order, including changes hidden by the current labels."""
    @cache
    def maintainer(login: str, actor_id: int) -> bool:
        if (not re.fullmatch(r"[a-zA-Z0-9-]+", login) or login.casefold() in api.blocked
                or login.casefold() not in maintainers):
            return False
        access = api.request([f"repos/{api.repo}/collaborators/{login}/permission"])
        user = access["user"]
        return (user["type"] == "User" and _id(user["id"]) == actor_id
                and user["login"].casefold() == login.casefold() and access["permission"] in auto_continue.WRITE_ROLES)

    try:
        node_id, created_at = pr["node_id"], pr["created_at"]
        if not isinstance(node_id, str) or not node_id or type(pr["draft"]) is not bool:
            raise Unavailable("Missing draft identity")
        previous = recovery._timestamp(created_at)
        labeled = any(label["name"].casefold() == readiness.HOLD_LABEL for label in _rows(pr["labels"]))
        maintainers = {name.casefold() for name in notify.load_maintainers()}
        events = []
        commits = []
        seen = set()
        if timeline is None:
            timeline = api.pages(f"issues/{_id(pr['number'])}/timeline")
        for item in timeline:
            kind = item["event"]
            if not isinstance(kind, str) or not kind:
                raise Unavailable("Unknown timeline event")
            if kind == "committed":
                if not re.fullmatch(r"[a-f0-9]{40}", item["sha"]):
                    raise Unavailable("Invalid commit history")
                commits.append(item["sha"])
                continue
            if kind in ("labeled", "unlabeled"):
                if item["label"]["name"].casefold() != readiness.HOLD_LABEL:
                    continue
            elif kind == "converted_to_draft":
                kind = "convert_to_draft"
            elif kind not in ("convert_to_draft", "ready_for_review", "head_ref_force_pushed"):
                continue
            event_id = _id(item["id"])
            stamp = recovery._timestamp(item["created_at"])
            if stamp < previous or event_id in seen or (events and stamp == previous and event_id < events[-1].id):
                raise Unavailable("Ambiguous draft history")
            seen.add(event_id)
            previous = stamp
            actor = item["actor"]
            login = actor["login"]
            if not isinstance(login, str) or not login or actor["type"] not in ("User", "Bot"):
                raise Unavailable("Unknown draft event actor")
            human = (actor["type"] == "User" and notify.is_person(login)
                     and item.get("performed_via_github_app") is None)
            actor_id = _id(actor["id"])
            release = kind == "unlabeled" and human and maintainer(login, actor_id)
            events.append(readiness.HoldEvent(event_id, kind, item["created_at"], actor_id, human, release))
        holds = readiness.hold_history(node_id, created_at, pr["draft"], labeled, tuple(events))
        return replace(holds, commits=tuple(commits))
    except Ineligible:
        raise
    except (KeyError, TypeError, AttributeError, ValueError, OSError):
        raise Unavailable("Incomplete draft hold history") from None


@dataclass(frozen=True)
class Eligibility:
    draft: Candidate
    policy: readiness.Policy
    checks: tuple[Check, ...]
    holds: readiness.Holds


@dataclass
class ReadyAttempt:
    """Returned only by the initializer after reading back its own reservation."""
    evidence: Eligibility
    result: str
    verify: Callable[[], None] | None = None


def _live_state(api: GitHub, draft: Candidate, read_holds: HoldReader) -> readiness.LiveState:
    path = f"repos/{api.repo}/pulls/{draft.number}"
    original = None
    try:
        original = api.request([path])
        holds = read_holds(api, original)
    except (Ineligible, KeyError, TypeError, AttributeError):
        holds = None
    try:
        # A human can return the PR to draft while the timeline is being paginated.
        pr = api.request([path])
        head = pr["head"]["sha"]
        if (pr["node_id"] != draft.node_id or pr["number"] != draft.number
                or pr["base"]["repo"]["id"] != draft.repo_id or not re.fullmatch(r"[0-9a-f]{40}", head)
                or pr["state"] not in ("open", "closed") or type(pr["draft"]) is not bool):
            raise Unavailable("Cannot identify live PR state")
        state = "closed" if pr["state"] == "closed" else "draft" if pr["draft"] else "ready"
    except (Ineligible, KeyError, TypeError, AttributeError):
        return readiness.LiveState("unknown", None, False, None)
    try:
        blocked = any(
            item["node_id"] != draft.node_id or item["state"] != pr["state"] or item["draft"] != pr["draft"]
            or item["base"]["ref"] != draft.base_ref or item["base"]["sha"] != draft.base
            or item["head"]["ref"] != draft.branch or item["head"]["repo"]["id"] != draft.repo_id
            or item["head"]["sha"] != head or item["user"]["id"] != draft.author_id
            or readiness.HOLD_LABEL in _draft_labels(item)
            for item in (original, pr) if item is not None)
    except (Ineligible, KeyError, TypeError, AttributeError):
        blocked = True
    return readiness.LiveState(state, head, blocked, holds)


def _ready_denied(response: object) -> bool:
    if not isinstance(response, dict) or response.get("data") not in (None, {"markPullRequestReadyForReview": None}):
        return False
    errors = response.get("errors")
    return (isinstance(errors, list) and bool(errors)
            and all(isinstance(error, dict) and error.get("type") == "FORBIDDEN" for error in errors))


def _late_activity(api: GitHub, draft: Candidate, timeline: list[dict]) -> NoReturn:
    """Re-attribute a session that started after the candidate read; anything else stays generic."""
    try:
        pr = api.request([f"repos/{api.repo}/pulls/{draft.number}"])
        if pr["node_id"] == draft.node_id and pr["head"]["sha"] == draft.head and pr["draft"] is True:
            _session(api, pr, timeline=timeline)
    except AuthorActivity:
        raise
    except notify.REVIEW_READ_ERRORS:
        pass
    raise Pending("Cloud activity is pending", "activity")


def promote(api: GitHub, number: int, *, root: Path, checkout_sha: str,
            reserve: Callable[[Eligibility], ReadyAttempt], read_holds: HoldReader = read_holds) -> readiness.Outcome:
    """Under the per-PR queue, attempt one reserved transition; never retry here."""
    def observe(draft: Candidate, checks: tuple[Check, ...]) -> Eligibility:
        try:
            policy = readiness.read_policy(root, checkout_sha=checkout_sha, default_sha=draft.base)
        except ValueError:
            raise Ineligible("Readiness policy unavailable", Stop.MANUAL) from None
        # Cloud work can start after the candidate's activity check, during its authority read.
        timeline = api.pages(f"issues/{draft.number}/timeline")
        if notify.copilot_working(timeline):
            _late_activity(api, draft, timeline)
        live = _live_state(api, draft, read_holds)
        if live.holds is None or not readiness.permits_ready(policy, draft.base, draft.head, live):
            raise Ineligible("Automatic readiness disabled, held or no longer current", Stop.MANUAL)
        return Eligibility(draft, policy, checks, live.holds)

    draft = candidate(api, number)
    expected = observe(draft, mandatory_checks(api, draft))
    attempt = reserve(expected)
    if not isinstance(attempt, ReadyAttempt) or attempt.result != "reserved" or attempt.evidence is not expected:
        raise Ineligible("No matching fresh ready reservation")
    # Keep the live actor, head and hold reads after the slower workflow lookups.
    checks = mandatory_checks(api, draft)
    if attempt.verify:
        attempt.verify()
    if observe(candidate(api, number), checks) != expected:
        raise Ineligible("Eligibility changed after reservation")

    attempt.result = "uncertain"
    denied = False
    response_conflict = False
    try:
        response = api.request(["graphql", "-f", f"query={READY_MUTATION}", "-f", f"id={draft.node_id}"],
                               use_relay=True)
        mutation = (response.get("data") or {}).get("markPullRequestReadyForReview")
        reported = (mutation or {}).get("pullRequest")
        if reported is not None:
            response_conflict = (reported.get("id") != draft.node_id or reported.get("headRefOid") != draft.head
                                 or reported.get("isDraft") is not False)
        denied = _ready_denied(response)
    except (Ineligible, AttributeError) as exc:
        # gh exits nonzero even for a structured GraphQL refusal. Never infer denial from stderr.
        cause = exc.__context__
        if isinstance(cause, subprocess.CalledProcessError) and cause.stdout:
            try:
                denied = _ready_denied(json.loads(cause.stdout))
            except (ValueError, RecursionError):
                pass
    live = _live_state(api, draft, read_holds)
    outcome = readiness.reconcile(draft.head, draft.writer_id, expected.holds, live, denied=denied,
                                  response_conflict=response_conflict)
    attempt.result = outcome.result
    return outcome


class ReadinessStore(BotCommentStore):
    """Use only in the serialized per-PR sweep. Never repair a missing record automatically."""

    def __init__(self, api: GitHub, repo_id: int, number: int):
        super().__init__(api, _id(number))
        self.repo_id = _id(repo_id)
        self.number = number

    def _observe(self) -> tuple[int | None, dict | None, int]:
        try:
            pr = self.api.request([f"repos/{self.api.repo}/pulls/{self.number}"])
            if (pr["number"] != self.number or pr["state"] != "open"
                    or any(pr[side]["repo"]["id"] != self.repo_id or pr[side]["repo"]["full_name"] != self.api.repo
                           for side in ("head", "base"))):
                raise Ineligible("Not an open same-repository PR")
            tracked = any(row["name"].casefold() == readiness.TRACKING_LABEL for row in _rows(pr["labels"]))
            events = [e for e in self.api.pages(f"{self.issue}/timeline")
                      if e["event"] in ("labeled", "unlabeled")
                      and e["label"]["name"].casefold() == readiness.TRACKING_LABEL]
            if (len(events) != int(tracked) or tracked and
                    (events[0]["event"] != "labeled" or not _actions_bot(events[0]["actor"]))):
                raise Ineligible("Readiness tracking label history changed", Stop.MANUAL)
            event_id = _id(events[0]["id"]) if tracked else None
            comments = [c for c in self.api.pages(f"{self.issue}/comments") if readiness.TRACKING_MARKER in c["body"]]
            if not comments:
                return event_id, None, 0
            comment = comments[0]
            if (not tracked or len(comments) != 1 or not _actions_bot(comment["user"])
                    or recovery._timestamp(comment["created_at"]) < recovery._timestamp(events[0]["created_at"])):
                raise Ineligible("Ambiguous readiness comment ownership", Stop.MANUAL)
            return event_id, comment, self._edit_count(comment)
        except Ineligible:
            raise
        except (KeyError, TypeError, AttributeError, ValueError, IndexError):
            raise Unavailable("Incomplete readiness history", Stop.MANUAL) from None

    def existing(self) -> readiness.Tracking | None:
        event, comment, edits = self._observe()
        if event is None:
            return None
        if not comment:
            raise Ineligible("Missing readiness record; reconcile manually", Stop.MANUAL)
        return readiness.Tracking.read(comment["body"], self.repo_id, self.number, event, _id(comment["id"]), edits)

    def open(self) -> readiness.Tracking:
        state = self.existing()
        if state:
            return state
        self._write("POST", f"{self.issue}/labels", f"labels[]={readiness.TRACKING_LABEL}")
        event, comment, _ = self._observe()
        if not event or comment:
            raise Ineligible("Could not confirm exclusive readiness initialization", Stop.MANUAL)
        placeholder = f"Initializing draft readiness.\n\n{readiness.TRACKING_MARKER}pending -->"
        created = self._write("POST", f"{self.issue}/comments", f"body={placeholder}")
        current, comment, edits = self._observe()
        if (current != event or not comment or not isinstance(created, dict) or edits != 0
                or _id(created.get("id")) != comment["id"] or comment["body"] != placeholder):
            raise Ineligible("Cannot verify new readiness record", Stop.MANUAL)
        return self._persist(readiness.Tracking(self.repo_id, self.number, event, comment["id"], 1))

    def verify(self, expected: readiness.Tracking) -> None:
        if self.existing() != expected:
            raise Ineligible("Readiness record changed; reconcile manually", Stop.MANUAL)

    def _persist(self, state: readiness.Tracking) -> readiness.Tracking:
        self._write("PATCH", f"issues/comments/{state.comment_id}", f"body={state.render()}")
        self.verify(state)
        return state

    def update(self, previous: readiness.Tracking, state: readiness.Tracking) -> readiness.Tracking:
        self.verify(previous)
        return self._persist(replace(state, edits=previous.edits + 1))

    def notice(self, round_id: str, text: str) -> None:
        state = self.open()
        if state.notices.get(round_id) != text:
            self.update(state, replace(state, notices={**state.notices, round_id: text}))


def watch_idle(store: ReadinessStore, key: str, run_id: int | None, branch: str, checkout_sha: str) -> bool:
    """Read-only validation shared by the producer, observer and queued return."""
    api = store.api
    state = store.existing()
    watch = state.watches.get(key) if state else None
    if not watch or watch.run_id not in (None, run_id):
        raise Ineligible("No matching readiness watch")
    if watch.run_id is None and run_id is not None:
        return False  # The dispatched job may start before its receipt is persisted.
    pr = api.request([f"repos/{api.repo}/pulls/{store.number}"])
    head = pr["head"]["sha"]
    if (pr["number"] != store.number or pr["state"] != "open" or pr["draft"] is not True
            or pr["base"]["ref"] != branch or pr["base"]["sha"] != checkout_sha
            or any(pr[side]["repo"]["id"] != store.repo_id or pr[side]["repo"]["full_name"] != api.repo
                   for side in ("head", "base")) or readiness.TRACKING_LABEL not in _draft_labels(pr)):
        raise Ineligible("Readiness watch target changed")
    state.require_undisputed(head)
    timeline = api.pages(f"{store.issue}/timeline")
    holds = read_holds(api, pr, timeline=timeline)
    notice = notify.Handoff(head, holds.round_id, "activity", "draft")
    if (not holds.clear or holds.history != watch.history
            or state.notices.get(holds.round_id) != notify.handoff_body(notice)):
        raise Ineligible("Activity notice or draft history changed")
    try:
        agent = _session(api, pr, timeline=timeline)
        idle = True
    except AuthorActivity as activity:
        agent = activity.agent
        idle = False
    if (readiness.Watch.key(store.repo_id, store.number, head, holds.round_id, agent["id"]) != key
            or _id(agent.get("run_attempt")) != watch.attempt):
        raise Ineligible("Author session changed")
    return idle


def _arm_watch(store: ReadinessStore, head: str, holds: readiness.Holds, agent: dict,
               branch: str, checkout_sha: str) -> None:
    state = store.existing()
    key = readiness.Watch.key(store.repo_id, store.number, head, holds.round_id, agent["id"])
    if not state or key in state.watches or not holds.clear:
        return
    state.require_undisputed(head)
    notice = notify.Handoff(head, holds.round_id, "activity", "draft")
    if state.notices.get(holds.round_id) != notify.handoff_body(notice):
        return
    watch = readiness.Watch(holds.history, _id(agent.get("run_attempt")))
    reserved = store.update(state, replace(state, watches={**state.watches, key: watch}))
    # A finish racing publication still needs a fresh, serialized evaluation.
    watch_idle(store, key, None, branch, checkout_sha)
    store.verify(reserved)
    endpoint = f"repos/{store.api.repo}/actions/workflows/sdd-triage-sweep.yml/dispatches"
    receipt = store.api.request(["--method", "POST", endpoint, "-H", "X-GitHub-Api-Version: 2026-03-10",
                                 "-f", f"ref={branch}", "-f", f"inputs[pr]={store.number}",
                                 "-f", f"inputs[readiness]={key}"])
    bound = replace(watch, run_id=_id(receipt["workflow_run_id"]))
    store.update(reserved, replace(reserved, watches={**reserved.watches, key: bound}))


def promote_tracked(store: ReadinessStore, *, root: Path, checkout_sha: str,
                    run_id: int, run_attempt: int, readiness_key: str = "") -> readiness.Outcome:
    """Consume one reservation unless this writer proves the call was never sent."""
    attempt = None
    previous: readiness.Tracking
    state: readiness.Tracking
    reservation: readiness.Reservation

    def reserve(evidence: Eligibility) -> ReadyAttempt:
        nonlocal state, attempt, reservation, previous
        if evidence.draft.repo_id != store.repo_id:
            raise Ineligible("Repository changed before readiness", Stop.MANUAL)
        previous = store.existing() if readiness_key else store.open()
        if readiness_key:
            draft = evidence.draft
            key = readiness.Watch.key(store.repo_id, store.number, draft.head, evidence.holds.round_id, draft.agent_id)
            expected = readiness.Watch(evidence.holds.history, _id(draft.agent_attempt), run_id)
            if not previous or key != readiness_key or previous.watches.get(key) != expected:
                raise Ineligible("Readiness watch changed before reservation")
        reservation = readiness.Reservation(evidence.holds.round_id, evidence.draft.head, "ready",
                                             _id(run_id), _id(run_attempt), writer=evidence.draft.writer_id,
                                             history=evidence.holds.history)
        state = store.update(previous, previous.reserve(reservation))
        attempt = ReadyAttempt(evidence, "reserved", lambda: store.verify(state))
        return attempt

    try:
        outcome = promote(store.api, store.number, root=root, checkout_sha=checkout_sha, reserve=reserve)
    except Ineligible:
        if attempt is not None and attempt.result == "reserved":
            store.update(state, previous)
        raise
    store.update(state, state.finish(reservation, outcome.result, outcome.head))
    return outcome


def ready_handoff(store: ReadinessStore, *, reconcile_uncertain: bool = False) -> readiness.ReadyHandoff:
    """Bind manual and automatic readiness to the last commit before the event, not today's head alone."""
    api = store.api
    try:
        state = store.existing()
        pr = api.request([f"repos/{api.repo}/pulls/{store.number}"])
        head, base = pr["head"], pr["base"]
        if (pr["number"] != store.number or pr["state"] != "open" or pr["draft"] is not False
                or not re.fullmatch(r"copilot/\S+", head["ref"])
                or any(ref["repo"]["id"] != store.repo_id or ref["repo"]["full_name"] != api.repo
                       or not re.fullmatch(r"[a-f0-9]{40}", ref["sha"]) for ref in (head, base))):
            raise Ineligible("Not an open same-repository ready cloud PR")
        timeline = api.pages(f"{store.issue}/timeline")
        holds = read_holds(api, pr, timeline=timeline)
        event = holds.ready_event
        if not event or not holds.clear:
            raise Ineligible("No undisputed ready event")
        commit = None
        bound = False
        for row in timeline:
            if row["event"] in ("committed", "head_ref_force_pushed"):
                if bound:
                    raise Ineligible("The PR changed after readiness")
                commit = row["sha"] if row["event"] == "committed" else row.get("commit_id")
            elif row["event"] == "ready_for_review" and row["id"] == event.id:
                bound = (row.get("commit_id") or commit) == head["sha"]
        if not bound:
            raise Ineligible("Cannot bind readiness to this revision")
        live = api.request([f"repos/{api.repo}/pulls/{store.number}"])
        if (any(live[key] != pr[key] for key in ("node_id", "number", "state", "draft", "labels"))
                or any(live[side][key] != pr[side][key] for side in ("head", "base") for key in ("ref", "sha"))
                or any(live[side]["repo"]["id"] != store.repo_id for side in ("head", "base"))):
            raise Ineligible("PR changed while verifying the ready event")
        if reconcile_uncertain:
            if not state or not state.attempts:
                raise Ineligible("Missing readiness reservation", Stop.MANUAL)
            state = store.update(state, state.confirm_uncertain(head["sha"], holds))
        if state:
            state.require_undisputed(head["sha"])
        return readiness.ReadyHandoff(api.repo, store.repo_id, store.number, head["ref"], head["sha"],
                                      base["sha"], holds.round_id, event)
    except (KeyError, TypeError, AttributeError):
        raise Unavailable("Incomplete ready event evidence") from None


REVIEWER = "dynamic/agents/copilot-pull-request-reviewer"
START_STEPS = {
    "code": {"copilot-pull-request-reviewer": ("Processing Request (Linux)", "Processing Request (Windows)")},
    "spec": {"agent": ("Execute GitHub Copilot CLI",)},
    "gates": {GATES: ("Evaluate gates",)},
    "ci": {
        "Harness checks": ("Unit tests (gate ledger, SDD gates, action pins, agent rules)",),
        "Dependency review": ("Review dependency changes",),
        validation.EXECUTE: ("Build and test",),
    },
}


def _execution(api: GitHub, handoff: readiness.ReadyHandoff, run: dict, kind: str,
               suppressed: set[str]) -> readiness.Execution | None:
    """A runner starting setup is not the requested work. Never join jobs from different attempts."""
    run_id, attempt = _id(run["id"]), _id(run["run_attempt"])
    jobs = api.pages(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
    ids, times = [], []
    skipped = False
    for name, steps in START_STEPS[kind].items():
        matches = [j for j in jobs if j["name"] == name]
        if len(matches) != 1:
            return None
        job = matches[0]
        if job["run_id"] != run_id or job["run_attempt"] != attempt or job["head_sha"] != handoff.head:
            return None
        if kind == "gates" and run["event"] == "workflow_dispatch":
            loads = [s for s in _rows(job["steps"]) if s["name"].startswith("Load the pull request")]
            if (len(loads) != 1 or loads[0]["name"] != f"Load the pull request (run {run_id}, PR {handoff.number})"
                    or loads[0]["status"] != "completed" or loads[0]["conclusion"] != "success"):
                return None
        ids.append(_id(job["id"]))
        if job["status"] not in ("in_progress", "completed"):
            continue
        if job["conclusion"] == "skipped":
            skipped |= job["status"] == "completed"
            continue
        required = [s for s in _rows(job["steps"]) if s["name"] in steps]
        if required and all(s["status"] == "completed" and s["conclusion"] == "skipped" for s in required):
            skipped |= job["status"] == "completed"
            continue
        work = [s for s in required if s["status"] in ("in_progress", "completed") and s["conclusion"] != "skipped"]
        if len(work) != 1:
            continue
        if kind == "ci" and name == validation.EXECUTE and not validation.dispatch_checkout(api, handoff, run, job):
            continue
        stamp = work[0]["started_at"]
        earliest = run["run_started_at"] if kind == "gates" and attempt > 1 else run["created_at"]
        if not (recovery._timestamp(earliest) <= recovery._timestamp(job["started_at"])
                <= recovery._timestamp(stamp)):
            return None
        times.append(stamp)
    if len(set(ids)) != len(ids) or (not skipped and len(times) != len(ids)):
        return None
    latest = api.request([f"repos/{api.repo}/actions/runs/{run_id}"])
    if (any(latest[key] != run[key] for key in ("id", "run_attempt", "workflow_id", "path", "event", "head_sha",
                                                "head_branch", "created_at", "pull_requests"))
            or kind == "ci" and latest.get("display_title") != run.get("display_title")
            or kind == "gates" and latest.get("run_started_at") != run.get("run_started_at")
            or any(latest[key]["id"] != handoff.repo_id for key in ("repository", "head_repository"))):
        return None
    if skipped:
        if run["status"] == latest["status"] == "completed":
            suppressed.add(kind)
        return None
    return readiness.Execution(handoff, kind, max(times), run_id, attempt, tuple(ids))


CI_PATH = ".github/workflows/ci.yml"


def _workflow_changed(api: GitHub, handoff: readiness.ReadyHandoff) -> bool:
    blobs = [api.request([f"repos/{api.repo}/contents/{CI_PATH}?ref={rev}"])
             for rev in (handoff.base, handoff.head)]
    if any(b["type"] != "file" or not re.fullmatch("[a-f0-9]{40}", b["sha"]) for b in blobs):
        raise Unavailable("Incomplete workflow source")
    return blobs[0]["sha"] != blobs[1]["sha"]


def ready_route(api: GitHub, event_pr: dict, default: str, enabled: bool) -> str:
    """Read only. Native CI must not compete with a reserved or uncertain transition."""
    number = _id(event_pr["number"])
    pr = api.request([f"repos/{api.repo}/pulls/{number}"])
    head, base = pr["head"], pr["base"]
    if (pr["number"] != number or pr["draft"] is not False or pr["state"] != "open"
            or event_pr["draft"] is not False or base["repo"]["full_name"] != api.repo
            or any(pr[side][k] != event_pr[side][k] for side in ("head", "base") for k in ("ref", "sha"))
            or any(_id(pr[side]["repo"]["id"]) != _id(event_pr[side]["repo"]["id"])
                   for side in ("head", "base"))):
        raise Ineligible("Ready event no longer current")
    if head["repo"]["id"] != base["repo"]["id"]:
        return "native"
    store = ReadinessStore(api, base["repo"]["id"], number)
    state = store.existing()
    labels = {row["name"].casefold() for row in _rows(pr["labels"])}
    if (not enabled or base["ref"] != default or not head["ref"].startswith("copilot/")
            or "sdd:exempt" in labels):
        if state:
            raise Ineligible("Tracked handoff outside sweep scope", Stop.MANUAL)
        return "native"
    handoff = ready_handoff(store)
    try:
        _, issue, approver, paused = api.feature(pr)
        types = {row["name"] for row in api.pages(f"issues/{_id(issue)}/labels")}
        if paused or "sdd:feature" not in types or "assess:idea" in types:
            raise Ineligible("Not a completed SDD feature")
        status_block.with_handoff(pr["body"], None)
    except ValueError as exc:
        if state or isinstance(exc, (Unavailable, Pending)) or getattr(exc, "stop", None) == Stop.ACCESS:
            raise
        return "native"
    if not api.can_write(approver) or not notify.valid_branch_ref(head["ref"]):
        raise Ineligible("Cannot confirm sweep eligibility")
    try:
        _ci_target(api, handoff)
    except Ineligible as exc:
        if state or isinstance(exc, Unavailable) or exc.stop == Stop.ACCESS or not _workflow_changed(api, handoff):
            raise
        route = "native"
    else:
        _session(api, pr)
        _draft_labels(pr)
        route = "sweep"
    if ready_handoff(store) != handoff or store.existing() != state:
        raise Ineligible("Readiness changed during routing")
    return route


def _ci_target(api: GitHub, handoff: readiness.ReadyHandoff) -> int:
    workflow = api.request([f"repos/{api.repo}/actions/workflows/ci.yml"])
    if workflow["path"] != CI_PATH or workflow["state"] != "active":
        raise Ineligible("Full CI workflow unavailable", Stop.MANUAL)
    api._revision(handoff, CI_PATH, recovery.Workflow("head", {}), handoff.base)
    # workflow_dispatch has no PR context. Match the dependency-review job's resolution.
    prs = [pr for pr in api.pages(f"commits/{handoff.head}/pulls")
           if pr["state"] == "open" and pr["head"]["sha"] == handoff.head]
    if (len(prs) != 1 or prs[0]["number"] != handoff.number or prs[0]["head"]["ref"] != handoff.branch
            or prs[0]["head"]["repo"]["id"] != handoff.repo_id or prs[0]["base"]["sha"] != handoff.base):
        raise Ineligible("Cannot resolve a unique open PR for full CI", Stop.MANUAL)
    return _id(workflow["id"])


def _existing_ci(api: GitHub, handoff: readiness.ReadyHandoff, workflow_id: int) -> bool:
    """Unbound work can prevent a duplicate, never prove a start."""
    runs = api.pages(f"actions/workflows/{workflow_id}/runs?head_sha={handoff.head}", "workflow_runs")
    return any(run["event"] in ("pull_request", "workflow_dispatch")
               and run["head_sha"] == handoff.head and run["head_branch"] == handoff.branch
               and recovery._timestamp(run["created_at"]) >= recovery._timestamp(handoff.event.created_at)
               for run in runs)


def _dispatch_ci(store: ReadinessStore, handoff: readiness.ReadyHandoff, workflow_id: int,
                 state: readiness.Tracking, op: readiness.Reservation) -> readiness.Tracking:
    api = store.api
    reserved = store.update(state, state.reserve(op))
    if (_ci_target(api, handoff) != workflow_id or _existing_ci(api, handoff, workflow_id)
            or ready_handoff(store) != handoff):
        raise Ineligible("CI target or work changed after reservation; reconcile manually", Stop.MANUAL)
    store.verify(reserved)
    try:
        receipt = api.request(["--method", "POST", f"repos/{api.repo}/actions/workflows/ci.yml/dispatches",
                               "-H", "X-GitHub-Api-Version: 2026-03-10", "-f", f"ref={handoff.branch}"])
        run_id = _id(receipt["workflow_run_id"])
    except (Ineligible, KeyError, TypeError):
        store.update(reserved, reserved.finish(op, "uncertain"))
        raise Ineligible("CI dispatch receipt unavailable; reconcile manually, do not resend", Stop.UNCERTAIN) from None
    return store.update(reserved, reserved.finish(op, "confirmed", workflow_run_id=run_id))


def _ci_execution(api: GitHub, handoff: readiness.ReadyHandoff, workflow_id: int,
                  run_id: int, suppressed: set[str]) -> readiness.Execution | None:
    run = api.request([f"repos/{api.repo}/actions/runs/{run_id}"])
    links = _rows(run["pull_requests"])
    if (_id(run["id"]) != run_id or run["workflow_id"] != workflow_id or run["path"] != CI_PATH
            or run["event"] != "workflow_dispatch" or run["head_sha"] != handoff.head
            or run["head_branch"] != handoff.branch
            or any(run[key]["id"] != handoff.repo_id for key in ("repository", "head_repository"))
            or recovery._timestamp(run["created_at"]) < recovery._timestamp(handoff.event.created_at)
            or links and (len(links) != 1 or links[0]["number"] != handoff.number
                          or links[0]["head"]["sha"] != handoff.head or links[0]["head"]["ref"] != handoff.branch)):
        raise Ineligible("CI dispatch receipt does not match the handoff", Stop.MANUAL)
    if run["conclusion"] in ("action_required", "startup_failure", "skipped"):
        raise Ineligible("Full CI execution suppressed", Stop.MANUAL)
    if run["status"] not in ("in_progress", "completed"):
        return None
    return _execution(api, handoff, run, "ci", suppressed)


def full_validation(store: ReadinessStore, handoff: readiness.ReadyHandoff, *, run_id: int, run_attempt: int,
                    receipt_supported: bool, suppressed: set[str] | None = None,
                    allow_dispatch: bool = True) -> readiness.Execution | None:
    """Under the per-PR queue, dispatch once or observe only the recorded run on later sweeps."""
    try:
        if not notify.valid_branch_ref(handoff.branch) or ready_handoff(store) != handoff:
            raise Ineligible("Full CI handoff changed")
        workflow_id = _ci_target(store.api, handoff)
        op = readiness.Reservation(handoff.round_id, handoff.head, "dispatch", _id(run_id), _id(run_attempt),
                                   ready_event=handoff.event.id)
        state = store.existing()
        prior = next((a for a in state.attempts if a.key == op.key), None) if state else None
        if not prior:
            if not allow_dispatch:
                return None
            if receipt_supported is not True:
                raise Ineligible("CI dispatch receipts unsupported", Stop.MANUAL)
            if _existing_ci(store.api, handoff, workflow_id):
                return None
            state = _dispatch_ci(store, handoff, workflow_id, state or store.open(), op)
            prior = state.attempts[-1]
        if prior.workflow_run_id is None:
            raise Ineligible("Unresolved CI dispatch; reconcile manually, do not resend", Stop.UNCERTAIN)
        blocked = set()
        proof = _ci_execution(store.api, handoff, workflow_id, prior.workflow_run_id, blocked)
        if proof or "ci" in blocked:
            store.verify(state)
            if _ci_target(store.api, handoff) != workflow_id or ready_handoff(store) != handoff:
                raise Ineligible("Full CI handoff changed during verification")
            if suppressed is not None:
                suppressed.update(blocked)
        return proof
    except (KeyError, TypeError, AttributeError):
        raise Unavailable("Incomplete full CI evidence", Stop.MANUAL) from None


def _workflow_start(api: GitHub, handoff: readiness.ReadyHandoff, kind: str,
                    suppressed: set[str]) -> readiness.Execution | None:
    if kind == "code":
        path, workflow_id = REVIEWER, None
        endpoint = f"actions/runs?event=dynamic&head_sha={handoff.head}"
    else:
        filename = "sdd-spec-review.lock.yml" if kind == "spec" else "sdd-gates.yml"
        path = f".github/workflows/{filename}"
        workflow = api.request([f"repos/{api.repo}/actions/workflows/{filename}"])
        if workflow["path"] != path:
            raise Unavailable("Review workflow changed")
        if workflow["state"] != "active":
            suppressed.add(kind)
            return None
        workflow_id = _id(workflow["id"])
        api._revision(handoff, path, recovery.Workflow("head", {}), handoff.base)
        endpoint = f"actions/workflows/{workflow_id}/runs?head_sha={handoff.head}"
    runs = api.pages(endpoint, "workflow_runs")
    for run in runs:
        if (run["path"] != path
                or workflow_id is not None and run["workflow_id"] != workflow_id
                or run["head_branch"] != handoff.branch or run["head_sha"] != handoff.head
                or run["repository"]["id"] != handoff.repo_id or run["head_repository"]["id"] != handoff.repo_id):
            continue
        if kind == "gates":
            if not handoff.accepts_gates_attempt(run["event"], run["created_at"], _id(run["run_attempt"]),
                                                run.get("run_started_at")):
                continue
        elif (run["event"] != ("dynamic" if kind == "code" else "pull_request")
                or recovery._timestamp(run["created_at"]) < recovery._timestamp(handoff.event.created_at)):
            continue
        links = _rows(run["pull_requests"])
        dispatch = run["event"] == "workflow_dispatch"
        if (links or not dispatch) and (len(links) != 1 or links[0]["number"] != handoff.number
                or links[0]["head"]["sha"] != handoff.head or links[0]["head"]["ref"] != handoff.branch):
            continue
        if run["conclusion"] in ("action_required", "startup_failure", "skipped"):
            if not dispatch:  # Without the executed load step there is no verified dispatch input.
                suppressed.add(kind)
        elif run["status"] in ("in_progress", "completed"):
            proof = _execution(api, handoff, run, kind, suppressed)
            if proof:
                return proof
    return None


def _review_start(api: GitHub, handoff: readiness.ReadyHandoff, review: dict) -> readiness.Execution | None:
    if (review["commit_id"] != handoff.head or review["user"]["type"] != "Bot"
            or review["state"] not in ("COMMENTED", "APPROVED", "CHANGES_REQUESTED")
            or recovery._timestamp(review["submitted_at"]) < recovery._timestamp(handoff.event.created_at)):
        return None
    author = review["user"]["login"]
    if author in api.sweep.COPILOT_REVIEWERS:
        kind = "code"
    elif author == "github-actions[bot]":
        markers = api.sweep.GH_AW_FOOTER.findall(review["body"])
        if not markers or not re.search(r"\bworkflow_id:\s*sdd-spec-review(?:[\s,]|$)", markers[-1]):
            return None
        kind = "spec"
    else:
        return None
    return readiness.Execution(handoff, kind, review["submitted_at"], review_id=_id(review["id"]))


def observe_starts(store: ReadinessStore, handoff: readiness.ReadyHandoff, *, now: str,
                   ci: readiness.Execution | None = None, suppressed: tuple[str, ...] = ()) -> tuple[readiness.Start, ...]:
    """Missing evidence for one route must not erase independent evidence for the other two."""
    proofs = [ci] if ci and ci.kind == "ci" else []
    blocked = set(suppressed)
    try:
        for review in store.api.pages(f"pulls/{handoff.number}/reviews"):
            proof = _review_start(store.api, handoff, review)
            if proof:
                proofs.append(proof)
    except (Ineligible, KeyError, TypeError, AttributeError):
        pass
    for kind in ("code", "spec", "gates"):
        if any(p.kind == kind for p in proofs):
            continue
        try:
            proof = _workflow_start(store.api, handoff, kind, blocked)
            if proof:
                proofs.append(proof)
        except (Ineligible, KeyError, TypeError, AttributeError):
            continue
    if ready_handoff(store) != handoff:
        raise Ineligible("Ready event changed during observation")
    return readiness.start_rows(handoff, now, proofs, blocked)


def _draft_action(store: ReadinessStore, pr: dict, policy: readiness.Policy, *, root: Path,
                  run_id: int, run_attempt: int, readiness_key: str) -> str:
    holds = read_holds(store.api, pr)
    if holds.return_held:
        return "return"
    if holds.label_held:
        return "hold"
    if not policy.automatic:
        return "policy"
    if not store.api.relay:
        return "access"
    try:
        outcome = promote_tracked(store, root=root, checkout_sha=policy.revision,
                                  run_id=run_id, run_attempt=run_attempt, readiness_key=readiness_key)
    except (AuthorActivity, GateScriptsChanged):
        raise
    except UnsupportedAuthor:
        return "author"
    except UnverifiedSession:
        return "session"
    except Pending as exc:
        return "activity" if exc.stage == "activity" else "checks"
    except Ineligible as exc:
        if exc.stop == Stop.ACCESS:
            return "access"
        if exc.stop == Stop.DESIGN:
            return "approval"
        return "evidence"
    return outcome.result


def _starts(store: ReadinessStore, run_id: int, run_attempt: int, *, allow_dispatch: bool = True) -> notify.Handoff:
    event = ready_handoff(store)
    suppressed = set()
    try:
        # The entry point admits only GitHub.com, with the receipt-returning dispatch API.
        ci = full_validation(store, event, run_id=run_id, run_attempt=run_attempt, receipt_supported=True,
                             suppressed=suppressed, allow_dispatch=allow_dispatch)
    except Ineligible as exc:
        ci = None
        if exc.stop in (Stop.MANUAL, Stop.UNCERTAIN, Stop.ACCESS):
            suppressed.add("ci")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return status_block.start_notice(event, observe_starts(store, event, now=now, ci=ci, suppressed=tuple(suppressed)))


def sweep(api: GitHub, number: int, *, root: Path, branch: str, checkout_sha: str,
          run_id: int, run_attempt: int, summary: TextIO, readiness_key: str = "") -> None:
    """One bounded observation under the existing per-PR sweep lock, before normal triage."""
    path = f"repos/{api.repo}/pulls/{number}"

    def read_pr() -> dict:
        return api.request([path])

    pr = read_pr()
    head, base = pr["head"], pr["base"]
    if (pr["state"] != "open" or pr["number"] != number or type(pr["draft"]) is not bool
            or base["repo"]["full_name"] != api.repo
            or not head["ref"].startswith("copilot/") and pr["user"]["id"] != 198982749
            or not re.fullmatch(r"[a-f0-9]{40}", head["sha"])
            or any(row["name"].casefold() == "sdd:exempt" for row in _rows(pr["labels"]))):
        return
    repo_id = _id(base["repo"]["id"])
    if head["repo"]["id"] != repo_id or head["repo"]["full_name"] != api.repo:
        if pr["draft"]:
            print(f"**Manual action required** · `{head['sha'][:12]}` · Maintainer: fork PR. "
                  "Verify prerequisites and holds, then select **Ready for review**.", file=summary)
        return
    store = ReadinessStore(api, repo_id, number)
    if readiness_key:
        try:
            if run_attempt != 1 or not watch_idle(store, readiness_key, run_id, branch, checkout_sha):
                return
        except Ineligible:
            return
    actual = "draft" if pr["draft"] else "ready"
    # A push racing promotion can invalidate the feature evidence itself. Never lose the dispute.
    tracked = any(row["name"].casefold() == readiness.TRACKING_LABEL for row in pr["labels"])
    try:
        _, issue, approver, paused = api.feature(pr)
    except Ineligible as exc:
        if tracked:
            state = store.existing()
            if state and any(a.result == "disputed" and head["sha"] in (a.head, a.observed_head) for a in state.attempts):
                holds = read_holds(api, pr)
                print(notify.handoff_body(notify.Handoff(head["sha"], holds.round_id, "disputed", actual)), file=summary)
                return
        if tracked or exc.stop == Stop.DESIGN or isinstance(exc, Unavailable):
            print(f"**Waiting for evidence** · `{head['sha'][:12]}` · Author: check approval and questions.", file=summary)
        return
    if paused:
        return
    labels = {row["name"] for row in api.pages(f"issues/{_id(issue)}/labels")}
    if "sdd:feature" not in labels or "assess:idea" in labels:
        return
    holds = read_holds(api, pr)
    item = notify.Handoff(head["sha"], holds.round_id, "record", actual)
    repo = api.request([f"repos/{api.repo}"])
    tip = api.request([f"repos/{api.repo}/branches/{quote(branch, safe='')}"])
    if (repo["id"] != repo_id or repo["default_branch"] != branch or tip["commit"]["sha"] != checkout_sha
            or base["ref"] != branch or base["sha"] != checkout_sha or not head["ref"].startswith("copilot/")
            or not notify.valid_branch_ref(head["ref"])):
        if pr["draft"]:
            print(notify.handoff_body(status_block.current_handoff(item._replace(kind="branch"), holds)), file=summary)
        return
    try:
        status_block.with_handoff(pr["body"], None)
    except ValueError:
        if pr["draft"]:
            item = status_block.current_handoff(item._replace(kind="status"), holds)
        print(notify.handoff_body(item), file=summary)
        return
    try:
        state = store.existing()
    except Ineligible:
        print(notify.handoff_body(item), file=summary)
        return
    try:
        policy = readiness.read_policy(root, checkout_sha=checkout_sha, default_sha=base["sha"])
    except ValueError:
        policy = readiness.Policy(checkout_sha, "manual")

    author = None
    scripts = ()
    attempts = state.attempts if state else ()
    prior = next((a for a in reversed(attempts) if a.operation == "ready"
                  and (a.result in ("reserved", "uncertain") or head["sha"] in (a.head, a.observed_head)
                       and (a.round_id == holds.round_id or a.result == "disputed"))), None)
    if prior and prior.result in ("reserved", "disputed"):
        kind = "disputed" if prior.result == "disputed" else "uncertain"
    elif prior and prior.result == "uncertain" and not pr["draft"]:
        try:
            ready_handoff(store, reconcile_uncertain=True)
        except Ineligible:
            kind = "uncertain"
        else:
            kind = "confirmed"
    elif pr["draft"]:
        if prior:
            kind = "denied" if prior.result == "denied" else "uncertain"
        else:
            try:
                kind = _draft_action(store, pr, policy, root=root, run_id=run_id, run_attempt=run_attempt,
                                     readiness_key=readiness_key)
            except AuthorActivity as activity:
                kind, author = "activity", activity.agent
            except GateScriptsChanged as changed:
                kind, scripts = "scripts", changed.scripts
    else:
        kind = "confirmed"

    live = read_pr()
    if live["state"] != "open":
        return
    if kind != "disputed" and live["head"]["sha"] != head["sha"]:
        raise Ineligible("Head changed during handoff")
    if kind == "confirmed":
        if live["draft"] or not api.can_write(approver):
            raise Ineligible("Readiness or approval changed")
        # Publishing even a notice creates tracking. Leave a native-only
        # transition unclaimed, including while its jobs recheck ownership.
        if not state and _workflow_changed(api, ready_handoff(store)):
            return
        try:
            _session(api, live)
            _draft_labels(live)
        except Pending:
            allow_dispatch = False
        else:
            allow_dispatch = True
        item = _starts(store, run_id, run_attempt, allow_dispatch=allow_dispatch)
    else:
        item = notify.Handoff(live["head"]["sha"], read_holds(api, live).round_id, kind,
                              "draft" if live["draft"] else "ready", scripts=scripts)
    if readiness_key and kind not in ("confirmed", "denied", "uncertain", "disputed"):
        try:
            if not watch_idle(store, readiness_key, run_id, branch, checkout_sha):
                return
        except Ineligible:
            return
    published = status_block.publish_handoff(
        item, repo=api.repo, issue=str(issue), pr=read_pr(), read_pr=read_pr,
        read_holds=lambda current: read_holds(api, current),
        patch_body=lambda body: api.request(["--method", "PATCH", path, "-f", f"body={body}"]),
        notice=store.notice, summary=summary)
    if published and author and not readiness_key and live["draft"]:
        try:
            _arm_watch(store, head["sha"], holds, author, branch, checkout_sha)
        except notify.REVIEW_READ_ERRORS:
            print("Targeted readiness recheck not confirmed. Use ordinary recovery; do not resend.", file=summary)


def trusted_environment() -> bool:
    env = os.environ
    repo, branch = env.get("GITHUB_REPOSITORY", ""), env.get("DEFAULT_BRANCH", "")
    sha = env.get("CHECKOUT_SHA", "")
    key = env.get("READINESS", "")
    if (env.get("AGENTIC_WORKFLOWS") != "on" or env.get("GITHUB_EVENT_NAME") not in TRUSTED_EVENTS
            or env.get("GITHUB_SERVER_URL") != "https://github.com" or env.get("GITHUB_HEAD_REF")
            or env.get("GITHUB_REF") != f"refs/heads/{branch}" or not notify.valid_branch_ref(branch)
            or not re.fullmatch(r"[a-f0-9]{40}", sha) or env.get("GITHUB_SHA") != sha
            or env.get("HANDOFF") or env.get("REQUESTED_AT") or env.get("WAIT", "") not in ("", "false")
            or key and (not re.fullmatch(r"[a-f0-9]{64}", key) or env.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
                        or env.get("GITHUB_RUN_ATTEMPT") != "1")
            or env.get("DRY_RUN") in ("1", "true") or not notify.REPO_NAME.fullmatch(repo)
            or not all(re.fullmatch(r"[1-9][0-9]{0,18}", env.get(key, ""))
                       for key in ("PR", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"))):
        return False
    return bool(env.get("GH_TOKEN"))


def main() -> None:
    if not trusted_environment():
        return
    env = os.environ
    repo, branch, sha = env["GITHUB_REPOSITORY"], env["DEFAULT_BRANCH"], env["CHECKOUT_SHA"]
    token, relay = env.get("GH_TOKEN"), env.get("RELAY_TOKEN")
    api = GitHub(repo, _transport(token), triage_sweep, timeout=105, blocked_users=env.get("BLOCKED_USERS", ""),
                 relay=_transport(relay) if relay and relay != token else None)
    output = env.get("GITHUB_STEP_SUMMARY")
    with open(output, "a", encoding="utf-8") if output else nullcontext(sys.stdout) as summary:
        try:
            sweep(api, int(env["PR"]), root=Path.cwd(), branch=branch, checkout_sha=sha,
                  run_id=int(env["GITHUB_RUN_ID"]), run_attempt=int(env["GITHUB_RUN_ATTEMPT"]), summary=summary,
                  readiness_key=env.get("READINESS", ""))
        except notify.REVIEW_READ_ERRORS:
            print(f"PR #{env['PR']}: Maintainer: check the current revision, holds, tracking record and Actions. "
                  "Reconcile any uncertain operation manually; do not repeat it.", file=summary)


if __name__ == "__main__":
    main()

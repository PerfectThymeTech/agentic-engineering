"""GitHub evidence and guarded transition for cloud SDD draft readiness."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from urllib.parse import quote

import auto_continue
import ci_recovery as recovery
import notify
import readiness
from ci_recovery import Ineligible, Pending, Stop, Unavailable
from ci_recovery_github import GitHub, _check_run, _id, _rows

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


def _session(api: GitHub, pr: dict) -> int:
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
    agent = recovery.implementing_agent(pr, runs, requests, unique)
    if notify.copilot_working(api.pages(f"issues/{number}/timeline")):
        raise Pending("Copilot is still working on the draft")
    path = f"actions/workflows/{api.sweep.TRIAGE_WORKFLOW}/runs"
    for run in api.pages(f"{path}?created=%3E%3D{quote(pr['created_at'])}", "workflow_runs"):
        if run.get("status") != "completed":
            match = api.sweep.RUN_TITLE.search(run.get("display_title") or "")
            if (not match or int(match[1]) == number
                    or any(p["number"] == number for p in run.get("pull_requests", []))):
                raise Pending("Review triage may still be active")
    return agent


def _draft_labels(pr: dict) -> set[str]:
    labels = {label["name"] for label in _rows(pr["labels"])}
    if labels.intersection({"sdd:exempt", auto_continue.NEEDS_INPUT_LABEL}):
        raise Ineligible("Draft is exempt or needs human input", Stop.DESIGN)
    if auto_continue.triage_busy_reason(pr):
        raise Pending("Review triage has priority")
    return labels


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
                raise Ineligible("Unverified Copilot author")
        elif author["type"] != "User" or not api.can_write(author["login"]):
            raise Ineligible("Draft author lacks verified write access", Stop.ACCESS)
        feature, issue, approver, paused = api.feature(pr)
        if paused:
            raise Pending("Implementation has not converged")
        issue_labels = {item["name"] for item in api.pages(f"issues/{_id(issue)}/labels")}
        if "sdd:feature" not in issue_labels or "assess:idea" in issue_labels:
            raise Ineligible("Expected a cloud SDD feature issue")
        if not api.can_write(approver):
            raise Ineligible("Cannot verify implementation approver", Stop.ACCESS)
        return Candidate(repo_id, number, head["ref"], head["sha"], base["sha"], base["ref"],
                         issue, feature, _session(api, pr), approver, pr["node_id"], author_id, _writer(api, pr))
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


def _gate_sources(api: GitHub, draft: Candidate, merge: str) -> None:
    # The workflow can load the harness from the merge and the ledger checker from the head.
    owner, name = api.repo.split("/")
    for path in ("tooling/ci", ".specify/extensions/agentic/scripts/python"):
        trees = api.graphql(TREE_QUERY, owner=owner, name=name, trusted=f"{draft.base}:{path}",
                            head=f"{draft.head}:{path}", source=f"{merge}:{path}")["repository"]
        trusted = trees["trusted"]["oid"]
        if (not re.fullmatch(r"[0-9a-f]{40}", trusted)
                or any(trees[key]["oid"] != trusted for key in ("head", "source"))):
            raise Ineligible("Gate scripts differ from the trusted default branch")


def _latest_run(api: GitHub, draft: Candidate, path: str, workflow_id: int) -> dict:
    runs = api.pages(f"actions/workflows/{workflow_id}/runs?head_sha={draft.head}", "workflow_runs")
    if not runs:
        raise Pending("Missing current draft workflow run")
    if len({_id(run["run_number"]) for run in runs}) != len(runs):
        raise Unavailable("Ambiguous workflow run order")
    run = max(runs, key=lambda item: item["run_number"])
    try:
        _check_run(run, draft, path, workflow_id, _id(run["id"]), _id(run["run_attempt"]), draft.head)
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


def _live_state(api: GitHub, draft: Candidate, read_holds: HoldReader) -> readiness.LiveState:
    try:
        pr = api.request([f"repos/{api.repo}/pulls/{draft.number}"])
        head = pr["head"]["sha"]
        if (pr["node_id"] != draft.node_id or pr["number"] != draft.number
                or pr["base"]["repo"]["id"] != draft.repo_id or not re.fullmatch(r"[0-9a-f]{40}", head)
                or pr["state"] not in ("open", "closed") or type(pr["draft"]) is not bool):
            raise Unavailable("Cannot identify live PR state")
        state = "closed" if pr["state"] == "closed" else "draft" if pr["draft"] else "ready"
    except (Ineligible, KeyError, TypeError, AttributeError):
        return readiness.LiveState("unknown", None, False, None)
    try:
        blocked = (pr["base"]["ref"] != draft.base_ref or pr["base"]["sha"] != draft.base
                   or pr["head"]["ref"] != draft.branch or pr["head"]["repo"]["id"] != draft.repo_id
                   or pr["user"]["id"] != draft.author_id or readiness.HOLD_LABEL in _draft_labels(pr))
    except (Ineligible, KeyError, TypeError, AttributeError):
        blocked = True
    try:
        holds = read_holds(api, pr)
    except (Ineligible, KeyError, TypeError, AttributeError):
        holds = None
    return readiness.LiveState(state, head, blocked, holds)


def promote(api: GitHub, number: int, *, root: Path, checkout_sha: str, read_holds: HoldReader,
            reserve: Callable[[Eligibility], ReadyAttempt]) -> readiness.Outcome:
    """Under the per-PR queue, attempt one reserved transition; never retry here."""
    def observe(draft: Candidate, checks: tuple[Check, ...]) -> Eligibility:
        try:
            policy = readiness.read_policy(root, checkout_sha=checkout_sha, default_sha=draft.base)
        except ValueError:
            raise Ineligible("Readiness policy unavailable", Stop.MANUAL) from None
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
        denied = any(error.get("type") == "FORBIDDEN" for error in _rows(response.get("errors", [])))
    except (Ineligible, AttributeError):
        # A lost response can follow a successful transition.
        pass
    live = _live_state(api, draft, read_holds)
    outcome = readiness.reconcile(draft.head, draft.writer_id, expected.holds, live, denied=denied,
                                  response_conflict=response_conflict)
    attempt.result = outcome.result
    return outcome

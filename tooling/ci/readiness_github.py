"""Read-only GitHub evidence for cloud SDD draft readiness."""

import re
from dataclasses import dataclass
from functools import cache
from urllib.parse import quote

import auto_continue
import ci_recovery as recovery
import notify
from ci_recovery import Ineligible, Pending, Stop, Unavailable
from ci_recovery_github import GitHub, _id, _rows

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
        labels = {label["name"] for label in _rows(pr["labels"])}
        if labels.intersection({"sdd:exempt", auto_continue.NEEDS_INPUT_LABEL}):
            raise Ineligible("Draft is exempt or needs human input", Stop.DESIGN)
        if auto_continue.triage_busy_reason(pr):
            raise Pending("Review triage has priority")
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

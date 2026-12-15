"""Offline policy for post-convergence SDD CI recovery."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

import auto_continue
import status_block


@dataclass(frozen=True)
class Settings:
    retries: int
    repairs: int


def _limit(env: Mapping[str, str], name: str, maximum: int) -> int:
    value = env.get(name, "")
    if value == "":
        return maximum
    if value not in tuple(str(i) for i in range(maximum + 1)):
        raise ValueError(f"{name} must be an integer from 0 to {maximum}")
    return int(value)


def parse_settings(env: Mapping[str, str]) -> Settings | None:
    """Return effective limits, or None when the repository hasn't opted in."""
    if env.get("AGENTIC_WORKFLOWS") != "on" or env.get("SDD_AUTO_FIX_CI") != "on":
        return None
    retries = _limit(env, "SDD_CI_RETRIES", 1)
    repairs = _limit(env, "SDD_CI_FIX_ROUNDS", 3)
    return Settings(retries, repairs if retries else 0)


@dataclass(frozen=True)
class Workflow:
    target: Literal["head", "merge"]
    required: dict[str, dict[str, tuple[str, ...]]]


_WORKFLOW_PATH = re.compile(r"\.github/workflows/([A-Za-z0-9_][A-Za-z0-9_. -]*)\.ya?ml")
_FRAMEWORK = {
    "assess-intake", "assess-outcome", "copilot-setup-steps", "sdd-conflicts", "sdd-dashboard",
    "sdd-gates", "sdd-intake", "sdd-review-triage", "sdd-spec-review", "sdd-triage-sweep", "speckit-sync",
}


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key in CI recovery policy")
    return result


def _name(value: object) -> str:
    if (not isinstance(value, str) or not value or value != value.strip() or not value.isprintable()
            or any(c in value for c in "*?[]{}")):
        raise ValueError("Expected an exact job or step name in CI recovery policy")
    return value


def _required_jobs(required: object) -> dict[str, dict[str, tuple[str, ...]]]:
    if not isinstance(required, dict) or not required:
        raise ValueError("Expected a nonempty mapping of required CI jobs")
    jobs: dict[str, dict[str, tuple[str, ...]]] = {}
    contributors: set[str] = set()
    for check, mapping in required.items():
        _name(check)
        if not isinstance(mapping, dict) or not mapping:
            raise ValueError("Expected contributing jobs for each required CI check")
        jobs[check] = {}
        for job, steps in mapping.items():
            _name(job)
            # A direct check maps only to itself; a summary cannot also be a contributor.
            if job in contributors or (job in required and (job != check or len(mapping) != 1)):
                raise ValueError("Ambiguous contributor in CI recovery policy")
            contributors.add(job)
            if not isinstance(steps, list) or not steps:
                raise ValueError("Expected a nonempty list of build or test steps")
            names = tuple(_name(step) for step in steps)
            if len(set(names)) != len(names):
                raise ValueError("Duplicate step in CI recovery policy")
            jobs[check][job] = names
    return jobs


def parse_policy(text: str) -> dict[str, Workflow]:
    """Parse the trusted workflow allowlist, rejecting the whole policy on any ambiguity."""
    try:
        document = json.loads(text, object_pairs_hook=_unique_keys)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid CI recovery policy JSON") from exc
    if not isinstance(document, dict) or set(document) != {"workflows"}:
        raise ValueError("Expected only workflows in CI recovery policy")
    entries = document["workflows"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("Expected a nonempty list of CI workflows")
    workflows: dict[str, Workflow] = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "target", "required"}:
            raise ValueError("Each CI workflow requires exactly path, target and required")
        path, target = entry["path"], entry["target"]
        match = _WORKFLOW_PATH.fullmatch(path) if isinstance(path, str) else None
        if not match or match[1].lower().removesuffix(".lock") in _FRAMEWORK:
            raise ValueError("Expected a project CI workflow file in .github/workflows")
        if path in workflows:
            raise ValueError("Duplicate workflow path in CI recovery policy")
        if target not in ("head", "merge"):
            raise ValueError("CI workflow target must be head or merge")
        workflows[path] = Workflow(target, _required_jobs(entry["required"]))
    return workflows


class Ineligible(ValueError):
    """No recovery action is authorized by this observation."""


@dataclass(frozen=True)
class Snapshot:
    repo_id: int
    number: int
    branch: str
    head: str
    base: str
    base_ref: str
    issue: int
    feature: str
    agent_id: int
    approver: str


def feature_directory(files: list[dict], expected_count: int) -> str:
    paths = {item["filename"] for item in files}
    if len(paths) != expected_count:
        raise Ineligible("Incomplete PR file list")
    paths.update(item["previous_filename"] for item in files if "previous_filename" in item)
    features = {path.split("/")[1] for path in paths if path.startswith("specs/") and path.count("/") >= 2}
    if len(features) != 1 or any(path.startswith(".specify/assessments/") for path in paths):
        raise Ineligible("Expected one SDD feature")
    feature = features.pop()
    if not re.fullmatch(r"[0-9]{3,}-[a-z0-9][a-z0-9-]*", feature) or f"specs/{feature}/gates.md" not in paths:
        raise Ineligible("No unique SDD ledger")
    return feature


def _front(text: str) -> dict[str, str]:
    front = auto_continue.FRONT_RE.match(text)
    if not front:
        raise Ineligible("Missing SDD front matter")
    fields = {}
    for line in front[1].splitlines():
        match = auto_continue.LINE_RE.fullmatch(line)
        if not match or match[1] in fields:
            raise Ineligible("Ambiguous SDD front matter")
        fields[match[1]] = match[2]
    return fields


def approved_feature(feature: str, issue: int, body: str, gates: str, tasks: str, questions: str | None) -> str:
    """Validate the pinned feature and return the login whose authority must be checked."""
    _front(gates)
    if questions is not None and _front(questions).get("status") not in ("answered", "superseded"):
        raise Ineligible("Open or unknown question status")
    ledger = auto_continue.parse_ledger(gates, tasks, questions or "")
    data = ledger["data"]
    required = {"feature": feature, "issue": str(issue), "clarify": "passed", "plan": "done", "tasks": "done",
                "analyze": "passed", "approval": "approved", "implement": "done", "converge": "converged"}
    if (data.get("kind", "sdd") != "sdd" or data.get("awaiting") not in ("agent", "none")
            or any(data.get(key) != value for key, value in required.items())
            or not feature.startswith(f"{issue:03d}-") or not status_block.matches_issue(body, {"kind": "sdd", **data})
            or not ledger["tasks_total"] or ledger["tasks_done"] != ledger["tasks_total"]
            or ledger["questions_open"] or not data.get("approved_by")):
        raise Ineligible("Feature is not approved, complete and converged")
    return data["approved_by"].removeprefix("@")


def check_pr(repo: str, number: int, pr: dict) -> None:
    head, base = pr.get("head") or {}, pr.get("base") or {}
    source, target = head.get("repo") or {}, base.get("repo") or {}
    if (pr.get("number") != number or pr.get("draft") is not False or not isinstance(pr.get("labels"), list)
            or not isinstance(pr.get("requested_reviewers"), list) or not base.get("ref")
            or target.get("full_name") != repo or not source.get("id") or source["id"] != target.get("id")
            or not re.fullmatch(r"copilot/\S+", head.get("ref") or "")
            or not all(re.fullmatch(r"[a-f0-9]{40}", ref.get("sha") or "") for ref in (head, base))
            or auto_continue.pr_skip_reason(repo, pr)):
        raise Ineligible("Not a ready, same-repository Copilot PR free of human and triage gates")
    if any(label["name"] in ("sdd:re-review", "sdd:spec-changes-requested") for label in pr["labels"]):
        raise Ineligible("Spec review has priority")


def _timestamp(value: str) -> datetime:
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        raise Ineligible("Missing or invalid GitHub timestamp") from None


def implementing_agent(pr: dict, sessions: list[dict], comments: list[dict], unique_branch: bool) -> int:
    """Session start SHA can precede the final push. Never use its title or SHA as ownership proof."""
    agents = [run for run in sessions if run.get("path") == auto_continue.AGENT_PATH]
    if not agents:
        raise Ineligible("No attributable implementing agent")
    for run in agents:
        if (run.get("event") != "dynamic" or run.get("status") != "completed"
                or run.get("head_branch") != pr["head"]["ref"]
                or (run.get("head_repository") or {}).get("id") != pr["head"]["repo"]["id"]
                or type(run.get("id")) is not int or run["id"] <= 0):
            raise Ineligible("Active or ambiguous agent session")
    latest = max(agents, key=lambda run: (_timestamp(run["created_at"]), run["id"]))
    started = _timestamp(latest["created_at"])
    links = [link["number"] for link in latest["pull_requests"]]
    if links != [pr["number"]] and (links or not unique_branch or started < _timestamp(pr["created_at"])):
        raise Ineligible("Session is not uniquely attributable to this PR")
    for comment in comments:
        if ((comment.get("user") or {}).get("type") == "User"
                and re.search(r"(?i)(?<![\w-])@copilot\b", comment["body"])
                and _timestamp(comment.get("updated_at") or comment["created_at"]) >= started):
            raise Ineligible("A manual or relayed agent request may still be pending")
    return latest["id"]

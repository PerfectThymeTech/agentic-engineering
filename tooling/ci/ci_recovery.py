"""Offline policy for post-convergence SDD CI recovery."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal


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

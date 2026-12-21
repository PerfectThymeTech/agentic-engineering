"""Read-only checks for the trusted publisher, not a CLI or a source of writer authority.

Load this module and the installed companion from a trusted distribution.
Run from the inspected checkout. No native assignment provider is verified
yet: do not substitute environment variables, branch data or a run lookup.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Protocol

from tooling.ci import auto_continue, sdd_gates

INSTALLED = Path(__file__).resolve().parents[2] / sdd_gates.GATES.with_name("ordinary.py")


class Publisher(Protocol):
    """Each call must read afresh. Only the host knows its own invocation."""

    def assignment(self) -> dict | None:
        """Native task, caller, bound approval and this writer's published revisions since launch."""

    def github(self) -> dict:
        """Fresh PR, writer, approval/access and latest validation runs with jobs and checks."""

    def validation_policy(self) -> list[dict]:
        """Trusted ordered workflow/job rules by gate, task and literal input path, never from the PR."""

    def observations(self) -> dict:
        """The minimal observation projection for the installed consistency check."""


class Stop(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Stop(reason)


def identifiers(*values):
    return all(type(value) is int and value > 0 for value in values)


def rows(page, key):
    items = page[key]
    require(isinstance(items, list) and type(page["total_count"]) is int and len(items) == page["total_count"],
            "Refresh incomplete GitHub pages")
    return items


def verify_writer(assignment, github, evidence):
    caller = assignment["caller"]
    session = evidence["session"]
    repo, number = caller["repository"], caller["pr"]
    pr = github["pr"]
    require(identifiers(assignment["round"]) and assignment["round"] == evidence["approval"]["round"]
            and assignment["approval"] == evidence["approval"]["transition"],
            "Match the publisher to the current approval transition and round")
    require(identifiers(number, caller["run"], caller["attempt"], caller["job"], caller["runner"], caller["start"])
            and isinstance(assignment["task_id"], str) and assignment["task_id"].strip()
            and isinstance(caller["session"], str) and caller["session"].strip()
            and caller == session["caller"] and session["active"] == [caller]
            and github["sessions"] == [dict(task_id=assignment["task_id"], session_id=caller["session"])],
            "Reconcile the publisher assignment and active Copilot sessions")
    require(github["complete"] is True and github["holds"] == github["takeovers"] == []
            and isinstance(pr["labels"], list) and not auto_continue.pr_skip_reason(repo, pr)
            and pr["number"] == number and caller["ref"] == "refs/heads/" + pr["head"]["ref"],
            "Verify the open PR and resolve holds, triage or takeover requests")
    for side in ("head", "base"):
        tip = pr[side]
        require(tip["repo"]["full_name"] == repo and re.fullmatch("[a-f0-9]{40}", tip["sha"])
                and evidence["action"][side] == dict(repository=repo, ref="refs/heads/" + tip["ref"], sha=tip["sha"]),
                "Refresh the exact PR head and base")

    run = github["run"]
    runs = rows(github["runs"], "workflow_runs")
    active = [r for r in runs if r["path"] == auto_continue.AGENT_PATH and r["status"] != "completed"]
    require(active == [run] and [r for r in runs if r["id"] == caller["run"]] == [run]
            and run["event"] == "dynamic" and run["status"] == "in_progress"
            and run["repository"]["full_name"] == repo and [p["number"] for p in run["pull_requests"]] == [number]
            and run["head_branch"] == pr["head"]["ref"] and run["head_sha"] == caller["launch"]
            and run["id"] == caller["run"] and run["run_attempt"] == caller["attempt"] == session["latest_attempt"]
            and identifiers(run["id"], run["run_attempt"]),
            "Reconcile the exact run, latest attempt and competing writers")
    jobs = [j for j in rows(github["jobs"], "jobs") if j["status"] != "completed"]
    require(len(jobs) == 1, "Verify a single active Actions job")
    job = jobs[0]
    require(job["name"] == "copilot" and job["status"] == "in_progress"
            and identifiers(job["id"], job["runner_id"], job["run_id"], job["run_attempt"])
            and job["id"] == caller["job"] and job["runner_id"] == caller["runner"]
            and job["run_id"] == run["id"] and job["run_attempt"] == run["run_attempt"]
            and job["head_sha"] == run["head_sha"] and job["head_branch"] == run["head_branch"],
            "Verify the Actions job and runner for this attempt")

    launch, head = caller["launch"], pr["head"]["sha"]
    require(re.fullmatch("[a-f0-9]{40}", launch)
            and git("rev-parse", "HEAD") == head and git("symbolic-ref", "HEAD") == caller["ref"]
            and not git("status", "--porcelain", "--untracked-files=all")
            and git("merge-base", launch, head) == launch
            and git("rev-list", "--first-parent", "--reverse", "--max-count=257",
                    f"{launch}..{head}").splitlines() == assignment["published"]
            and len(assignment["published"]) <= 256,
            "Reconcile local work and every branch advance since launch")


def git(*args):
    return subprocess.run(["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
                           *args], check=True, capture_output=True, text=True, timeout=5).stdout.rstrip("\n")


def verify_approval(feature, github, evidence):
    approval, pr = evidence["approval"], github["pr"]
    comment, access = github["approval"], github["access"]
    user = comment["user"]
    repo = pr["head"]["repo"]["full_name"]
    require(identifiers(comment["id"], user["id"], approval["round"])
            and comment["html_url"] == approval["source"]
            == f"https://github.com/{repo}/pull/{pr['number']}#issuecomment-{comment['id']}"
            and user["type"] == "User" and user["login"] == approval["author"]
            and access["user"]["id"] == user["id"] and access["user"]["login"] == user["login"]
            and access["permission"] == approval["role"] in auto_continue.WRITE_ROLES
            and comment["body"].strip() == "@copilot approve"
            and comment["created_at"] and comment["created_at"] == comment["updated_at"],
            "Verify the original unedited human approval and current write access")
    head = pr["head"]["sha"]
    transition = sdd_gates.approved_commit(str(feature), head)
    require(transition and transition == approval["transition"] and str(feature) == approval["feature"]
            and sdd_gates.closing_issues(pr["body"]) == {int(feature.name.split("-")[0])}
            and not sdd_gates.approval_drift(str(feature), head),
            "Resolve approval transition, scope or design drift")
    prompt = auto_continue.parse_ledger(git("show", f"{transition}^:{feature}/questions.md"))["data"]
    ledger = auto_continue.parse_ledger(git("show", f"{transition}:{feature}/gates.md"))
    require(prompt["gate"] == "analyze" and prompt["status"] == "open"
            and prompt["revision"] == approval["reviewed"]
            and ledger["approval_round"] == approval["round"]
            and ledger["data"]["approved_by"].lstrip("@") == user["login"]
            and approval["source"] in ledger["history"][-1].split(),
            "Verify the reviewed revision, approval round and decision source")


def applicable_checks(feature, pr, evidence, rules):
    action = evidence["action"]
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    reviewed = evidence["approval"]["reviewed"]
    require(re.fullmatch("[0-9a-f]{40}", reviewed) and git("merge-base", head, base) == base,
            "Integrate the observed base before relying on checks")
    approved, _ = sdd_gates._task_blocks(git("show", f"{reviewed}:{feature}/tasks.md"))
    current = git("show", f"{head}:{feature}/tasks.md")
    tasks = re.findall(r"^\s*- \[([ xX])\] (T[0-9]+)\b", current, re.M)
    done = [task for mark, task in tasks if mark != " "]
    require([task for _, task in tasks] == list(approved) and len(done) < len(tasks)
            and list(approved)[:len(done)] == done == action["prerequisites"]
            and tasks[len(done)][1] == action["task"], "Reconcile approved task order and prerequisite ticks")

    # Include both sides of renames, even when the integration resolved a change back to the reviewed version.
    fork = git("merge-base", reviewed, base)
    changed = set()
    for start, end in ((fork, base), (reviewed, head), (base, head)):
        changed.update(git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                           "--name-only", "-z", start, end, "--").split("\0")[:-1])
    required = []
    for rule in rules:
        paths, targets = rule["paths"], rule["tasks"]
        require(rule["gate"] in ("published", "pre-save") and identifiers(rule["workflow"])
                and isinstance(rule["name"], str) and rule["name"].strip()
                and isinstance(targets, list) and all(re.fullmatch(r"T[0-9]+", key) for key in targets)
                and isinstance(paths, list) and all(isinstance(p, str) and p and not p.startswith("/")
                                                    and ".." not in p.split("/") for p in paths),
                "Verify the trusted validation policy")
        if rule["gate"] != "published" or (targets and action["task"] not in targets):
            continue
        if not paths or any(p == name or name.startswith(p.rstrip("/") + "/") for p in paths for name in changed):
            required.append((rule["workflow"], rule["name"]))
    require(required and len(set(required)) == len(required), "Resolve missing or duplicate required checks")
    return required


def one_record(records, **keys):
    matches = [row for row in records if all(row[key] == value for key, value in keys.items())]
    require(len(matches) == 1, "Refresh missing or ambiguous validation runs, jobs and checks")
    return matches[0]


def verify_validation(feature, github, evidence, rules):
    """Join policy to the latest per-workflow reads, not to child-supplied success records."""
    pr, validation = github["pr"], github["validation"]
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    runs = rows(validation, "runs")
    required, results = [], []
    for workflow, name in applicable_checks(feature, pr, evidence, rules):
        run = one_record(runs, workflow_id=workflow)
        require(identifiers(run["id"], run["workflow_id"], run["run_attempt"], run["check_suite_id"], run["pr"])
                and run["event"] == "pull_request" and run["repository"] == pr["head"]["repo"]["full_name"]
                and run["pr"] == pr["number"] and run["head_branch"] == pr["head"]["ref"]
                and run["head_sha"] == head and run["base_sha"] == base,
                "Refresh the validation run for this PR and base")
        job = one_record(validation["jobs"], run_id=run["id"], name=name)
        check = one_record(validation["checks"], suite_id=run["check_suite_id"], name=name)
        require(identifiers(job["id"], job["run_id"], job["run_attempt"], job["check_id"],
                            check["id"], check["suite_id"], check["job_id"])
                and job["run_attempt"] == run["run_attempt"] and check["app"] == "github-actions"
                and job["check_id"] == check["id"] and check["job_id"] == job["id"]
                and all(row["status"] == "completed" and row["conclusion"] == "success"
                        for row in (run, job, check)), "Verify successful checks from the latest attempt")
        tested = check["head_sha"]
        require(tested == head or (re.fullmatch("[0-9a-f]{40}", tested)
                and git("show", "-s", "--format=%P", tested).split() == [base, head]
                and git("rev-parse", tested + "^{tree}") == git("rev-parse", head + "^{tree}")),
                "Verify the tested revision and ordered merge parents")
        record = dict(origin=check["app"], workflow=workflow, run=run["id"], attempt=job["run_attempt"],
                      job=job["id"], check=check["id"], sha=tested)
        required.append(record)
        results.append(dict(record, latest_attempt=run["run_attempt"], result=check["conclusion"]))
    require(evidence["action"]["required"] == required and evidence["action"]["validation"] == results,
            "Refresh the complete required checks and their validation results")


def collect(feature, host):
    assignment = host.assignment() if host is not None else None
    require(assignment, "Native host binding unavailable; inspect only")
    github = host.github()
    evidence = host.observations()
    verify_writer(assignment, github, evidence)
    verify_approval(feature, github, evidence)
    rules = host.validation_policy()
    verify_validation(feature, github, evidence, rules)
    # Freeze values before the child runs, even if the transport reuses mutable records.
    snapshot = json.dumps([assignment, github, rules, {k: v for k, v in evidence.items() if k != "readings"}],
                          sort_keys=True, allow_nan=False)
    return evidence, snapshot


def installed_resume(feature, evidence):
    env = {key: os.environ[key] for key in ("PATH", "SDD_SESSION_START", "COPILOT_AGENT_TIMEOUT_MIN")
           if key in os.environ}
    return subprocess.run([sys.executable, "-EsB", INSTALLED, "resume", "--feature-dir", feature, "--format", "json"],
                          input=json.dumps(evidence), capture_output=True, text=True, timeout=15, env=env)


def resume(feature: Path, host: Publisher | None = None) -> dict:
    """Check once around one installed resume. The result is not a reusable grant."""
    try:
        require(re.fullmatch(r"specs/[0-9]{3,}-[a-z0-9-]+", str(feature))
                and feature.resolve() == feature.absolute()
                and all(not (feature / name).is_symlink() for name in (*sdd_gates.APPROVED_ARTIFACTS, "gates.md")),
                "Use a regular feature directory in the checkout")
        evidence, first = collect(feature, host)
        child = installed_resume(feature, evidence)
        require(child.returncode == 0, "Installed resume refused; inspect current status")
        report = json.loads(child.stdout)
        action = evidence["action"]
        confirmed = [item["task"] for item in evidence["checkpoint"]["transitions"]]
        remaining = [task for task in evidence["session"]["scope"] if task not in confirmed]
        require(report["event"] == action["event"] == "resume" and report["result"] == "consistent"
                and report["confirmed"] == confirmed and remaining and report["scope"] == remaining
                and report["task"] == action["task"] == remaining[0]
                and report["head"] == action["head"]["sha"] and report["base"] == action["base"]["sha"],
                "Reconcile the installed result with the requested task, scope and revisions")
        _, final = collect(feature, host)
        require(first == final, "Refresh changed observations before resuming")
        return dict(result="consistent", actor="agent", task=remaining[0], reason="Ordinary resume checks agree")
    except Stop as exc:
        reason = str(exc)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, LookupError, AttributeError, RuntimeError):
        reason = "Refresh incomplete host, GitHub or installed observations"
    return dict(result="stop", actor="maintainer", task=None, reason=reason)

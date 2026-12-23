"""Read-only checks for the trusted publisher, not a CLI or a source of writer authority.

Load this module from a trusted distribution outside the inspected checkout, in a process the trusted
publisher launches that runs no checkout code before this module loads. Module paths are the modules' own
claims: the host's path checks catch a mismatched load but never prove origin, so without that launch inspect only.
The installed companion runs only from a private copy of digest-verified bytes. Run from the inspected checkout.
No native assignment provider is verified yet: do not substitute environment variables, branch data or a run lookup.
"""

import contextlib
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

DISTRIBUTION = Path(__file__).resolve().parents[2]
UNTRUSTED = "Load every host verifier dependency from the trusted distribution; inspect only"


def reusable(module, origin):
    """Whether a module loaded earlier names origin as its file; distribution packages are namespaces (origin None).

    Reads only a plain module's own attributes and a plain str path, never their hooks. That path is the module's own
    claim, not proof of origin: code that ran in this process before the host can forge it, the host or the import
    machinery, and nothing here can undo or rule that out. Only a launch that runs no checkout code before loading the
    host establishes provenance.
    """
    if type(module) is not types.ModuleType:
        return False
    path = vars(module).get("__file__")
    if origin is None:
        return path is None
    return type(path) is str and Path(path).resolve() == origin.resolve()


def distributed(name):
    """Execute a host dependency only from this module's distribution, never via sys.path or checkout packages.

    A module loaded earlier is reused only if it names the same distribution file (see reusable); any other one stops
    loading before the host reads or calls it. trusted_dependencies() checks those paths again before each use.
    """
    parts = name.split(".")
    for depth in range(1, len(parts) + 1):
        qualified = ".".join(parts[:depth])
        location = DISTRIBUTION.joinpath(*parts[:depth])
        if qualified in sys.modules:
            if not reusable(sys.modules[qualified], location.with_suffix(".py") if depth == len(parts) else None):
                raise ImportError(UNTRUSTED, name=qualified)
        else:
            if depth < len(parts):
                spec = importlib.machinery.ModuleSpec(qualified, None, is_package=True)
                spec.submodule_search_locations = [str(location)]
            else:
                spec = importlib.util.spec_from_file_location(qualified, location.with_suffix(".py"))
            module = importlib.util.module_from_spec(spec)
            sys.modules[qualified] = module
            try:
                if depth == len(parts):
                    spec.loader.exec_module(module)
            except BaseException:
                del sys.modules[qualified]
                raise
            if depth > 1:
                setattr(sys.modules[".".join(parts[:depth - 1])], parts[depth - 1], module)
    return sys.modules[name]


auto_continue = distributed("tooling.ci.auto_continue")
sdd_gates = distributed("tooling.ci.sdd_gates")
gates = distributed("tooling.speckit.extensions.agentic.scripts.python.gates")
ordinary = distributed("tooling.speckit.extensions.agentic.scripts.python.ordinary")

INSTALLED = sdd_gates.GATES.with_name("ordinary.py")
# The installed check imports only its sibling gates.py; a private copy leaves nothing else to shadow.
VERIFIER = (INSTALLED, sdd_gates.GATES)
PROGRESS = ("confirmed", "unproven")
INCOMPLETE = (OSError, subprocess.SubprocessError, ValueError, TypeError, LookupError, AttributeError, RuntimeError)


class Publisher(Protocol):
    """Each call must read afresh. Only the host knows its own invocation."""

    def assignment(self) -> dict | None:
        """Native task, caller, bound approval and this writer's published revisions since launch."""

    def github(self) -> dict:
        """Fresh PR, writer, approval/access, relay sources and check records with totals from each collection.

        relay_access maps logins to repository permission records read independently of relay comments.
        A relay linked to a launch carries the observed run and run_attempt for that request.
        Each validation run carries its current attempt's run_started_at.
        """

    def validation_policy(self) -> list[dict]:
        """Trusted ordered workflow/job rules by gate, task and literal input path, never from the PR."""

    def validation_runs(self, repository: str, workflow: int, *, pr: int, head_ref: str, head_sha: str,
                        base_ref: str, base_sha: str) -> dict | None:
        """Independently read all matching Actions runs with totals and current attempt metadata.

        Scope to the exact PR and revisions, regardless of status or result, without reusing github()
        or child observations. Establish run_started_at from the Actions record for each current
        run_attempt, not from the original run or an earlier attempt. Return None if complete scope
        or current attempt metadata cannot be established.
        """

    def introducing_validation(self, repository: str, workflow: int, *, pr: int, head_ref: str, head_sha: str,
                               base_ref: str, base_sha: str) -> dict | None:
        """Independently read all Actions runs for a task's introducing commit and recorded base.

        Like validation_runs, plus the jobs of each run's current attempt and their check runs, each
        collection with its total (jobs_total_count, checks_total_count). Never reuse github(),
        validation_runs, the checkpoint or child observations. Return None if complete scope cannot be
        established.
        """

    def local_checks(self) -> list[dict]:
        """Publisher's own pre-save test results bound to the tested task and local commit."""

    def observations(self) -> dict:
        """The minimal observation projection for the installed consistency check."""

    def verifier(self) -> dict | None:
        """Trusted verifier distribution, never from the PR or the inspected checkout.

        root is its absolute directory; digests maps each VERIFIER path to its approved SHA-256.
        Return None if that provenance cannot be established.
        """


class Stop(Exception):
    def __init__(self, reason, actor="maintainer"):
        super().__init__(reason)
        self.actor = actor


class Rejected(Stop):
    """The host's own refusal of a base integration, with only the progress it verified before that merge."""

    def __init__(self, reason, progress):
        super().__init__(reason)
        self.progress = progress


def require(condition, reason, actor="maintainer"):
    if not condition:
        raise Stop(reason, actor)


def identifiers(*values):
    return all(type(value) is int and value > 0 for value in values)


def rows(page, key, *, count_key="total_count"):
    items, count = page[key], page[count_key]
    require(isinstance(items, list) and type(count) is int and len(items) == count,
            "Refresh incomplete GitHub pages")
    return items


def copilot_run_scope(run, caller):
    return (run["path"] == auto_continue.AGENT_PATH and run["event"] == "dynamic"
            and run["repository"]["full_name"] == caller["repository"]
            and [pr["number"] for pr in run["pull_requests"]] == [caller["pr"]]
            and "refs/heads/" + run["head_branch"] == caller["ref"])


def withdraw(report, *facts):
    """Drop facts that a later read contradicts or hasn't confirmed yet."""
    for key in facts:
        report[key] = None
        report["observed"].pop(key, None)


def tracked(repo, github, evidence, side):
    """Whether the PR side matches its remote-tracking ref and the installed check's projection of it."""
    tip = github["pr"][side]
    try:
        ref = git("show-ref", "--verify", "--hash", "refs/remotes/origin/" + tip["ref"])
    except (OSError, subprocess.SubprocessError):
        return False
    return (tip["repo"]["full_name"] == repo and re.fullmatch("[a-f0-9]{40}", tip["sha"])
            and ref == tip["sha"]
            and evidence["action"][side] == dict(repository=repo, ref="refs/heads/" + tip["ref"], sha=tip["sha"]))


def verify_writer(assignment, github, evidence, report):
    caller = assignment["caller"]
    session = evidence["session"]
    repo, number = caller["repository"], caller["pr"]
    pr = github["pr"]

    def refreshed(side):
        return tracked(repo, github, evidence, side)

    if report["head"] is not None and not all(pr[side]["sha"] == report[side] and refreshed(side)
                                              for side in ("head", "base")):
        withdraw(report, "head", "base", "pending", *PROGRESS)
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
        require(refreshed(side), "Refresh the exact PR head and base")
    ordinary.observe(report, "GitHub PR and matching remote-tracking refs",
                     head=pr["head"]["sha"], base=pr["base"]["sha"])
    if report["local"] == report["head"]:
        ordinary.observe(report, "local Git", pending=[])

    run = github["run"]
    runs = rows(github["runs"], "workflow_runs")
    active = [r for r in runs if r["path"] == auto_continue.AGENT_PATH and r["status"] != "completed"]
    require(active == [run] and [r for r in runs if r["id"] == caller["run"]] == [run]
            and copilot_run_scope(run, caller) and run["status"] == "in_progress"
            and run["head_sha"] == caller["launch"]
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
    action = evidence["action"]
    local = git("rev-parse", "HEAD")
    require(re.fullmatch("[a-f0-9]{40}", launch)
            and local == action["local"] and git("symbolic-ref", "HEAD") == caller["ref"]
            and (git("show", "-s", "--format=%P", local) == head if action["event"] == "save" else local == head)
            and not git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none")
            and git("merge-base", launch, head) == launch
            and git("rev-list", "--first-parent", "--reverse", "--max-count=257",
                    f"{launch}..{head}").splitlines() == assignment["published"]
            and len(assignment["published"]) <= 256,
            "Reconcile local work and every branch advance since launch")


def git(*args):
    """Text with universal newlines from the installed verifier's isolated Git read."""
    return ordinary.read_git(*args).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")


def task_text(revision, feature):
    """tasks.md with LF or CRLF lines only; text mode would turn a lone CR into a line the other parsers miss."""
    data = ordinary.read_git("show", f"{revision}:{feature}/tasks.md")
    text = data.decode("utf-8").replace("\r\n", "\n").rstrip("\r\n")
    require(not re.search(r"[\r\x0b\x0c\x1c-\x1e\x85\u2028\u2029]", text),
            "Use only LF or CRLF line breaks in tasks.md")
    return text


class Drift(Stop):
    """An approved artifact changed after a verified approval; carries the reads that found it."""

    def __init__(self, reason, github, evidence):
        super().__init__(reason)
        self.github, self.evidence = github, evidence


MENTION = r"@copilot(?:\+[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)?)?"


def approval_reply(body, prompt):
    """`@copilot approve`, or this presentation's named approval option; never another question or presentation.

    A mention may name a model and effort. The prompt must publish only its implementation approval question.
    Only a named reply is tied to this presentation by its ID. A plain `@copilot approve` names none, and the approved
    evidence can't show it was posted after this presentation was published (see verify_approval).
    """
    replies = ["approve"]
    data = auto_continue.parse_ledger(prompt)["data"]
    presentation = data.get("presentation_id", "")
    questions = re.findall(r"^## (Q[1-9][0-9]*): (.+?)[ \t]*$", prompt, re.M)
    if (re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", presentation)
            and len(questions) == 1 and questions[0][1] == "Implementation approval"
            and re.search(r"^\| A \| Approve: start implementation \|$", prompt, re.M)):
        replies.append(f"{re.escape(presentation)} {questions[0][0]}: A")
    return re.fullmatch(MENTION + r" (?:" + "|".join(replies) + r")", body.strip()) is not None


def verify_approval(feature, github, evidence):
    """Verify the recorded approval's author, write access, unedited reply, reviewed revision, round and source.

    Like the installed check, the reviewed revision must precede the approval transition's parent, and the transition
    must be on the head's first-parent chain, before any check is derived or progress credited from them.
    A reply that an earlier ledger entry already cites is refused. A plain `@copilot approve` stays an inspection-only
    limitation: GitHub records when the reply was created but not when questions.md was published, and Git dates are
    self-asserted, so nothing here proves it followed the current presentation, and passing this check never
    authorizes work.
    """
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
            and isinstance(comment["body"], str)
            and comment["created_at"] and comment["created_at"] == comment["updated_at"],
            "Verify the original unedited human approval and current write access")
    head = pr["head"]["sha"]
    transition = sdd_gates.approved_commit(str(feature), head)
    drift = "Resolve approval transition, scope or design drift"
    require(transition and transition == approval["transition"] and str(feature) == approval["feature"]
            and sdd_gates.closing_issues(pr["body"]) == {int(feature.name.split("-")[0])}, drift)
    since_approval(transition, head)
    text = git("show", f"{transition}^:{feature}/questions.md")
    prompt = auto_continue.parse_ledger(text)["data"]
    ledger = auto_continue.parse_ledger(git("show", f"{transition}:{feature}/gates.md"))
    require(prompt["gate"] == "analyze" and prompt["status"] == "open"
            and prompt["revision"] == approval["reviewed"]
            and re.fullmatch("[0-9a-f]{40}", approval["reviewed"])
            and git("merge-base", approval["reviewed"], f"{transition}^") == approval["reviewed"]
            and ledger["approval_round"] == approval["round"]
            and ledger["data"]["approved_by"].lstrip("@") == user["login"]
            and ordinary.has_approval_source(ledger["history"][-1], approval["source"])
            and not any(ordinary.has_approval_source(entry, approval["source"]) for entry in ledger["history"][:-1]),
            "Verify the reviewed revision, approval round and decision source")
    require(approval_reply(comment["body"], text),
            "Verify the original unedited human approval and current write access")
    # Checked last: only a verified approval's drift may still keep the prefix before a refused integration.
    if sdd_gates.approval_drift(str(feature), head):
        raise Drift(drift, github, evidence)


def applicable_checks(feature, pr, evidence, rules, gate="published"):
    action = evidence["action"]
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    reviewed = evidence["approval"]["reviewed"]
    require(re.fullmatch("[0-9a-f]{40}", reviewed) and git("merge-base", head, base) == base,
            "Integrate the observed base before relying on checks")
    approved, approved_other = sdd_gates._task_blocks(task_text(reviewed, feature))
    current = task_text(head, feature)
    tasks = re.findall(r"^\s*- \[([ xX])\] (T[0-9]+)\b", current, re.M)
    ids = [task for _, task in tasks]
    first_open = next((i for i, (mark, _) in enumerate(tasks) if mark == " "), None)
    require(ids[:len(approved)] == list(approved) and len(set(ids)) == len(ids) and first_open is not None
            and ids[:first_open] == action["prerequisites"]
            and tasks[first_open][1] == action["task"], "Reconcile approved task order and prerequisite ticks")
    # Converge may only append tasks under new Convergence phases after approval; approval_drift is
    # membership-based, so reject unreviewed tasks and any other added or changed line here too.
    transition = task_text(evidence["approval"]["transition"], feature)
    require(sdd_gates._task_blocks(transition) == (approved, approved_other),
            "Reapprove tasks added before approval was recorded")
    found, other = sdd_gates._task_blocks(current)
    require(all(found[task] == approved[task] for task in approved)
            and other[:len(approved_other)] == approved_other
            and all(re.fullmatch(r"## Phase [1-9][0-9]*: Convergence", line) for line in other[len(approved_other):]),
            "Reconcile changed task wording or verification lines")

    # Include both sides of renames, even when the integration resolved a change back to the reviewed version.
    validation_tasks = {action["task"]}
    if gate == "pre-save":
        local = action["local"]
        pending = task_text(local, feature)
        unticked, count = re.subn(rf"(?m)^(\s*- )\[[xX]\]( {action['task']}\b)", r"\1[ ]\2", pending)
        require(count == 1 and unticked == current,
                "Verify the pending tick and unchanged approval")
        ranges = [(head, local)]
    else:
        validation_tasks.update(ids[:first_open])
        fork = git("merge-base", reviewed, base)
        ranges = [(fork, base), (reviewed, head), (base, head)]
    changed = set()
    for start, end in ranges:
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
        if rule["gate"] != gate or (targets and validation_tasks.isdisjoint(targets)):
            continue
        if not paths or any(p == name or name.startswith(p.rstrip("/") + "/") for p in paths for name in changed):
            required.append((rule["workflow"], rule["name"]))
    require(required and len(set(required)) == len(required), "Resolve missing or duplicate required checks")
    return required


def one_record(records, **keys):
    matches = [row for row in records if all(row[key] == value for key, value in keys.items())]
    require(len(matches) == 1, "Refresh missing or ambiguous validation runs, jobs and checks")
    return matches[0]


def validation_run_matches(run, pr, workflow, head=None, base=None):
    return (identifiers(run["id"], run["workflow_id"], run["run_attempt"], run["check_suite_id"], run["pr"])
            and run["workflow_id"] == workflow and run["event"] == "pull_request"
            and run["repository"] == pr["head"]["repo"]["full_name"] and run["pr"] == pr["number"]
            and run["head_branch"] == pr["head"]["ref"] and run["head_sha"] == (head or pr["head"]["sha"])
            and run["base_branch"] == pr["base"]["ref"] and run["base_sha"] == (base or pr["base"]["sha"]))


def latest_validation_run(host, pr, workflow):
    head, base = pr["head"], pr["base"]
    page = host.validation_runs(head["repo"]["full_name"], workflow, pr=pr["number"],
                                head_ref=head["ref"], head_sha=head["sha"], base_ref=base["ref"], base_sha=base["sha"])
    require(page is not None, "Verify current validation runs independently; inspect only")
    runs = rows(page, "workflow_runs")
    require(runs and all(validation_run_matches(run, pr, workflow) for run in runs)
            and len({run["id"] for run in runs}) == len(runs),
            "Verify the complete validation run listing for this PR and base")
    return latest_attempt(runs)


def latest_attempt(runs):
    try:
        starts = {run["id"]: auto_continue._stamp(run.get("run_started_at")) for run in runs}
    except (TypeError, ValueError):
        raise Stop("Verify the start time of every current validation attempt") from None
    require(len(set(starts.values())) == len(runs), "Resolve tied start times for current validation attempts")
    return max(runs, key=lambda run: starts[run["id"]])


def verify_validation(feature, github, evidence, rules, host):
    """Bind the newest applicable run and its current attempt before joining jobs and checks."""
    pr, validation = github["pr"], github["validation"]
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    runs = rows(validation, "runs")
    jobs = rows(validation, "jobs", count_key="jobs_total_count")
    checks = rows(validation, "checks", count_key="checks_total_count")
    policy = applicable_checks(feature, pr, evidence, rules)
    latest = {workflow: latest_validation_run(host, pr, workflow)
              for workflow in dict.fromkeys(workflow for workflow, _ in policy)}
    required, results = [], []
    for workflow, name in policy:
        run = one_record(runs, workflow_id=workflow)
        require(validation_run_matches(run, pr, workflow)
                and all(run[key] == latest[workflow][key]
                        for key in ("id", "run_attempt", "run_started_at", "check_suite_id", "status", "conclusion")),
                "Refresh validation results for the latest run and attempt on this PR and base")
        job = one_record(jobs, run_id=run["id"], name=name)
        check = one_record(checks, suite_id=run["check_suite_id"], name=name)
        require(identifiers(job["id"], job["run_id"], job["run_attempt"], job["check_id"],
                            check["id"], check["suite_id"], check["job_id"])
                and job["run_attempt"] == run["run_attempt"] and check["app"] == "github-actions"
                and job["check_id"] == check["id"] and check["job_id"] == job["id"]
                and all(row["status"] == "completed" and row["conclusion"] == "success"
                        for row in (run, job, check)), "Verify successful checks from the latest attempt")
        tested = check["head_sha"]
        require(tested == head or (re.fullmatch("[0-9a-f]{40}", tested)
                                   and ordinary.exact_merge(tested, base, head)),
                "Verify the tested revision and ordered merge parents")
        record = dict(origin=check["app"], workflow=workflow, run=run["id"], attempt=job["run_attempt"],
                      job=job["id"], check=check["id"], sha=tested)
        required.append(record)
        results.append(dict(record, latest_attempt=run["run_attempt"], result=check["conclusion"]))
    require(evidence["action"]["required"] == required and evidence["action"]["validation"] == results,
            "Refresh the complete required checks and their validation results")


INTRODUCING = "Verify introducing-commit validation independently; inspect only"


def introducing_checks(rules, task, commit, base):
    """Published rules for the task and inputs changed between its introducing commit and recorded base."""
    fork = git("merge-base", commit, base)
    changed = set()
    for start, end in ((fork, base), (fork, commit)):
        changed.update(git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                           "--name-only", "-z", start, end, "--").split("\0")[:-1])
    required = [(rule["workflow"], rule["name"]) for rule in rules
                if rule["gate"] == "published" and (not rule["tasks"] or task in rule["tasks"])
                and (not rule["paths"] or any(p == name or name.startswith(p.rstrip("/") + "/")
                                              for p in rule["paths"] for name in changed))]
    require(required and len(set(required)) == len(required), INTRODUCING)
    return required


def introducing_result(host, pr, workflow, name, commit, base):
    """Bind one job and check of the newest run for the introducing commit from the host's own reads."""
    page = host.introducing_validation(pr["head"]["repo"]["full_name"], workflow, pr=pr["number"],
                                       head_ref=pr["head"]["ref"], head_sha=commit,
                                       base_ref=pr["base"]["ref"], base_sha=base)
    require(isinstance(page, dict), INTRODUCING)
    runs = rows(page, "workflow_runs")
    jobs = rows(page, "jobs", count_key="jobs_total_count")
    checks = rows(page, "checks", count_key="checks_total_count")
    require(runs and all(validation_run_matches(run, pr, workflow, commit, base) for run in runs)
            and len({run["id"] for run in runs}) == len(runs), INTRODUCING)
    run = latest_attempt(runs)
    job = one_record(jobs, run_id=run["id"], name=name)
    check = one_record(checks, id=job["check_id"])
    tested = check["head_sha"]
    require(identifiers(job["id"], job["run_attempt"], check["id"], check["suite_id"], check["job_id"])
            and job["run_attempt"] == run["run_attempt"] and check["job_id"] == job["id"]
            and check["suite_id"] == run["check_suite_id"] and check["name"] == name
            and check["app"] == "github-actions" and isinstance(tested, str)
            and re.fullmatch("[0-9a-f]{40}", tested) is not None, INTRODUCING)
    require(ordinary.exact_merge(tested, base, commit) if tested != commit
            else git("merge-base", base, commit) == base, INTRODUCING)
    # GitHub can report a successful check while its run or job failed or is unfinished: credit only full agreement.
    unmet = [row for row in (check, job, run) if (row["status"], row["conclusion"]) != ("completed", "success")]
    result = "success"
    if unmet:
        state = unmet[0]["conclusion"] if unmet[0]["status"] == "completed" else unmet[0]["status"]
        result = str(state) if state and state != "success" else "unknown"
    return dict(origin=check["app"], workflow=workflow, run=run["id"], attempt=job["run_attempt"],
                latest_attempt=run["run_attempt"], job=job["id"], check=check["id"], sha=tested, base=base,
                result=result)


def verify_transitions(feature, github, evidence, rules, host):
    """Credit introducing-commit results only as the host itself observes them; the child binds the commits.

    After a base integration the host refuses, transitions known to follow it are not read (beyond): a later
    result that is unavailable, changed or malformed can't erase that prefix, and nothing from the integration
    onward is credited. host_progress applies the same cutoff.
    """
    pr = github["pr"]
    try:
        _, _, later = walk(feature, evidence)
    except (Stop, ordinary.Stop, *INCOMPLETE):
        later = set()
    for transition in evidence["checkpoint"]["transitions"]:
        if beyond(transition, later):
            continue
        records = transition.get("validation")
        if not records:
            continue
        require(isinstance(records, list) and all(isinstance(record, dict) for record in records)
                and len({record.get("base") for record in records}) == 1, INTRODUCING)
        commit, base = transition["commit"], records[0]["base"]
        require(all(isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha) for sha in (commit, base))
                and isinstance(transition["task"], str), INTRODUCING)
        observed = [introducing_result(host, pr, workflow, name, commit, base)
                    for workflow, name in introducing_checks(rules, transition["task"], commit, base)]
        require(records == observed, INTRODUCING)


def rejection(feature, sha, parents, base):
    """The host's own reason to refuse a first-parent merge, or None for the exact clean merge of a base commit
    that leaves the feature unchanged."""
    if not (len(parents) == 2 and git("merge-base", parents[1], base) == parents[1]
            and not git("diff", "--no-ext-diff", "--no-textconv", "--name-only", parents[0], sha, "--", str(feature))):
        return "Reconcile a merge outside the observed base history"
    expected = ordinary.merged_tree(*parents)
    if expected is None:
        return "Await maintainer reconciliation of the conflicted base integration"
    if ordinary.parents(sha) != parents or git("rev-parse", sha + "^{tree}") != expected:
        return "Reconcile a base integration that differs from its clean merge"
    return None


def since_approval(transition, head):
    """First-parent commits after the approval transition through head, oldest first, each with its parents.

    Like the installed history, the transition must be on the head's first-parent chain: one reachable only through
    a merge parent is refused, never prepended to that chain.
    """
    rows = [row.split() for row in git("rev-list", "--first-parent", "--parents", "--reverse", "--max-count=257",
                                       f"{transition}..{head}").splitlines()]
    require(len(rows) <= 256 and (rows[0][1:2] if rows else [head]) == [transition],
            "Reconcile complete approval and launch history")
    return rows


def walk(feature, evidence):
    """First-parent commits since approval before the host's first refused base integration, its reason, and the
    commits known to follow from that integration onward.

    The transition must be on the head's first-parent chain (since_approval). Every merge, the approval transition
    included, must be the host's own accepted base integration; the walk stops before the first one it refuses, so a
    refused transition leaves no commits.
    """
    action = evidence["action"]
    head, transition = action["head"]["sha"], ordinary.revision(evidence["approval"]["transition"])
    rows = since_approval(transition, head)
    parents = git("show", "-s", "--format=%P", transition).split()
    if len(parents) > 1:
        refused = rejection(feature, transition, parents, action["base"]["sha"])
        if refused:
            return [], refused, {transition, *(row[0] for row in rows)}
    commits = [transition]
    for index, (sha, *parents) in enumerate(rows):
        if len(parents) > 1:
            refused = rejection(feature, sha, parents, action["base"]["sha"])
            if refused:
                return commits, refused, {row[0] for row in rows[index:]}
        commits.append(sha)
    return commits, None, set()


def beyond(transition, later):
    """Whether a transition record is known to follow the host's refused integration: never read nor credited.

    A record whose commit is missing or unknown is not known to follow it, so it must still be well formed.
    """
    return isinstance(transition, dict) and isinstance(transition.get("commit"), str) and transition["commit"] in later


def host_progress(feature, evidence, prefix=False):
    """Split tasks ticked at the PR head by host-verified validation of the commit that introduced each tick.

    Only the tasks ticked before the host's first refused base integration can count (walk). With prefix,
    return that prefix; otherwise raise Rejected with it, whatever the installed check reports. Return None
    if the host can't establish either, so a caller never falls back to supplied claims; a refused approval
    transition leaves no prefix, so none of its task state counts.
    """
    action = evidence["action"]
    try:
        transition = evidence["approval"]["transition"]
        commits, refused, later = walk(feature, evidence)
        # The same cutoff as verify_transitions: a known later record can't erase the prefix, any other must match.
        transitions = [item for item in evidence["checkpoint"]["transitions"] if not beyond(item, later)]
        ticked, introduced, states = set(), {}, {}
        for sha in commits:
            states = ordinary.tasks(task_text(sha, feature))
            current = {task for task, (_, done) in states.items() if done}
            if sha != transition:
                introduced.update(dict.fromkeys(current - ticked, sha))
            ticked = current
        result = {key: [] for key in PROGRESS} if commits else None
        for task in states:
            if task in ticked:
                # Like the child's credit, only the one successful transition of the introducing commit counts.
                records = [item for item in transitions
                           if (item["task"], item["commit"]) == (task, introduced.get(task))]
                proven = (len(records) == 1 and records[0].get("result") == "success"
                          and ordinary.tested(records[0].get("validation"), introduced[task], action["base"]["sha"]))
                result["confirmed" if proven else "unproven"].append(task)
    except (Stop, ordinary.Stop, *INCOMPLETE):
        return None
    if refused and not prefix:
        raise Rejected(refused, result)
    return result


def credit(report, claims, progress):
    """Keep the installed check's facts only where the host's own reads agree; never copy its claims."""
    if any(claims.get(key) != report[key] for key in ("local", "head", "base")):
        return
    if progress is not None and all(claims.get(key) == progress[key] for key in PROGRESS):
        ordinary.observe(report, "host-read history and introducing-commit validation", **progress)
    if report["local"] != report["head"] and claims.get("pending") == [report["local"]]:
        ordinary.observe(report, "local Git", pending=[report["local"]])


def verify_relays(feature, assignment, github, policy):
    sources = github["relays"]
    require(isinstance(sources, list) and len(sources) <= auto_continue.CAP, "Check the automatic request limit")
    earlier, projected = [], []
    caller = assignment["caller"]
    runs = rows(github["runs"], "workflow_runs")
    for index, source in enumerate(sources, 1):
        comment = source["comment"]
        author = comment["user"]
        access = github["relay_access"].get(author["login"])
        trusted = auto_continue.comment_trust(
            lambda login: bool(access and access["user"]["login"] == login
                               and identifiers(access["user"]["id"], author["id"])
                               and access["user"]["id"] == author["id"]
                               and access["permission"] in auto_continue.WRITE_ROLES))
        markers = auto_continue.relays([comment], trusted)
        require(len(markers) == 1 and identifiers(comment["id"])
                and comment["created_at"] and comment["created_at"] == comment["updated_at"],
                "Verify the original trusted continuation request")
        marker = markers[0]
        sha = source["sha"]
        require(re.fullmatch("[0-9a-f]{40}", sha) and git("merge-base", sha, caller["launch"]) == sha
                and git("merge-base", assignment["approval"], sha) == assignment["approval"],
                "Verify the checkpoint for each continuation request")
        ledger = auto_continue.parse_ledger(git("show", f"{sha}:{feature}/gates.md"),
                                            task_text(sha, feature))
        after = int(marker["after"])
        previous = one_record(runs, id=after)
        require(copilot_run_scope(previous, caller) and previous["status"] == "completed",
                "Verify the preceding Copilot session")
        decision = auto_continue.after_session(ledger, previous, earlier, datetime.now(timezone.utc))
        require(decision["action"] == "relay" and decision["session"] == index == int(marker["session"])
                and ledger["approval_round"] == assignment["round"] == int(marker["approval"])
                and ledger["tasks_done"] == int(marker["tasks"]) and ledger["converge_passes"] == int(marker["passes"]),
                "Reconcile continuation requests with actual checkpoint progress")
        if source["run"] is not None:
            started = one_record(runs, id=source["run"])
            require(copilot_run_scope(started, caller) and started["head_sha"] == sha
                    and identifiers(source["run"], started["id"], started["run_attempt"], source.get("run_attempt"))
                    and started["run_attempt"] == source["run_attempt"],
                    "Verify the automatic session launch and attempt")
        else:
            require(source.get("run_attempt") is None, "Verify the automatic session launch and attempt")
        earlier.append(marker)
        projected.append(dict(approval=assignment["round"], after=after, run=source["run"],
                              tasks=ledger["tasks_done"], passes=ledger["converge_passes"]))
    automatic = assignment["relay_id"] is not None
    require(policy["relays"] == projected and policy["automatic"] is automatic
            and (not automatic or (sources and sources[-1]["comment"]["id"] == assignment["relay_id"]
                                   and projected[-1]["run"] == caller["run"])),
            "Reconcile the automatic request with the current host assignment")


def verify_limits(feature, assignment, evidence):
    writer = assignment["caller"]
    tasks = task_text(writer["launch"], feature)
    scope = []
    for line in tasks.splitlines():
        if scope and gates.SECTION_RE.match(line):
            break
        task = gates.TASK_RE.match(line)
        if task and task[1] == " ":
            scope.append(task[2])
    require(scope and scope[:gates.MAX_SESSION_TASKS] == evidence["session"]["scope"],
            "Reconcile the original phase and bounded task scope")
    start, _ = gates.session_start(os.environ)
    limit = os.environ.get(gates.SESSION_LIMIT_ENV, str(gates.DEFAULT_SESSION_MINUTES))
    now = time.time()
    require(start == str(writer["start"]) and writer["start"] <= now and limit.isdecimal()
            and 0 < int(limit) <= gates.DEFAULT_SESSION_MINUTES, "Verify the original cloud setup timer")
    budget = gates.session_budget({gates.SESSION_START_ENV: start, gates.SESSION_LIMIT_ENV: limit}, now)
    require(budget["limited"] and now < writer["start"] + int(limit) * 60
            and (evidence["action"]["event"] == "save" or not budget["stop"]),
            "Preserve the shutdown reserve and session limit", "agent")


def observe_local(report):
    local = git("rev-parse", "HEAD")
    if report["local"] not in (None, local):
        withdraw(report, "pending", *PROGRESS)
    ordinary.observe(report, "local Git", local=local,
                     unfinished=bool(git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none")))
    if report["pending"] and report["unfinished"]:
        withdraw(report, "pending")


def refresh_local(report):
    """Refresh local Git, or withdraw every fact that rests on the earlier local read."""
    try:
        observe_local(report)
    except (Stop, ordinary.Stop, *INCOMPLETE):
        withdraw(report, "local", "unfinished", "pending", *PROGRESS)
        raise


def frozen(value):
    """Detach a host read from the publisher's records, so later host calls can't change what was checked."""
    return json.loads(json.dumps(value, allow_nan=False))


def collect(feature, host, report, request=None):
    """Verify the host's own reads; request (event, task) marks the first read, before any agreement exists."""
    try:
        assignment = frozen(host.assignment()) if host is not None else None
        require(assignment, "Native host binding unavailable; inspect only")
        github = frozen(host.github())
        evidence = frozen(host.observations())
    except (Stop, *INCOMPLETE):
        if request is None:
            # Without its final reads nothing re-proves progress or pending work, but local Git is still current.
            withdraw(report, *PROGRESS, *(["pending"] if report["pending"] else []))
            with contextlib.suppress(Stop, ordinary.Stop, *INCOMPLETE):
                refresh_local(report)
        raise
    refresh_local(report)
    pending = report["pending"]

    def verify_pending(rules):
        action = evidence["action"]
        required = applicable_checks(feature, github["pr"], evidence, rules, "pre-save")
        expected = [dict(workflow=workflow, name=name, task=action["task"], sha=action["local"], result="success")
                    for workflow, name in required]
        checks = host.local_checks()
        require(checks == expected == action["pre_save"] and all(identifiers(c["workflow"]) for c in checks),
                "Verify all publisher tests on the exact pending commit")
        if pending == [action["local"]]:
            ordinary.observe(report, "local Git and exact-commit publisher tests", pending=pending)

    def verify_history(earlier, rules):
        verify_transitions(feature, github, evidence, rules, host)
        if earlier["confirmed"] is not None and host_progress(feature, evidence) == earlier:
            ordinary.observe(report, "host-read history and introducing-commit validation", **earlier)

    try:
        verify_writer(assignment, github, evidence, report)
    except (Stop, *INCOMPLETE):
        # Losing the writer doesn't contradict tested progress or pending work, but these same final reads still can.
        claimed, local = bool(report["pending"]), report["local"]
        earlier = {key: report[key] for key in PROGRESS}
        withdraw(report, *PROGRESS, *(["pending"] if claimed else []))
        with contextlib.suppress(Stop, ordinary.Stop, *INCOMPLETE):
            refresh_local(report)
            require(report["local"] == local, "Reconcile local work")
            verify_approval(feature, github, evidence)
            rules = frozen(host.validation_policy())
            if earlier["confirmed"] is not None:
                verify_history(earlier, rules)
            elif request is not None:
                recover(feature, host, request, assignment, github, evidence, rules, report)
            if claimed:
                require(pending == [report["local"]] and not report["unfinished"], "Reconcile local work")
                verify_pending(rules)
        raise
    earlier = {key: report[key] for key in PROGRESS}
    withdraw(report, *PROGRESS, *(["pending"] if pending else []))
    verify_approval(feature, github, evidence)
    rules = frozen(host.validation_policy())

    try:
        verify_validation(feature, github, evidence, rules, host)
    except (Stop, *INCOMPLETE):
        # The head's own checks don't contradict earlier tasks or a tested pending commit: keep what still holds.
        # A first read has no earlier agreement, so it re-proves the checkpoint facts as a refusal does, but only
        # when the approved tasks and their required checks hold and just the head's own results refuse.
        with contextlib.suppress(Stop, ordinary.Stop, *INCOMPLETE):
            if request is not None:
                applicable_checks(feature, github["pr"], evidence, rules)
                recover(feature, host, request, assignment, github, evidence, rules, report)
            else:
                verify_history(earlier, rules)
            if pending:
                verify_pending(rules)
        raise
    verify_history(earlier, rules)
    if evidence["action"]["event"] == "save":
        verify_pending(rules)
    verify_relays(feature, assignment, github, evidence["policy"])
    verify_limits(feature, assignment, evidence)
    # The child and the final comparison see these detached reads, never records the publisher can still change.
    snapshot = json.dumps([assignment, github, rules, {k: v for k, v in evidence.items() if k != "readings"}],
                          sort_keys=True, allow_nan=False)
    return evidence, snapshot


def contains(outer, inner):
    return outer == inner or outer in inner.parents


def trusted_dependencies():
    """Every host verifier module must name a file in the host's own distribution, outside the checkout.

    As in reusable, each entry must be a plain module under a plain name, read through its own attributes and never
    its hooks; any other entry is refused. Those paths are the modules' own claims: this catches a mismatched load,
    while origin rests on the trusted launch.
    """
    checkout = Path(git("rev-parse", "--show-toplevel")).resolve()
    distribution = Path(__file__).resolve().parents[2]
    entries = list(sys.modules.items())
    require(all(type(name) is str for name, _ in entries), UNTRUSTED)
    required = (sys.modules[__name__], auto_continue, sdd_gates, gates, ordinary)
    loaded = [module for name, module in entries if name.split(".")[0] == "tooling"]
    require(all(type(module) is types.ModuleType for module in (*required, *loaded)), UNTRUSTED)
    paths = [vars(module).get("__file__") for module in required]
    paths += [path for path in (vars(module).get("__file__") for module in loaded) if path is not None]
    require(all(type(path) is str for path in paths)
            and not contains(checkout, distribution) and not contains(distribution, checkout)
            and all(contains(distribution, Path(path).resolve()) and not contains(checkout, Path(path).resolve())
                    for path in paths),
            UNTRUSTED)


def trusted_verifier(host, private):
    """Copy verifier bytes from a trusted root outside the checkout; never run checkout code.

    The provider's digests are not their own proof: each file must match the host's own trusted
    distribution copy, which Spec Kit sync installs byte for byte.
    """
    source = host.verifier()
    require(isinstance(source, dict) and source.keys() == {"root", "digests"}
            and isinstance(source["root"], str) and isinstance(source["digests"], dict)
            and source["digests"].keys() == {str(path) for path in VERIFIER},
            "Verify the trusted verifier source; inspect only")
    root, checkout = Path(source["root"]), Path(git("rev-parse", "--show-toplevel")).resolve()
    loaded = [Path(module.__file__).resolve() for module in (sys.modules[__name__], auto_continue, sdd_gates)]
    require(root.is_absolute() and root.resolve() == root
            and not any(contains(checkout, path) or contains(path, checkout) for path in (root, *loaded)),
            "Load the host and verifier outside the inspected checkout; inspect only")
    for path, module in zip(VERIFIER, (ordinary, gates)):
        origin = root / path
        require(not origin.is_symlink() and origin.resolve() == origin and origin.is_file(),
                "Verify the trusted verifier source; inspect only")
        data = origin.read_bytes()
        expected = hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
        require(source["digests"][str(path)] == expected == hashlib.sha256(data).hexdigest(),
                "Verify the approved verifier digests; inspect only")
        (private / path.name).write_bytes(data)
    return private / INSTALLED.name


def installed_resume(feature, evidence, task=None, verifier=None):
    require(verifier is not None, "Verify the trusted verifier source; inspect only")
    env = {key: os.environ[key] for key in ("PATH", "SDD_SESSION_START", "COPILOT_AGENT_TIMEOUT_MIN")
           if key in os.environ}
    command = ["resume"] if task is None else [evidence["action"]["event"], "--task", task]
    return subprocess.run([sys.executable, "-EsB", verifier, *command, "--feature-dir", feature, "--format", "json"],
                          input=json.dumps(evidence), capture_output=True, text=True, timeout=15, env=env)


def refusal(child, event):
    """Return the installed check's own first blocker and report; any other output stays a maintainer stop."""
    try:
        report = json.loads(child.stdout)
    except ValueError:
        report = None
    if (child.returncode == 1 and isinstance(report, dict) and report.get("event") == event
            and report.get("result") == "stop" and report.get("actor") in ("agent", "maintainer")
            and isinstance(report.get("reason"), str) and report["reason"].strip() and report["reason"].isprintable()):
        return Stop(report["reason"], report["actor"]), report
    return Stop("Installed check refused; inspect current status"), None


def installed(feature, host, task, evidence):
    with tempfile.TemporaryDirectory() as private:
        return installed_resume(feature, evidence, task, trusted_verifier(host, Path(private)))


def keep_prefix(feature, evidence, child, event, report):
    """Keep only the prefix both the refusing installed check and the host's own history verify."""
    stop, claims = refusal(child, event)
    if claims is not None:
        credit(report, claims, host_progress(feature, evidence, prefix=True))
    return stop


def recover(feature, host, request, assignment, github, evidence, rules, report):
    """A first-read stop has no earlier agreement to recheck: re-prove the checkpoint facts as a refusal does.

    The writer or validation stop and its empty scope stand. Keep only the host's own matching revisions and the
    progress that both the installed check and the host's history verify; claimed pending work needs the
    publisher's own tests.
    """
    event, task = request
    sides = ("head", "base")
    if not all(tracked(assignment["caller"]["repository"], github, evidence, side) for side in sides):
        withdraw(report, *sides, "pending")
        return
    ordinary.observe(report, "GitHub PR and matching remote-tracking refs",
                     **{side: github["pr"][side]["sha"] for side in sides})
    if report["local"] == report["head"]:
        ordinary.observe(report, "local Git", pending=[])
    action = evidence["action"]
    require(action["event"] == event and (event == "resume" or task == action["task"]),
            "Match the requested event and task")
    verify_transitions(feature, github, evidence, rules, host)
    child = installed(feature, host, task, evidence)
    if child.returncode != 0:
        _, claims = refusal(child, event)
        progress = host_progress(feature, evidence, prefix=True)
    else:
        claims = json.loads(child.stdout)
        try:
            progress = host_progress(feature, evidence)
        except Rejected as refused:
            progress = refused.progress
    if isinstance(claims, dict) and claims.get("event") == event:
        credit(report, dict(claims, pending=None), progress)


def resume(feature: Path, host: Publisher | None = None) -> dict:
    return verify(feature, host, "resume", None)


def before(feature: Path, task: str, host: Publisher | None = None) -> dict:
    return verify(feature, host, "before", task)


def save(feature: Path, task: str, host: Publisher | None = None) -> dict:
    return verify(feature, host, "save", task)


def verify(feature, host, event, task):
    """Check around one installed invocation. The result is not a reusable grant."""
    report = dict(event=event, result="stop", actor="maintainer", task=None, scope=[],
                  **dict.fromkeys(ordinary.FACTS), observed={})
    try:
        check(feature, host, event, task, report)
    except (Stop, ordinary.Stop) as exc:
        report.update(reason=str(exc), actor=exc.actor)
    except INCOMPLETE:
        report.update(reason="Refresh incomplete host, GitHub or installed observations")
    report["unknown"] = [key for key in ordinary.FACTS if report[key] is None]
    report["unavailable"] = {key: "Not observed: " + report["reason"] for key in report["unknown"]}
    return report


def check(feature, host, event, task, report):
    """Fill the report from the host's own reads; only a complete pass changes its result, task or scope."""
    require(re.fullmatch(r"specs/[0-9]{3,}-[a-z0-9-]+", str(feature))
            and feature.resolve() == feature.absolute()
            and all(not (feature / name).is_symlink() for name in (*sdd_gates.APPROVED_ARTIFACTS, "gates.md")),
            "Use a regular feature directory in the checkout")
    require(host is not None, "Native host binding unavailable; inspect only")
    # The reused ordinary approval history runs Git from PATH: only the independently trusted Git may answer it.
    selected, (trusted, _) = shutil.which("git"), ordinary.trusted_git()
    require(selected is not None and Path(selected).resolve() == Path(trusted).resolve(),
            "Run Git from outside the inspected checkout; inspect only")
    trusted_dependencies()
    try:
        evidence, first = collect(feature, host, report, (event, task))
    except Drift as drift:
        # The refusal and its empty scope stand; both checks may only agree on the prefix before a refused integration.
        with contextlib.suppress(Stop, ordinary.Stop, *INCOMPLETE):
            action = drift.evidence["action"]
            require(action["event"] == event and (event == "resume" or task == action["task"]),
                    "Match the requested event and task")
            verify_transitions(feature, drift.github, drift.evidence, frozen(host.validation_policy()), host)
            child = installed(feature, host, task, drift.evidence)
            if child.returncode != 0:
                keep_prefix(feature, drift.evidence, child, event, report)
        raise
    action = evidence["action"]
    require(action["event"] == event and (event == "resume" or task == action["task"]),
            "Match the requested event and task")
    child = installed(feature, host, task, evidence)
    if child.returncode != 0:
        raise keep_prefix(feature, evidence, child, event, report)
    try:
        progress = host_progress(feature, evidence)
    except Rejected as refused:
        # Even a successful installed check can't pass a merge the host refuses: keep only the prefix both verify.
        with contextlib.suppress(ValueError):
            claims = json.loads(child.stdout)
            if isinstance(claims, dict) and claims.get("event") == event:
                credit(report, claims, refused.progress)
        raise
    claims = json.loads(child.stdout)
    current = task_text(action["head"]["sha"], feature)
    confirmed = re.findall(r"^\s*- \[[xX]\] (T[0-9]+)\b", current, re.M)
    remaining = [task for task in evidence["session"]["scope"] if task not in confirmed]
    saving = event == "save"
    require(claims["event"] == event and claims["result"] == ("preservable" if saving else "consistent")
            and claims["confirmed"] == confirmed and claims["unproven"] == []
            and remaining and action["task"] == remaining[0]
            and claims["scope"] == ([] if saving else remaining)
            and claims["task"] == (None if saving else action["task"])
            and claims["pending"] == ([action["local"]] if saving else [])
            and claims["local"] == action["local"] and claims["unfinished"] is False
            and claims["head"] == action["head"]["sha"] and claims["base"] == action["base"]["sha"],
            "Reconcile the installed result with the requested task, scope and revisions")
    credit(report, claims, progress)
    require(report["confirmed"] == confirmed,
            "Reconcile the installed result with the requested task, scope and revisions")
    _, final = collect(feature, host, report)
    require(first == final and report["confirmed"] == confirmed and report["unproven"] == [],
            "Refresh changed observations before acting")
    if saving:
        report.update(result="preservable", actor="agent", commit=action["local"],
                      reason="Confirm remote inclusion after one fast-forward")
    else:
        report.update(result="consistent", actor="agent", task=remaining[0], scope=remaining,
                      reason="Ordinary checks agree")

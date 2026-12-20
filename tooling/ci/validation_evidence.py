"""Read-only, attempt-specific proof for the template's CI checks."""

from dataclasses import astuple, dataclass, replace
from datetime import datetime
import hashlib
import json
import re
from urllib.parse import urlencode


CI = ".github/workflows/ci.yml"
READY = ".github/workflows/ci-ready.yml"
HARNESS = "Harness checks"
DEPENDENCY = "Dependency review"
PROJECT = "Project checks"
PREPARE = "Project preparation"
EXECUTE = "Project execution"
ROUTE = "Determine validation owner"
UNIT = "Unit tests (gate ledger, SDD gates, action pins, agent rules)"
LOCKS = "Check that agentic workflow lock files are up to date"
REVIEW = "Review dependency changes"
SUITES = ("latency", "duration")
DRIVER_STEPS = {"latency": "Build and test", "duration": "Duration suite"}
# Reviewed suite source, complete method count and per-case observation inventory.
INVENTORIES = {
    "latency": ("ccc242d915f7653657659e9d619ee91fd8476770a7ec8aedbd179821ac776eb8", 111,
                "0085a8211e4f2021acf575740b17536a1c2b5e41afac0d8046019077b38a6fce"),
    "duration": ("70b6694f1796bdc6ae83ca3877de3215908eaef52e22051c023dc4f2e6308f87", 110,
                 "51e8995cf0ff0b63752a4de026854a9699fb99c66be7d32a6c7cdaa82d8e9b77"),
}
OUTCOMES = {"success": "successful", "failure": "failed", "timed_out": "failed",
            "cancelled": "cancelled", "skipped": "skipped"}


def positive(n):
    if type(n) is not int or n <= 0:
        raise ValueError("Invalid validation identifier")
    return n


@dataclass(frozen=True)
class Target:
    repo_id: int
    number: int
    branch: str
    head: str
    base: str
    commit: str
    tree: str
    event: str
    ready_event: int | None
    draft: bool = False
    head_repo_id: int | None = None

    @property
    def binding(self):
        # The immutable tree covers all files; the base pins policy and suite definitions.
        return hashlib.sha256(json.dumps([astuple(self), INVENTORIES]).encode()).hexdigest()


@dataclass(frozen=True)
class Attempt:
    target: Target
    run_id: int
    attempt: int
    jobs: tuple[int, ...]
    suites: tuple[str, ...]
    started: bool
    passed: bool


@dataclass(frozen=True)
class Check:
    name: str
    environment: str
    tier: str
    scope: tuple[str, ...]
    head: str
    commit: str | None
    tree: str | None
    base: str | None
    outcome: str
    freshness: str
    remaining: str
    started: bool = False
    run_id: int | None = None
    attempt: int | None = None
    job_id: int | None = None

    @property
    def link(self):
        if self.run_id is None:
            return None
        path = f"actions/runs/{self.run_id}"
        return path + (f"/job/{self.job_id}" if self.job_id else f"/attempts/{self.attempt}")


def _unique_fields(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("Duplicate observation field")
    return row


def workspace(history, head):
    """At most the last report per workspace. Never accept a URL or a remote result."""
    reports = {}
    for line in ("\n" + history).partition("\n## History\n")[2].split("\n"):
        if line.startswith("## "):
            break
        if len(line) > 1024 or not (match := re.fullmatch(r"- \d{4}-\d\d-\d\d — validation: (.+)", line)):
            continue
        try:
            row = json.loads(match[1], object_pairs_hook=_unique_fields)
            if (not isinstance(row, dict)
                    or set(row) != {"environment", "head", "commit", "suites", "outcome"}
                    or row["environment"] not in ("local", "restored")
                    or row["outcome"] not in (*OUTCOMES.values(), "pending", "unavailable")
                    or not all(re.fullmatch("[a-f0-9]{40}", row[key]) for key in ("head", "commit"))
                    or not isinstance(row["suites"], list)
                    or tuple(row["suites"]) not in (("latency",), ("duration",), SUITES)):
                continue
        except (TypeError, ValueError, RecursionError):
            continue
        env = row["environment"]
        reports[env] = Check(PROJECT, env, "advisory", tuple(row["suites"]), row["head"], row["commit"],
                             None, None, row["outcome"], "advisory" if row["head"] == head else "stale",
                             "verify remote CI")
    return tuple(reports.values())


def _job(jobs, name, run):
    job, = [j for j in jobs if j["name"] == name]
    positive(job["id"])
    if (positive(job["run_id"]) != positive(run["id"])
            or positive(job["run_attempt"]) != positive(run["run_attempt"])
            or job["head_sha"] != run["head_sha"]):
        raise ValueError("Mixed validation attempts")
    return job


def _step(job, name, *, started=False):
    steps = [s for s in (job.get("steps") or []) if s["name"] == name]
    if len(steps) != 1:
        return False
    step = steps[0]
    if started:
        return (job["status"] in ("in_progress", "completed") and job["conclusion"] != "skipped"
                and (step["status"] == "in_progress" or step["status"] == "completed"
                     and step["conclusion"] in ("success", "failure")))
    return step["status"] == "completed" and step["conclusion"] == "success"


def _success(job):
    return job["status"] == "completed" and job["conclusion"] == "success"


def _digest(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def proof(binding, run, job_id, suite):
    return _digest("validation-v2", binding, run["path"], positive(run["id"]), positive(run["run_attempt"]),
                   positive(job_id), suite, DRIVER_STEPS[suite], INVENTORIES[suite])


def _unique_marker(job, prefix, value):
    return ([s["name"] for s in job.get("steps") or [] if s["name"].startswith(prefix)] == [prefix + value]
            and _step(job, prefix + value))


def completed_suites(target, run, execution):
    if checkout_freshness(target, execution) != "current":
        return ()
    return tuple(s for s in SUITES if _step(execution, DRIVER_STEPS[s]) and _unique_marker(
        execution, f"Suite proof {s} ", proof(target.binding, run, execution["id"], s)))


def confirmation(target, run, jobs, tier):
    """The final job is still running. Verify only real, completed prerequisites here."""
    prep, execution, final = (_job(jobs, name, run) for name in (PREPARE, EXECUTE, PROJECT))
    focused = tier == "focused"
    relevant = [j for j in jobs if j["name"] in (PREPARE, EXECUTE, PROJECT, ROUTE, HARNESS, DEPENDENCY)]
    if (len({positive(j["id"]) for j in relevant}) != len(relevant) or not prerequisites(run, jobs)
            or tier not in ("focused", "full") or not _success(prep) or not _success(execution)
            or not _step(prep, "Bind validation target")
            or not _unique_marker(prep, "Prepared target ", f"{target.binding} {tier}")
            or completed_suites(target, run, execution) != (SUITES[:1] if focused else SUITES)
            or focused and (not target.draft or run["run_attempt"] != 1 or run["path"] != CI
                            or [_outcome(s) for s in execution["steps"]
                                if s["name"] == DRIVER_STEPS["duration"]] != ["skipped"])):
        raise ValueError("Incomplete driver evidence. Re-run all jobs")
    return _digest("confirmed-v2", target.binding, run["path"], run["id"], run["run_attempt"],
                   prep["id"], execution["id"], final["id"], tier)


def confirmed(target, run, jobs, tier):
    try:
        marker = confirmation(target, run, jobs, tier)
        final = _job(jobs, PROJECT, run)
        return (_success(final) and _step(final, "Confirm current validation target")
                and _unique_marker(final, "Confirmed execution ", marker))
    except (KeyError, TypeError, ValueError):
        return False


def prerequisites(run, jobs):
    if run["path"] == READY:
        try:
            route = _job(jobs, ROUTE, run)
            if (not _success(route) or not _step(route, "Check readiness ownership")
                    or sum(j["id"] == route["id"] for j in jobs) != 1):
                return False
        except (KeyError, TypeError, ValueError):
            return False
    harness, dependency = (_job(jobs, n, run) for n in (HARNESS, DEPENDENCY))
    if harness["id"] == dependency["id"]:
        raise ValueError("Conflicting job IDs")
    applicable = run["event"] in ("pull_request", "workflow_dispatch")
    return (_success(harness) and _step(harness, UNIT) and _step(harness, LOCKS)
            and _success(dependency) and (not applicable or _step(dependency, REVIEW))
            and (run["event"] != "workflow_dispatch"
                 or _step(dependency, "Resolve workflow-dispatch pull request refs")))


def checkout_freshness(target, project):
    marker = f"Validation target {target.binding}"
    if any(s["name"].startswith("Validation target ") and s["name"] != marker
           for s in (project.get("steps") or [])):
        return "stale"
    if _step(project, "Verify project checkout") and _step(project, marker):
        return "current"
    return "unavailable"


def dispatch_checkout(api, handoff, run, project):
    """Bind a tracked start to the tested head without waiting for the suites to finish."""
    if run.get("display_title") != f"sdd-ci-merge-{handoff.head}":
        return False
    commit = api.request([f"repos/{api.repo}/git/commits/{handoff.head}"])
    tree = commit["tree"]["sha"]
    if commit["sha"] != handoff.head or not re.fullmatch("[0-9a-f]{40}", tree):
        return False
    target = Target(handoff.repo_id, handoff.number, handoff.branch, handoff.head, handoff.base,
                    handoff.head, tree, "workflow_dispatch", handoff.event.id)
    return checkout_freshness(target, project) == "current"


def inspect_jobs(target, run, jobs):
    harness, dependency, project = (_job(jobs, name, run) for name in (HARNESS, DEPENDENCY, EXECUTE))
    ids = tuple(_job(jobs, n, run)["id"] for n in (HARNESS, DEPENDENCY, PREPARE, EXECUTE, PROJECT))
    if len(set(ids)) != len(ids):
        raise ValueError("Conflicting job IDs")
    checkout = checkout_freshness(target, project) == "current"
    started = (checkout and _step(harness, UNIT, started=True)
               and (target.event not in ("pull_request", "workflow_dispatch")
                    or _step(dependency, REVIEW, started=True))
               and _step(project, "Build and test", started=True))
    suites = completed_suites(target, run, project)
    passed = not target.draft and started and _success(run) and confirmed(target, run, jobs, "full")
    return Attempt(target, run["id"], run["run_attempt"], ids, suites, started, passed)


def _verified_jobs(api, target, run, reserved_id):
    """Check a selected run against an independently resolved live target and reviewed source."""
    def get(path):
        return api.request([f"repos/{api.repo}/{path}"])

    path = run["path"]
    run_id, attempt = positive(run["id"]), positive(run["run_attempt"])
    if (path not in (CI, READY) or run["event"] != target.event
            or path == READY and target.event != "pull_request"
            or positive(run["repository"]["id"]) != positive(target.repo_id)
            or run["head_sha"] != target.head or run["head_branch"] != target.branch
            or run["display_title"] != f"sdd-ci-merge-{target.commit}"
            or not all(re.fullmatch("[0-9a-f]{40}", s) for s in
                       (target.commit, target.base, target.head, target.tree))):
        raise ValueError("Wrong CI target")
    if reserved_id is not None and (positive(reserved_id) != run_id or target.event != "workflow_dispatch"):
        raise ValueError("Wrong dispatch receipt")
    if target.event == "pull_request":
        links = [positive(p["number"]) for p in run["pull_requests"]]
        fork = target.head_repo_id is not None and target.head_repo_id != target.repo_id
        if fork and positive(run["head_repository"]["id"]) != positive(target.head_repo_id):
            raise ValueError("Wrong fork")
        if (links or not fork) and links != [positive(target.number)]:
            raise ValueError("Ambiguous PR association")
    elif target.event not in ("workflow_dispatch", "merge_group", "push") or target.head != target.commit:
        raise ValueError("Unknown validation event or checkout")

    workflow = get("actions/workflows/" + path.split("/")[-1])
    if (workflow["state"] != "active" or workflow["path"] != path
            or positive(workflow["id"]) != positive(run["workflow_id"])):
        raise ValueError("Unknown workflow")
    source, trusted = (get(f"contents/{path}?ref={ref}") for ref in (target.commit, target.base))
    if (source["type"] != "file" or trusted["type"] != "file" or source["sha"] != trusted["sha"]
            or not re.fullmatch("[0-9a-f]{40}", trusted["sha"])):
        raise ValueError("Unreviewed validation workflow")
    commit = get(f"git/commits/{target.commit}")
    if (commit["sha"] != target.commit or commit["tree"]["sha"] != target.tree
            or target.event == "pull_request" and
            [p["sha"] for p in commit["parents"]] != [target.base, target.head]):
        raise ValueError("Stale validation checkout")
    jobs = api.pages(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
    latest = get(f"actions/runs/{run_id}")
    if any(latest[k] != run[k] for k in ("id", "run_attempt", "event", "path", "workflow_id", "head_sha",
                                         "head_branch", "display_title", "status", "conclusion")):
        raise ValueError("Validation changed during observation")
    return jobs


def verify(api, target, run, *, reserved_id=None):
    return inspect_jobs(target, run, _verified_jobs(api, target, run, reserved_id))


def _outcome(item):
    if item.get("status") == "completed":
        return OUTCOMES.get(item.get("conclusion"), "unavailable")
    if (item.get("status") in ("queued", "waiting", "requested", "pending", "in_progress")
            and item.get("conclusion") is None):
        return "pending"
    return "unavailable"


def observe(api, target, run, *, reserved_id=None):
    """Report gaps within one verified attempt, without relaxing the enforcement path."""
    return _observations(target, run, _verified_jobs(api, target, run, reserved_id))


def _observations(target, run, jobs):
    names = (HARNESS, DEPENDENCY, PROJECT)
    found = {n: _job(jobs, n, run) for n in (*names, PREPARE, EXECUTE) if any(j["name"] == n for j in jobs)}
    if len({j["id"] for j in found.values()}) != len(found):
        raise ValueError("Conflicting job IDs")
    project = found.get(EXECUTE, {"steps": []})
    steps = project.get("steps") or []
    freshness = checkout_freshness(target, project)
    current = freshness == "current"
    environment = {"pull_request": "candidate-merge", "workflow_dispatch": "pr-head",
                   "merge_group": "queue", "push": "push"}[target.event]
    applicable = target.event in ("pull_request", "workflow_dispatch")
    focused = (current and target.draft and run["path"] == CI and target.event == "pull_request"
               and run["run_attempt"] == 1 and _step(project, "Build and test")
               and [_outcome(s) for s in steps if s["name"] == DRIVER_STEPS["duration"]] == ["skipped"])
    suites = completed_suites(target, run, project)
    has_confirmation = confirmed(target, run, jobs, "focused" if focused else "full")
    complete = has_confirmation and not focused and _success(run)
    pending = _outcome(run) == "pending"
    checks = []
    for name, step in zip(names, (UNIT, REVIEW, "Build and test")):
        job = found.get(EXECUTE if name == PROJECT else name)
        outcome = _outcome(job) if job else "pending" if pending else "unavailable"
        exempt = name == DEPENDENCY and not applicable
        started = bool(current and job and not exempt and _step(job, step, started=True))
        scope = ()
        if name == PROJECT:
            scope = suites
            covered = has_confirmation
            final = found.get(PROJECT)
            if final and _outcome(final) in ("failed", "cancelled") and outcome == "successful":
                outcome = _outcome(final)
            elif pending and outcome == "successful" and not has_confirmation:
                outcome = "pending"
        else:
            covered = started and _step(job, step)
            if name == HARNESS:
                covered = covered and _step(job, LOCKS)
            elif target.event == "workflow_dispatch":
                covered = covered and _step(job, "Resolve workflow-dispatch pull request refs")
            if covered:
                scope = ("unit tests", "workflow locks") if name == HARNESS else ("dependency scan",)
        if outcome == "successful" and not covered:
            outcome = "skipped" if exempt else "unavailable"
        remaining = "none" if complete else "await CI" if pending else "Re-run all jobs"
        if target.draft:
            remaining = ("duration deferred; " if focused and name == PROJECT else "") + "full CI at readiness"
            if run["run_attempt"] > 1 and not complete and not pending:
                remaining = "Re-run all jobs; " + remaining
        if exempt:
            remaining = "not applicable"
        tier = "focused" if focused and name == PROJECT else "full"
        if name == PROJECT and target.draft and run["run_attempt"] == 1 and not focused and suites != SUITES:
            tier = "unavailable"
        checks.append(Check(name, environment, tier, scope, target.head, target.commit if current else None,
                            target.tree if current else None, target.base, outcome, freshness, remaining,
                            started, run["id"], run["run_attempt"], job["id"] if job else None))
    return tuple(checks)


@dataclass(frozen=True)
class Measurement:
    target: Target
    run_id: int
    attempt: int
    jobs: tuple[tuple[str, int | None], ...]
    skipped: tuple[str, ...]
    cancelled: tuple[str, ...]
    suites: tuple[str, ...]
    seconds: int | None
    cancelled_seconds: int | None
    complete: bool


def _seconds(job):
    try:
        start, end = (datetime.strptime(job.get(key), "%Y-%m-%dT%H:%M:%SZ")
                      for key in ("started_at", "completed_at"))
    except (ValueError, TypeError):
        return None
    if end >= start and job["status"] == "completed":
        return int((end - start).total_seconds())


def measure(target, run, jobs):
    """Replay one complete attempt page for comparison only, never as CI proof."""
    names = (HARNESS, DEPENDENCY, PREPARE, EXECUTE, PROJECT)
    if not target.draft:
        names = (ROUTE, *names)
    if (target.event != "pull_request" or run["event"] != target.event or run["head_sha"] != target.head
            or run["path"] != (CI if target.draft else READY)
            or len(jobs) != len(names) or len({positive(j["id"]) for j in jobs}) != len(names)):
        raise ValueError("Expected one ordinary PR validation attempt")
    checks = _observations(target, run, jobs)
    complete = _success(run) and all(c.outcome == "successful" for c in checks)
    allocated, skipped, cancelled = [], [], []
    total = cancelled_seconds = 0
    for name in names:
        job = _job(jobs, name, run)
        outcome = _outcome(job)
        if name == ROUTE:
            complete = complete and _success(job) and _step(job, "Check readiness ownership")
        if outcome == "skipped":
            skipped.append(name)
        if outcome == "cancelled":
            cancelled.append(name)
        runner = job.get("runner_id")
        seconds = None
        if type(runner) is int and runner > 0:
            if job.get("labels") != ["ubuntu-latest"]:
                raise ValueError("Unexpected runner configuration")
            seconds = _seconds(job)
            allocated.append((name, seconds))
        elif type(runner) is int and runner == 0 and outcome in ("skipped", "cancelled") and not job.get("steps"):
            continue
        total = None if total is None or seconds is None else total + seconds
        if outcome == "cancelled":
            cancelled_seconds = None if cancelled_seconds is None or seconds is None else cancelled_seconds + seconds
    return Measurement(target, run["id"], run["run_attempt"], tuple(allocated), tuple(skipped),
                       tuple(cancelled), checks[-1].scope, total, cancelled_seconds, complete)


def delta(focused, full):
    """Full minus focused runner-seconds for the same immutable candidate and policy."""
    if (not focused.target.draft or full.target.draft or not full.target.ready_event
            or replace(focused.target, draft=False, ready_event=full.target.ready_event) != full.target
            or focused.run_id == full.run_id or focused.attempt != 1 or full.attempt != 1
            or focused.suites != SUITES[:1] or full.suites != SUITES
            or not all(m.complete and m.seconds is not None for m in (focused, full))):
        raise ValueError("Incomplete or unmatched validation pair")
    return full.seconds - focused.seconds


@dataclass(frozen=True)
class Lifecycle:
    event: int | None
    changed: datetime | None
    reopened: bool

    def at(self, created):
        from ci_recovery import _timestamp

        if self.changed and self.changed > _timestamp(created):
            raise ValueError("Superseded validation event")
        return self.event


def transition_history(api, number, draft):
    from ci_recovery import _timestamp

    latest = changed = None
    reopened = False
    for item in api.pages(f"issues/{number}/timeline"):
        if item["event"] in ("ready_for_review", "converted_to_draft", "convert_to_draft", "reopened"):
            when = _timestamp(item["created_at"])
            changed = max(changed, when) if changed else when
            reopened = item["event"] == "reopened"
            if not reopened:
                latest = item
    if latest and (latest["event"] == "ready_for_review") == draft:
        raise ValueError("Inconsistent readiness history")
    return Lifecycle(positive(latest["id"]) if latest else None, changed, reopened)


def latest_ready(runs, target, reserved_id):
    """Do not fall back to an earlier green run if a newer attempt is missing work."""
    candidates = []
    for run in runs:
        if (run["path"] not in (CI, READY) or run["head_sha"] != target.head
                or run["head_branch"] != target.branch):
            continue
        if reserved_id is not None:
            if run["id"] == positive(reserved_id):
                candidates.append(run)
        elif run["event"] == "pull_request":
            links = [positive(p["number"]) for p in run["pull_requests"]]
            if not links or target.number in links:
                candidates.append(run)
        elif run["event"] == "workflow_dispatch" and run["path"] == CI:
            candidates.append(run)
    if not candidates or len({positive(r["id"]) for r in candidates}) != len(candidates):
        raise ValueError("Missing or ambiguous ready validation")
    return max(candidates, key=lambda r: (r["created_at"], r["id"]))


def _latest(api, target, reserved):
    return latest_ready(api.pages(f"actions/runs?head_sha={target.head}", "workflow_runs"), target, reserved)


def _pr_selection(api, pr, ready_event, *, draft=False, reopened=False):
    from readiness_github import ReadinessStore, ready_handoff

    head, base = pr["head"], pr["base"]
    repo, number = positive(base["repo"]["id"]), positive(pr["number"])
    reserved = None
    if not draft and head["repo"]["id"] == repo:
        store = ReadinessStore(api, repo, number)
        state = store.existing()
        if state:
            state.require_undisputed(head["sha"])
            dispatches = [a for a in state.attempts if a.operation == "dispatch"
                          and a.head == head["sha"] and a.ready_event == ready_event]
            if dispatches:
                op, = dispatches
                handoff = ready_handoff(store)
                if (op.result != "confirmed" or handoff.event.id != ready_event or handoff.head != head["sha"]
                        or handoff.base != base["sha"] or op.round_id != handoff.round_id):
                    raise ValueError("Unconfirmed readiness reservation")
                reserved = positive(op.workflow_run_id)
            elif ready_event and any(a.operation == "ready" and a.head == head["sha"] for a in state.attempts):
                raise ValueError("Missing readiness dispatch")
    source = positive(head["repo"]["id"])
    target = Target(repo, number, head["ref"], head["sha"], base["sha"], pr["merge_commit_sha"],
                    "", "pull_request", ready_event, draft, source if source != repo else None)
    if not re.fullmatch("[a-f0-9]{40}", target.head):
        raise ValueError("Missing head revision")
    # The receipt owns the ready transition, not a subsequent same-head reopen.
    run = _latest(api, target, None if reopened else reserved)
    if reopened and reserved is not None:
        if run["id"] == reserved or run["event"] != "pull_request" or run["path"] != CI:
            raise ValueError("Missing reopened candidate validation")
        reserved = None
    if run["event"] == "workflow_dispatch":
        if head["repo"]["id"] != repo or run["head_repository"]["id"] != repo:
            raise ValueError("Unrelated dispatch")
        target = replace(target, event="workflow_dispatch", commit=target.head)
    return target, run, reserved


def _with_tree(api, target):
    if not re.fullmatch("[a-f0-9]{40}", target.commit):
        raise ValueError("Missing ready revision")
    commit = api.request([f"repos/{api.repo}/git/commits/{target.commit}"])
    return replace(target, tree=commit["tree"]["sha"])


def require_ready(api, pr, ready_event, *, history=None):
    """Authorize only the PR named by this queue build, never earlier entries."""
    history = history or transition_history(api, pr["number"], False)
    target, run, reserved = _pr_selection(api, pr, ready_event, reopened=history.reopened)
    if history.at(run["created_at"]) != ready_event:
        raise ValueError("Wrong readiness transition")
    target = _with_tree(api, target)
    proof = verify(api, target, run, reserved_id=reserved)
    current = _latest(api, target, reserved)
    if (not proof.passed or (current["id"], current["run_attempt"]) != (proof.run_id, proof.attempt)
            or transition_history(api, pr["number"], False) != history):
        raise ValueError("Fresh full ready validation required")
    return proof


def for_pr(api, pr):
    """Read the current PR attempt, including partial attempts that cannot authorize a queue build."""
    from ci_recovery import _timestamp

    number, draft = positive(pr["number"]), pr["draft"]
    if type(draft) is not bool:
        raise ValueError("Unknown draft state")
    history = transition_history(api, number, draft)
    target, run, reserved = _pr_selection(api, pr, history.event, draft=draft, reopened=history.reopened)
    if ((history.changed and _timestamp(run["created_at"]) < history.changed)
            or run["display_title"] != f"sdd-ci-merge-{target.commit}"):
        return tuple(Check(name, "pr-head" if target.event == "workflow_dispatch" else "candidate-merge",
                           "unavailable", (), target.head, None, None, None, "unavailable", "stale",
                           "fresh full CI", run_id=positive(run["id"]), attempt=positive(run["run_attempt"]))
                     for name in (HARNESS, DEPENDENCY, PROJECT))
    checks = observe(api, _with_tree(api, target), run, reserved_id=reserved)
    latest = _latest(api, target, reserved)
    if ((latest["id"], latest["run_attempt"]) != (run["id"], run["run_attempt"])
            or transition_history(api, number, draft) != history):
        raise ValueError("Superseded validation")
    return checks


def for_queue(api, pr):
    """Only report a live group for the entry named in its ref."""


    number, head, base = positive(pr["number"]), pr["head"]["sha"], pr["base"]
    if pr["draft"] is not False or not re.fullmatch("[a-f0-9]{40}", head):
        return ()
    branch = f"gh-readonly-queue/{base['ref']}/pr-{number}-{head}"
    query = urlencode(dict(event="merge_group", branch=branch))

    def latest():
        runs = [r for r in api.pages(f"actions/runs?{query}", "workflow_runs")
                if r["path"] == CI and r["event"] == "merge_group" and r["head_branch"] == branch]
        return max(runs, key=lambda r: (r["created_at"], positive(r["id"])), default=None)

    run = latest()
    if not run:
        return ()
    sha = run["head_sha"]
    ready = transition_history(api, number, False).at(run["created_at"])
    target = Target(positive(base["repo"]["id"]), number, branch, sha, base["sha"], sha, "", "merge_group", ready)
    checks = observe(api, _with_tree(api, target), run)
    current = latest()
    ref = api.request([f"repos/{api.repo}/git/ref/heads/{branch}"])
    if (not current or (current["id"], current["run_attempt"]) != (run["id"], run["run_attempt"])
            or ref["ref"] != f"refs/heads/{branch}" or ref["object"]["sha"] != sha):
        raise ValueError("Superseded queue build")
    return checks

"""Read-only, attempt-specific proof for the template's CI checks."""

from dataclasses import astuple, dataclass, replace
import hashlib
import json
import re


CI = ".github/workflows/ci.yml"
READY = ".github/workflows/ci-ready.yml"
HARNESS = "Harness checks"
DEPENDENCY = "Dependency review"
PROJECT = "Project checks"
UNIT = "Unit tests (gate ledger, SDD gates, action pins, agent rules)"
LOCKS = "Check that agentic workflow lock files are up to date"
REVIEW = "Review dependency changes"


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
        return hashlib.sha256(json.dumps(astuple(self)).encode()).hexdigest()


@dataclass(frozen=True)
class Attempt:
    target: Target
    run_id: int
    attempt: int
    jobs: tuple[int, ...]
    suites: tuple[str, ...]
    started: bool
    passed: bool


def _job(jobs, name, run):
    job, = [j for j in jobs if j["name"] == name]
    positive(job["id"])
    if (positive(job["run_id"]) != positive(run["id"])
            or positive(job["run_attempt"]) != positive(run["run_attempt"])
            or job["head_sha"] != run["head_sha"]):
        raise ValueError("Mixed validation attempts")
    return job


def _step(job, name, *, started=False):
    steps = [s for s in job["steps"] if s["name"] == name]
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


def prerequisites(run, jobs):
    harness, dependency = (_job(jobs, n, run) for n in (HARNESS, DEPENDENCY))
    if harness["id"] == dependency["id"]:
        raise ValueError("Conflicting job IDs")
    applicable = run["event"] in ("pull_request", "workflow_dispatch")
    return (_success(harness) and _step(harness, UNIT) and _step(harness, LOCKS)
            and _success(dependency) and (not applicable or _step(dependency, REVIEW))
            and (run["event"] != "workflow_dispatch"
                 or _step(dependency, "Resolve workflow-dispatch pull request refs")))


def inspect_jobs(target, run, jobs):
    harness, dependency, project = (_job(jobs, name, run) for name in (HARNESS, DEPENDENCY, PROJECT))
    ids = tuple(j["id"] for j in (harness, dependency, project))
    if len(set(ids)) != len(ids):
        raise ValueError("Conflicting job IDs")
    checkout = (_step(project, "Verify project checkout")
                and _step(project, f"Validation target {target.binding}"))
    started = (checkout and _step(harness, UNIT, started=True)
               and (target.event not in ("pull_request", "workflow_dispatch")
                    or _step(dependency, REVIEW, started=True))
               and _step(project, "Build and test", started=True))
    suites = tuple(name for name in ("latency", "duration")
                   if checkout and _step(project, f"{name.title()} suite completed"))
    passed = (not target.draft and started and len(suites) == 2 and prerequisites(run, jobs)
              and _success(run) and _success(project) and _step(project, "Build and test")
              and _step(project, "Confirm current validation target"))
    return Attempt(target, run["id"], run["run_attempt"], ids, suites, started, passed)


def verify(api, target, run, *, reserved_id=None):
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
    return inspect_jobs(target, run, jobs)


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


def require_ready(api, pr, ready_event):
    """Authorize only the PR named by this queue build, never earlier entries."""
    from readiness_github import ReadinessStore, ready_handoff

    head, base = pr["head"], pr["base"]
    repo, number = positive(base["repo"]["id"]), positive(pr["number"])
    reserved = None
    if head["repo"]["id"] == repo:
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
    target = Target(repo, number, head["ref"], head["sha"], base["sha"], pr["merge_commit_sha"],
                    "", "pull_request", ready_event, head_repo_id=head["repo"]["id"] if head["repo"]["id"] != repo else None)

    def latest():
        return latest_ready(api.pages(f"actions/runs?head_sha={target.head}", "workflow_runs"), target, reserved)

    run = latest()
    if run["event"] == "workflow_dispatch":
        if head["repo"]["id"] != repo or run["head_repository"]["id"] != repo:
            raise ValueError("Unrelated dispatch")
        target = replace(target, event="workflow_dispatch", commit=target.head)
    if not re.fullmatch("[a-f0-9]{40}", target.commit):
        raise ValueError("Missing ready revision")
    commit = api.request([f"repos/{api.repo}/git/commits/{target.commit}"])
    target = replace(target, tree=commit["tree"]["sha"])
    proof = verify(api, target, run, reserved_id=reserved)
    current = latest()
    if not proof.passed or (current["id"], current["run_attempt"]) != (proof.run_id, proof.attempt):
        raise ValueError("Fresh full ready validation required")
    return proof

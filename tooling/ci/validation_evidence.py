"""Read-only, attempt-specific proof for the template's CI checks."""

from dataclasses import astuple, dataclass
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
        if [positive(p["number"]) for p in run["pull_requests"]] != [positive(target.number)]:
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

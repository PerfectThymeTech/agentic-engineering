"""Run the template's fixed project suites from the checkout being tested."""

from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


SUITES = {
    "latency": "tooling.tests.test_actions_latency",
    "duration": "tooling.tests.test_sdlc_duration",
}
LATENCY = "tooling/repo/actions_latency.py"
MAPPING = {LATENCY: "latency"}


@dataclass(frozen=True)
class Target:
    repository_id: int
    number: int
    event: str
    action: str
    draft: bool
    head: str
    base: str
    checkout_kind: str
    tested_commit: str
    tree_sha: str
    policy_revision: str
    input_digest: str


@dataclass(frozen=True)
class Selection:
    suite_ids: tuple[str, ...]
    deferred_ids: tuple[str, ...]
    tier: str
    reason: str
    target: Target | None = None


FULL = Selection(tuple(SUITES), (), "full", "full-required")
FOCUSED = Selection(("latency",), ("duration",), "focused", "isolated-latency")


def _git(*args: str) -> bytes:
    return subprocess.check_output(["git", "--no-replace-objects", *args], stderr=subprocess.DEVNULL)


def _changes(start: str, end: str) -> list[tuple[bytes, bytes]]:
    # A rename is a deletion and an addition, so both names participate.
    raw = _git("diff-tree", "--raw", "-r", "-z", "--no-abbrev", "--no-renames",
               "--ignore-submodules=none", start, end, "--")
    fields = raw.split(b"\0")
    if fields.pop() or len(fields) % 2:
        raise ValueError("incomplete diff")
    return sorted(zip(fields[1::2], fields[::2]))


def _isolated(changes: list[tuple[bytes, bytes]]) -> bool:
    if len(changes) != 1:
        return False
    path, record = changes[0]
    return path == LATENCY.encode() and bool(re.fullmatch(
        rb":(100644|100755) \1 [a-f0-9]{40} [a-f0-9]{40} M", record))


def _id(value: int) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError("invalid identifier")
    return value


def _pr_identity(pr: dict) -> tuple:
    return (_id(pr["base"]["repo"]["id"]), _id(pr["number"]), _id(pr["head"]["repo"]["id"]),
            pr["base"]["sha"], pr["head"]["sha"], pr["merge_commit_sha"])


def _matches_checkout(run: dict) -> bool:
    if (_git("rev-parse", "HEAD").decode().strip() != run["sha"]
            or _git("status", "--porcelain", "-z", "--ignored")):
        return False
    if run["event_name"] == "pull_request":
        pr = run["event"]["pull_request"]
        parents = _git("show", "-s", "--format=%P", "HEAD").decode().split()
        return parents == [pr["base"]["sha"], pr["head"]["sha"]]
    return True


def select(run: dict, live: dict | None) -> Selection:
    """Inspect a PR checkout using the base controller and an independent live PR read."""
    if not isinstance(run, dict) or run.get("event_name") != "pull_request":
        return FULL
    try:
        event = run["event"]
        pr = event["pull_request"]
        identity = _pr_identity(pr)
        repo, number, _, base, head, commit = identity
        if ((repo, number) != (_id(run["repository_id"]), _id(event["number"]))
                or run["ref"] != f"refs/pull/{number}/merge" or run["sha"] != commit
                or not all(re.fullmatch("[a-f0-9]{40}", sha) for sha in (base, head, commit))
                or not isinstance(event["action"], str) or not isinstance(pr["draft"], bool)):
            return replace(FULL, reason="invalid-target")
        if not _matches_checkout(run) or _git("rev-parse", "--is-shallow-repository").strip() != b"false":
            return replace(FULL, reason="unverified-checkout")
        tree = _git("rev-parse", commit + "^{tree}").decode().strip()
        ancestor = _git("merge-base", "--all", base, head).decode().strip()
        if not re.fullmatch("[a-f0-9]{40}", ancestor) or not re.fullmatch("[a-f0-9]{40}", tree):
            return replace(FULL, reason="ambiguous-history")
        changes = _changes(ancestor, head), _changes(base, commit)
        digest = hashlib.sha256(json.dumps([tree, base, SUITES, MAPPING], sort_keys=True).encode())
        for diff in changes:
            digest.update(b"\0")
            for path, record in diff:
                digest.update(record + b"\0" + path + b"\0")
        target = Target(repo, number, "pull_request", event["action"], pr["draft"], head, base,
                        "candidate-merge", commit, tree, base, digest.hexdigest())
        if (not target.draft or target.action not in ("opened", "reopened", "synchronize")
                or _id(run["run_attempt"]) != 1):
            return replace(FULL, target=target)
        if (not live or live["draft"] is not True or live["state"] != "open" or pr["state"] != "open"
                or _pr_identity(live) != identity):
            return replace(FULL, reason="unconfirmed-draft", target=target)
        if (MAPPING != {LATENCY: "latency"} or not all(map(_isolated, changes))
                or _git("show", base + ":tooling/ci/validation.py") != Path(__file__).read_bytes()):
            return replace(FULL, reason="unmapped-inputs", target=target)
        # An independent exit-status check also rejects a diff cut at a record boundary.
        for revision in (head, commit):
            _git("diff", "--quiet", "--ignore-submodules=none", base, revision, "--", f":(exclude){LATENCY}")
        return replace(FOCUSED, target=target)
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        return replace(FULL, reason="incomplete-inputs")


def run_driver(suite_id, driver):
    if __package__:
        from .validation_evidence import INVENTORIES
    else:
        from validation_evidence import INVENTORIES

    _, count, digest = INVENTORIES[suite_id]
    result = subprocess.run([sys.executable, "-I", "-B", driver, suite_id],
                            env={"PATH": os.environ["PATH"]}, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, timeout=480)
    if result.returncode or result.stdout != f"{count} {digest}\n".encode():
        raise ValueError(f"{suite_id} failed or incomplete")
    return count


def run_suites(selection: Selection) -> int:
    if not selection.suite_ids:
        return 1
    if selection.deferred_ids:
        print(f"deferred: {', '.join(selection.deferred_ids)}; full validation required at readiness")
    failed = False
    for suite_id in selection.suite_ids:
        try:
            count = run_driver(suite_id, Path(__file__).with_name("validation_drivers.py"))
        except (ValueError, OSError, subprocess.SubprocessError):
            print(f"{suite_id} failed or incomplete; rerun python3 -m unittest {SUITES[suite_id]}", file=sys.stderr)
            failed = True
        else:
            print(f"{suite_id}: {count} tests passed")
    return int(failed)


def validate(run: dict, live: dict | None) -> int:
    """Run the selected project work, without treating draft feedback as final."""
    selection = select(run, live)
    print(f"Project checks: {selection.tier} ({selection.reason})")
    status = run_suites(selection)
    try:
        if not _matches_checkout(run):
            return 1
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        return 1
    return status


def current_target(api, run, created):
    from readiness_github import ready_route
    from validation_evidence import Target as RemoteTarget, transition_history

    event, kind, sha = run["event"], run["event_name"], run["sha"]
    repo = _id(run["repository_id"])
    default = event.get("repository", {}).get("default_branch", "main")
    if not _matches_checkout(run):
        raise ValueError("Wrong checkout")
    tree = _git("rev-parse", "HEAD^{tree}").decode().strip()
    if kind == "push" and run["ref"] == f"refs/heads/{default}":
        return RemoteTarget(repo, 0, default, sha, sha, sha, tree, kind, None)
    if kind == "merge_group":
        from validation_evidence import require_ready

        group = event["merge_group"]
        ref = run["ref"]
        match = re.fullmatch(rf"refs/heads/gh-readonly-queue/{re.escape(default)}/pr-([1-9]\d*)-([a-f0-9]{{40}})", ref)
        if (not match or ref != group["head_ref"] or sha != group["head_sha"]
                or group["base_ref"] != f"refs/heads/{default}" or event["action"] != "checks_requested"):
            raise ValueError("Wrong merge group")
        number = int(match[1])
        pr = api.request([f"repos/{api.repo}/pulls/{number}"])
        if (pr["state"] != "open" or pr["draft"] is not False or pr["number"] != number
                or pr["base"]["repo"]["id"] != repo or pr["base"]["ref"] != default
                or pr["base"]["sha"] != group["base_sha"] or pr["head"]["sha"] != match[2]):
            raise ValueError("Stale merge queue entry")
        history = transition_history(api, number, False)
        ready = history.at(created)
        require_ready(api, pr, ready, history=history)
        if api.request([f"repos/{api.repo}/git/ref/{ref.removeprefix('refs/')}"])["object"]["sha"] != sha:
            raise ValueError("Superseded merge group")
        _git("merge-base", "--is-ancestor", group["base_sha"], sha)
        return RemoteTarget(repo, number, ref.removeprefix("refs/heads/"), sha, group["base_sha"],
                            sha, tree, kind, ready)
    if kind == "pull_request":
        number = _id(event["number"])
        # A synchronize payload can precede creation of the new test merge.
        # Require GITHUB_SHA, ordered parents and the live merge to agree.
        expected = dict(event["pull_request"], merge_commit_sha=sha)
        if run["ref"] != f"refs/pull/{number}/merge":
            raise ValueError("Wrong PR ref")
    elif kind == "workflow_dispatch":
        expected, = [p for p in api.pages(f"commits/{sha}/pulls")
                     if p["state"] == "open" and p["head"]["sha"] == sha]
        number = _id(expected["number"])
        if (run["ref"] != f"refs/heads/{expected['head']['ref']}" or expected["head"]["repo"]["id"] != repo
                or expected["base"]["ref"] != default
                or _git("rev-parse", f"refs/remotes/origin/{default}").decode().strip() != expected["base"]["sha"]):
            raise ValueError("Unverified dispatch")
    else:
        raise ValueError("Unsupported validation event")
    print("Checking live PR head, base and merge", file=sys.stderr)
    live = api.request([f"repos/{api.repo}/pulls/{number}"])
    if (live["state"] != "open" or type(live["draft"]) is not bool
            or expected["draft"] is not live["draft"] or _pr_identity(live) != _pr_identity(expected)
            or live["number"] != number or live["base"]["repo"]["id"] != repo
            or any(live[k]["ref"] != expected[k]["ref"] for k in ("head", "base"))):
        raise ValueError("PR changed during validation")
    print("Checking readiness history", file=sys.stderr)
    ready = transition_history(api, number, live["draft"]).at(created)
    if kind == "pull_request" and event["action"] == "ready_for_review":
        if not ready or ready_route(api, expected, default, os.getenv("AGENTIC_WORKFLOWS") == "on") != "native":
            raise ValueError("Native validation does not own this transition")
    source = live["head"]["repo"]["id"]
    return RemoteTarget(repo, number, live["head"]["ref"], live["head"]["sha"], live["base"]["sha"],
                        sha, tree, kind, ready, live["draft"], source if source != repo else None)


def require_attempt(api, run, head):
    from validation_evidence import CI, READY, prerequisites

    run_id, attempt = _id(run["run_id"]), _id(run["run_attempt"])
    try:
        jobs = api.pages(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
        native = run["event_name"] == "pull_request" and run["event"]["action"] == "ready_for_review"
        if prerequisites(dict(id=run_id, run_attempt=attempt, head_sha=head, event=run["event_name"],
                              path=READY if native else CI), jobs):
            return
    except (KeyError, TypeError, ValueError):
        pass
    raise ValueError("Incomplete validation attempt. Re-run all jobs")


def prepare(api, run, created):
    draft = run["event_name"] == "pull_request" and run["event"]["pull_request"]["draft"] is True
    try:
        target = current_target(api, run, created)
        if draft and run["run_attempt"] == 1:
            live = api.request([f"repos/{api.repo}/pulls/{target.number}"])
            if (live["draft"] is not True or live["state"] != "open"
                    or _pr_identity(live) != _pr_identity(run["event"]["pull_request"])):
                raise ValueError("Draft changed during scope selection")
            return target.binding, select(run, live).tier
        return target.binding, "full"
    except (ValueError, LookupError, TypeError, AttributeError):
        # A delayed draft retry still runs the full suite for diagnosis.
        # No result can pass without a verified binding at both boundaries.
        if draft and _matches_checkout(run):
            return "unconfirmed", "full"
        raise


def confirm(api, run, created, binding, tier):
    current, selected = prepare(api, run, created)
    if (current == "unconfirmed" or current != binding or tier not in ("focused", "full")
            or tier == "focused" and selected != "focused"):
        raise ValueError("Target or draft eligibility changed during validation")


def _controls(policy, directory):
    """Extract the independently installed controller and reviewed suite inventories."""
    paths = _git("ls-tree", "-r", "--name-only", policy, "tooling/ci").decode().splitlines()
    required = {"tooling/ci/" + name + ".py" for name in
                ("validation", "validation_drivers", "validation_subject", "validation_evidence", "readiness_github")}
    if not required.issubset(paths):
        raise ValueError("Trusted validation controls are not installed")
    scripts = Path(directory, "tooling/ci")
    scripts.mkdir(parents=True)
    for path in paths:
        if re.fullmatch(r"tooling/ci/\w+\.py", path):
            (scripts / Path(path).name).write_bytes(_git("show", f"{policy}:{path}"))
    for path in [*(s.replace(".", "/") + ".py" for s in SUITES.values()),
                 "tooling/tests/fixtures/actions_latency/comparison.json"]:
        dest = Path(directory, path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(_git("show", f"{policy}:{path}"))
    sys.path.insert(0, str(scripts))
    return scripts


def check_inventory(revision, scripts):
    from validation_evidence import INVENTORIES

    for suite, module in SUITES.items():
        path = module.replace(".", "/") + ".py"
        source = _git("show", f"{revision}:{path}")
        if (source != (scripts.parents[1] / path).read_bytes()
                or hashlib.sha256(source).hexdigest() != INVENTORIES[suite][0]):
            raise ValueError("Unreviewed Harness assertion inventory")


def workflow(command):
    env = os.environ
    event = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())
    sha, kind = env["GITHUB_SHA"], env["GITHUB_EVENT_NAME"]
    if kind == "pull_request":
        event["pull_request"]["merge_commit_sha"] = sha
    run = dict(event=event, event_name=kind, sha=sha, ref=env["GITHUB_REF"],
               repository_id=int(env["GITHUB_REPOSITORY_ID"]), run_id=int(env["GITHUB_RUN_ID"]),
               run_attempt=int(env["GITHUB_RUN_ATTEMPT"]))
    default = event["repository"]["default_branch"]
    policy = {"pull_request": event.get("pull_request", {}).get("base", {}).get("sha"),
              "workflow_dispatch": f"refs/remotes/origin/{default}", "push": sha,
              "merge_group": event.get("merge_group", {}).get("base_sha")}[kind]
    with TemporaryDirectory() as directory:
        policy = _git("rev-parse", "--verify", f"{policy}^{{commit}}").decode().strip()
        scripts = _controls(policy, directory)
        import validation_evidence as evidence
        import readiness_github as ready

        native = kind == "pull_request" and event["action"] == "ready_for_review"
        path = evidence.READY if native else evidence.CI
        if command != "route":
            check_inventory(sha, scripts)
            if _git("rev-parse", f"{policy}:{path}") != _git("rev-parse", f"{sha}:{path}"):
                raise ValueError("Unverified validation producer")
        if command in SUITES:
            binding = env["EXPECTED_BINDING"]
            job_id = _id(int(env["EXECUTION_ID"]))
            if not re.fullmatch("[0-9a-f]{64}", binding) or not _matches_checkout(run):
                raise ValueError("Missing execution target")
            count = run_driver(command, scripts / "validation_drivers.py")
            if not _matches_checkout(run):
                raise ValueError("Checkout changed during execution")
            receipt = evidence.proof(binding, dict(id=run["run_id"], run_attempt=run["run_attempt"],
                                                   path=path), job_id, command)
            print(f"proof={receipt}")
            print(f"{command}: {count} tests passed", file=sys.stderr)
            return
        api = ready.GitHub(env["GITHUB_REPOSITORY"], ready._transport(env["GH_TOKEN"]), ready.triage_sweep,
                           blocked_users=env.get("BLOCKED_USERS", ""))
        if command == "route":
            owner = ready.ready_route(api, event["pull_request"], default, env.get("AGENTIC_WORKFLOWS") == "on")
            print(f"owner={owner}")
            return
        print("Checking current Actions run and attempt", file=sys.stderr)
        current = api.request([f"repos/{api.repo}/actions/runs/{run['run_id']}"])
        registered = api.request([f"repos/{api.repo}/actions/workflows/{path.split('/')[-1]}"])
        if (current["run_attempt"] != run["run_attempt"] or current["event"] != kind or current["path"] != path
                or registered["path"] != path or registered["state"] != "active"
                or _id(registered["id"]) != _id(current["workflow_id"])
                or current["repository"]["id"] != run["repository_id"]
                or current["id"] != run["run_id"] or current["display_title"] != f"sdd-ci-merge-{sha}"):
            raise ValueError("Stale attempt")
        print("Checking immutable checkout", file=sys.stderr)
        head = event["pull_request"]["head"]["sha"] if kind == "pull_request" else sha
        if current["head_sha"] != head:
            raise ValueError("Wrong run head")
        if command == "prepare":
            binding, _ = prepare(api, run, current["created_at"])
            # Installation is full-only. A candidate cannot activate focusing.
            print(f"binding={binding}\ntier=full")
            return
        jobs = api.pages(f"actions/runs/{current['id']}/attempts/{current['run_attempt']}/jobs", "jobs")
        if command == "identify":
            execution = evidence._job(jobs, evidence.EXECUTE, current)
            confirm(api, run, current["created_at"], env["EXPECTED_BINDING"], env["TIER"])
            print(f"job={execution['id']}")
            return
        print("Checking same-attempt prerequisite jobs", file=sys.stderr)
        target = current_target(api, run, current["created_at"])
        marker = evidence.confirmation(target, current, jobs, env["TIER"])
        latest = api.request([f"repos/{api.repo}/actions/runs/{run['run_id']}"])
        if any(latest[k] != current[k] for k in ("id", "run_attempt", "workflow_id", "path", "head_sha")):
            raise ValueError("Superseded execution")
        confirm(api, run, current["created_at"], env["EXPECTED_BINDING"], env["TIER"])
        if kind == "workflow_dispatch" and env["DISPATCH_BASE"] != policy:
            raise ValueError("Dispatch base changed")
        print(f"marker={marker}")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] in ("route", "prepare", "identify", "confirm", *SUITES):
        try:
            workflow(sys.argv[1])
        except (ValueError, LookupError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
            sys.exit("Validation incomplete. Reconcile readiness or Re-run all jobs for a current complete attempt.")
        sys.exit(0)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if sys.argv[1:] == ["full"]:
        sys.exit(run_suites(FULL))
    if sys.argv[1:] == ["focused"]:
        sys.exit(run_suites(FOCUSED))
    sys.exit("Usage: python3 -I tooling/ci/validation.py full|focused")

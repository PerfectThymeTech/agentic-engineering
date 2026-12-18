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
import unittest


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


def worker(suite_id: str) -> int:
    # Reserve the pipe for completion before importing checkout code. Even
    # subprocesses and direct writes to fd 1 must not supply a test count.
    with os.fdopen(os.dup(1), "w") as completion:
        os.dup2(2, 1)
        sys.path.insert(0, os.getcwd())
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName(SUITES[suite_id])
        expected = suite.countTestCases()
        if loader.errors or not expected:
            return 1
        result = unittest.TestResult()
        suite.run(result)
        if (not result.wasSuccessful() or result.skipped or result.expectedFailures
                or result.shouldStop or result.testsRun != expected):
            return 1
        print(result.testsRun, file=completion)
    return 0


def run_suites(selection: Selection) -> int:
    if not selection.suite_ids:
        return 1
    if selection.deferred_ids:
        print(f"deferred: {', '.join(selection.deferred_ids)}; full validation required at readiness")
    failed = False
    for suite_id in selection.suite_ids:
        # An early exit (even with status zero) is not a completed suite.
        run = subprocess.run(
            [sys.executable, "-I", "-B", __file__, "--worker", suite_id],
            env={"PATH": os.environ["PATH"]}, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        if run.returncode or not re.fullmatch(rb"[1-9]\d*\n", run.stdout):
            print(f"{suite_id} failed or incomplete; rerun python3 -m unittest {SUITES[suite_id]}", file=sys.stderr)
            failed = True
        else:
            print(f"{suite_id}: {run.stdout.decode().strip()} tests passed")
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


def transition_history(api, number, draft):
    from ci_recovery import _timestamp

    latest = changed = None
    for item in api.pages(f"issues/{number}/timeline"):
        if item["event"] in ("ready_for_review", "converted_to_draft", "convert_to_draft", "reopened"):
            when = _timestamp(item["created_at"])
            changed = max(changed, when) if changed else when
            if item["event"] != "reopened":
                latest = item
    if latest and (latest["event"] == "ready_for_review") == draft:
        raise ValueError("Inconsistent readiness history")
    return (_id(latest["id"]) if latest else None), changed


def transition(api, number, draft, created):
    from ci_recovery import _timestamp

    event, changed = transition_history(api, number, draft)
    if changed and changed > _timestamp(created):
        raise ValueError("Superseded validation event")
    return event


def current_target(api, run, created):
    from readiness_github import ready_route
    from validation_evidence import Target as RemoteTarget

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
        ready = transition(api, number, False, created)
        require_ready(api, pr, ready)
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
    ready = transition(api, number, live["draft"], created)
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


def _controls(policy, sha, directory):
    # Import siblings only from immutable base blobs, outside the tested working tree.
    paths = _git("ls-tree", "-r", "--name-only", policy, "tooling/ci").decode().splitlines()
    for path in paths:
        if re.fullmatch(r"tooling/ci/\w+\.py", path):
            Path(directory, Path(path).name).write_bytes(_git("show", f"{policy}:{path}"))
    if "tooling/ci/validation.py" not in paths:
        for name, digest in {
            "validation_evidence.py": "9a2228d45a6a886bb0effd09157d388b28475afb066d2c80734826ed6d2ff682",
            "readiness_github.py": "8a59e6821d24452a2ae7efa3b8b5a870082b6672b3c04fb2fb65c48793985b82",
        }.items():
            data = _git("show", f"{sha}:tooling/ci/{name}")
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Unexpected bootstrap policy")
            Path(directory, name).write_bytes(data)
    sys.path.insert(0, directory)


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
        _controls(_git("rev-parse", "--verify", f"{policy}^{{commit}}").decode().strip(), sha, directory)
        import readiness_github as ready

        api = ready.GitHub(env["GITHUB_REPOSITORY"], ready._transport(env["GH_TOKEN"]), ready.triage_sweep,
                           blocked_users=env.get("BLOCKED_USERS", ""))
        if command == "route":
            owner = ready.ready_route(api, event["pull_request"], default, env.get("AGENTIC_WORKFLOWS") == "on")
            print(f"owner={owner}")
            return
        print("Checking current Actions run and attempt", file=sys.stderr)
        current = api.request([f"repos/{api.repo}/actions/runs/{run['run_id']}"])
        if (current["run_attempt"] != run["run_attempt"] or current["event"] != kind
                or current["id"] != run["run_id"] or current["display_title"] != f"sdd-ci-merge-{sha}"):
            raise ValueError("Stale attempt")
        print("Checking immutable checkout", file=sys.stderr)
        head = event["pull_request"]["head"]["sha"] if kind == "pull_request" else sha
        if current["head_sha"] != head:
            raise ValueError("Wrong run head")
        if command == "prepare":
            binding, tier = prepare(api, run, current["created_at"])
            print(f"binding={binding}\ntier={tier}")
            return
        print("Checking same-attempt prerequisite jobs", file=sys.stderr)
        require_attempt(api, run, head)
        confirm(api, run, current["created_at"], env["EXPECTED_BINDING"], env["TIER"])
        if kind == "workflow_dispatch" and env["DISPATCH_BASE"] != _git("rev-parse", policy).decode().strip():
            raise ValueError("Dispatch base changed")


if __name__ == "__main__":
    if sys.argv[1:] in (["route"], ["prepare"], ["confirm"]):
        try:
            workflow(sys.argv[1])
        except (ValueError, LookupError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
            sys.exit("Validation incomplete. Reconcile readiness or Re-run all jobs for a current complete attempt.")
        sys.exit(0)
    if sys.argv[1:] == ["full"]:
        sys.exit(run_suites(FULL))
    if sys.argv[1:] == ["focused"]:
        sys.exit(run_suites(FOCUSED))
    if len(sys.argv) == 3 and sys.argv[1] == "--worker" and sys.argv[2] in SUITES:
        sys.exit(worker(sys.argv[2]))
    sys.exit("Usage: python3 -I tooling/ci/validation.py full|focused")

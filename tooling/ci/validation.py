"""Run the template's fixed project suites from the checkout being tested."""

from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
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
        return parents == [pr["base"]["sha"], pr["head"]["sha"]] and pr["merge_commit_sha"] == run["sha"]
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
        return Selection((MAPPING[LATENCY],), ("duration",), "focused", "isolated-latency", target)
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
    if selection.deferred_ids:
        print(f"deferred: {', '.join(selection.deferred_ids)}; full validation required at readiness")
    status = run_suites(selection)
    try:
        if not _matches_checkout(run):
            return 1
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        return 1
    return status


if __name__ == "__main__":
    if sys.argv[1:] == ["full"]:
        sys.exit(run_suites(FULL))
    if len(sys.argv) == 3 and sys.argv[1] == "--worker" and sys.argv[2] in SUITES:
        sys.exit(worker(sys.argv[2]))
    sys.exit("Usage: python3 -I tooling/ci/validation.py full")

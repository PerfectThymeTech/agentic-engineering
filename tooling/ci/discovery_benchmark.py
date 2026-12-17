#!/usr/bin/env python3
"""Replay read-only discovery and collect evidence for one benchmark attempt."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
from threading import Timer
from unittest.mock import call, patch

import triage_sweep

REPOSITORY = "example/discovery"
HEAD_SHA = "a" * 40
TOOLS = ("git", "gh", "jq", "bash", "timeout")
MARKER = "DISCOVERY_RESULT="
LABELS = ("ubuntu-latest", "ubuntu-slim")
WORKFLOW = ".github/workflows/discovery-benchmark.yml"
STEPS = ("Check out the dispatch revision", "Verify hosted checkout", "Check PR read access once",
         "Replay discovery and record compatibility")
UTC = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z"
MAX_BYTES = 1024 * 1024


def fixtures() -> list[dict]:
    def pr(number, *, state="open", repo=REPOSITORY, sha=HEAD_SHA):
        return {"number": number, "state": state, "head": {"sha": sha, "repo": {"full_name": repo}}}

    return [
        {"pages": [[]], "expected": []},
        {"pages": [[pr(7), pr(8, state="closed"), pr(9, repo="fork/discovery"), pr(10, sha="b" * 40)]],
         "expected": [7]},
        {"pages": [[pr(9)], [pr(7), pr(9)]], "expected": [7, 9]},
    ]


def replay() -> dict:
    cases = fixtures()
    env = {"GITHUB_REPOSITORY": REPOSITORY, "HEAD_SHA": HEAD_SHA}
    inputs = json.dumps([env, cases], sort_keys=True, separators=(",", ":")).encode()
    endpoint = f"repos/{REPOSITORY}/commits/{HEAD_SHA}/pulls?per_page=100"
    outputs = []
    with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["triage_sweep.py", "--resolve"]), \
            patch.object(subprocess, "Popen", side_effect=RuntimeError("subprocess forbidden during replay")):
        for index, case in enumerate(cases, 1):
            with patch.object(triage_sweep, "gh_pages", return_value=case["pages"]) as pages, \
                    redirect_stdout(StringIO()) as stdout:
                status = triage_sweep.main()
            if status != 0:
                raise RuntimeError(f"resolver failed for case {index}")
            if pages.call_args_list != [call(endpoint)]:
                raise RuntimeError(f"unexpected discovery request for case {index}")
            line = stdout.getvalue()
            if line != f"prs={json.dumps(case['expected'])}\n":
                raise RuntimeError(f"unexpected resolver output for case {index}")
            outputs.append(json.loads(line.removeprefix("prs=")))
    return {"digest": hashlib.sha256(inputs).hexdigest(), "outputs": outputs}


def permission() -> None:
    endpoint = f"repos/{os.environ['GITHUB_REPOSITORY']}/pulls?per_page=1"
    start = time.monotonic()
    try:
        result = subprocess.run(["gh", "api", "--method", "GET", endpoint], timeout=10,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    print(f"ok={str(ok).lower()}")
    print(f"elapsed_ms={round((time.monotonic() - start) * 1000)}")


def tool_version(tool: str) -> str | None:
    try:
        result = subprocess.run([tool, "--version"], timeout=10, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    version = re.search(r"\d+(?:\.\d+)+", result.stdout.partition("\n")[0])
    return version.group() if result.returncode == 0 and version else None


def probe() -> int:
    versions = {"python": sys.version.split()[0], **{tool: tool_version(tool) for tool in TOOLS}}
    read_ok = os.environ["READ_OK"] == "true"
    try:
        result = replay()
    except RuntimeError:
        result = {"digest": None, "outputs": None}
    evidence = {
        "run_id": int(os.environ["GITHUB_RUN_ID"]), "attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]),
        "sha": os.environ["GITHUB_SHA"], "label": os.environ["LABEL"],
        "versions": versions, "read_ok": read_ok, "read_ms": int(os.environ["READ_MS"]), **result,
    }
    print(MARKER + json.dumps(evidence, separators=(",", ":")))
    return 0 if read_ok and all(versions.values()) and result["outputs"] is not None else 1


def api(endpoint: str) -> bytes:
    """Bound the stream itself, including a redirected job log, not just its parsed size."""
    command = ["gh", "api", "--hostname", "github.com", "--method", "GET", endpoint]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        timer = Timer(20, process.kill)
        timer.start()
        try:
            data = process.stdout.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                process.kill()
                raise OSError("response too large")
            if process.wait() != 0:
                raise OSError("read failed")
            return data
        finally:
            timer.cancel()


def unique_fields(pairs: list) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate field")
    return fields


def parse_json(data: bytes) -> dict:
    obj = json.loads(data, object_pairs_hook=unique_fields)
    if not isinstance(obj, dict):
        raise ValueError("expected object")
    return obj


def positive(value) -> bool:
    return type(value) is int and 0 < value < 10**20


def timestamp(value: str) -> datetime:
    if not re.fullmatch(UTC, value):
        raise ValueError("invalid UTC time")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def validate_probe(data: dict, identity: dict) -> None:
    if (data.keys() != identity.keys() | {"read_ok", "read_ms", "versions", "digest", "outputs"}
            or not positive(data["run_id"]) or not positive(data["attempt"])
            or any(data[key] != value for key, value in identity.items())
            or type(data["read_ok"]) is not bool or type(data["read_ms"]) is not int
            or not 0 <= data["read_ms"] <= 300_000):
        raise ValueError("invalid probe identity or read result")
    versions = data["versions"]
    if (not isinstance(versions, dict) or versions.keys() != {"python", *TOOLS}
            or any(v is not None and not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){1,4}", v)
                   for v in versions.values())):
        raise ValueError("invalid versions")
    outputs = data["outputs"]
    if outputs is None and data["digest"] is None:
        return
    if (not re.fullmatch("[0-9a-f]{64}", data["digest"])
            or not isinstance(outputs, list) or len(outputs) != 3
            or any(not isinstance(row, list) or len(row) > 5 or not all(map(positive, row)) for row in outputs)):
        raise ValueError("invalid replay")


def read_probe(endpoint: str, identity: dict) -> dict:
    lines = api(endpoint).splitlines()
    prefix = re.compile(rb"^(" + UTC.encode() + rb") " + MARKER.encode())
    matches = [match for line in lines if (match := prefix.match(line))]
    if len(matches) != 1:
        raise ValueError("missing or ambiguous marker")
    match = matches[0]
    timestamp(match[1].decode())
    data = parse_json(match.string[match.end():])
    validate_probe(data, identity)
    return data


def job_slot(request: dict, label: str, jobs: list) -> dict:
    issues = []
    slot = {"label": label, "job_id": None, "url": None, "sha": None, "status": None, "conclusion": None,
            "created_at": None, "started_at": None, "completed_at": None, "probe": None, "limitations": issues}
    if len(jobs) != 1:
        issues.append("duplicate jobs" if jobs else "missing job")
        return slot

    raw = jobs[0]
    repo, run_id, job_id = request["repository"], request["run_id"], raw["id"]
    slot.update(job_id=job_id, sha=raw["head_sha"],
                url=f"https://github.com/{repo}/actions/runs/{run_id}/job/{job_id}")
    for step in raw.get("steps", []):
        if step["name"] in STEPS and step["conclusion"] == "failure":
            issues.append(f"failed: {step['name']}")
    for field in ("created_at", "started_at", "completed_at"):
        if raw.get(field) is None:
            issues.append(f"missing {field}")
        else:
            timestamp(raw[field])
            slot[field] = raw[field]
    for field, allowed in (
        ("status", ("queued", "pending", "waiting", "in_progress", "completed")),
        ("conclusion", ("success", "failure", "timed_out", "skipped", "cancelled", "neutral",
                        "action_required", "stale", "startup_failure")),
    ):
        if raw.get(field) in allowed:
            slot[field] = raw[field]
        else:
            issues.append(f"unknown {field}")
    identity = {"label": label, "sha": request["sha"], "run_id": run_id, "attempt": request["attempt"]}
    try:
        slot["probe"] = read_probe(f"repos/{repo}/actions/jobs/{job_id}/logs", identity)
    except OSError:
        issues.append("log unavailable")
    except (ValueError, TypeError, RecursionError):
        issues.append("missing or invalid probe")
    return slot


def collect_slots(request: dict, endpoint: str) -> dict:
    by_label = {label: [] for label in LABELS}
    try:
        page = parse_json(api(f"{endpoint}/jobs"))
    except OSError:
        request["limitations"].append("jobs unavailable")
        page = {"total_count": 0, "jobs": []}
    jobs = page["jobs"]
    if not isinstance(jobs, list) or type(page["total_count"]) is not int or page["total_count"] != len(jobs):
        raise ValueError("incomplete job list")
    seen = set()
    for job in jobs:
        if (not positive(job["id"]) or job["id"] in seen
                or not positive(job["run_id"]) or job["run_id"] != request["run_id"]
                or not positive(job["run_attempt"]) or job["run_attempt"] != request["attempt"]
                or job["head_sha"] != request["sha"] or job.get("head_branch", request["branch"]) != request["branch"]):
            raise ValueError("job does not match attempt")
        seen.add(job["id"])
        for label in LABELS:
            if job["name"] == f"Discovery ({label})":
                if job["labels"] != [label]:
                    raise ValueError("unexpected runner label")
                by_label[label].append(job)
                break
        else:
            request["limitations"].append("unexpected job")
    if len(jobs) > len(LABELS):
        request["limitations"].append("extra jobs")
    return {label: job_slot(request, label, group) for label, group in by_label.items()}


def collect(repo: str, run: str, attempt: str) -> dict:
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", repo)
            or repo.split("/")[1] in (".", "..")
            or not all(re.fullmatch("[1-9][0-9]{0,19}", n) for n in (run, attempt))):
        raise ValueError("invalid repository, run or attempt")
    path = f"repos/{repo}"
    endpoint = f"{path}/actions/runs/{run}/attempts/{attempt}"
    repository = parse_json(api(path))
    branch = repository["default_branch"]
    info = parse_json(api(endpoint))
    if (repository["full_name"] != repo or info["repository"]["full_name"] != repo
            or info["head_repository"]["full_name"] != repo
            or not re.fullmatch(r"[A-Za-z0-9_./-]{1,255}", branch) or info["head_branch"] != branch
            or info["path"] != WORKFLOW or info["event"] != "workflow_dispatch"
            or not positive(info["id"]) or info["id"] != int(run)
            or not positive(info["run_attempt"]) or info["run_attempt"] != int(attempt)
            or not re.fullmatch("[0-9a-f]{40}", info["head_sha"])):
        raise ValueError("unverified benchmark attempt")
    timestamp(info["created_at"])
    request = {"repository": repo, "workflow": WORKFLOW, "event": info["event"], "run_id": int(run),
               "attempt": int(attempt), "branch": branch, "sha": info["head_sha"], "created_at": info["created_at"],
               "limitations": [] if attempt == "1" else ["rerun"]}
    request["slots"] = collect_slots(request, endpoint)
    return request


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("replay", "permission", "probe"):
        commands.add_parser(name)
    collector = commands.add_parser("collect")
    for option in ("repo", "run", "attempt"):
        collector.add_argument("--" + option, required=True)
    args = parser.parse_args()
    if args.command == "collect":
        try:
            print(json.dumps(collect(args.repo, args.run, args.attempt)))
        except (OSError, KeyError, TypeError, ValueError, RecursionError):
            print("collect failed: cannot verify repository, attempt or job metadata", file=sys.stderr)
            return 1
        return 0
    try:
        if args.command == "permission":
            # Pass failures to the token-free step so both jobs still replay.
            permission()
            return 0
        if args.command == "probe":
            return probe()
        print(json.dumps(replay()))
    except RuntimeError as exc:
        print(f"replay failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

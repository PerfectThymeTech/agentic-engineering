#!/usr/bin/env python3
"""Replay read-only discovery, collect a benchmark attempt or compare saved evidence offline."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from contextlib import redirect_stdout
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from html import escape
from io import StringIO
from pathlib import Path
from statistics import median
from threading import Timer
from unittest.mock import call, patch

import triage_sweep

REPOSITORY = "example/discovery"
HEAD_SHA = "a" * 40
TOOLS = ("git", "gh", "jq", "bash", "timeout")
MARKER = "DISCOVERY_RESULT="
LABELS = ("ubuntu-latest", "ubuntu-slim")
WORKFLOW = ".github/workflows/discovery-benchmark.yml"
PYTHON_CHECK = "Check Python compatibility"
STEPS = ("Check out the dispatch revision", "Verify hosted checkout", PYTHON_CHECK,
         "Check PR read access once", "Replay discovery and record compatibility")
UTC = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z"
MAX_BYTES = 1024 * 1024
BRANCH = r"[A-Za-z0-9_./-]{1,255}"
OUTCOMES = {
    "status": ("queued", "pending", "waiting", "in_progress", "completed"),
    "conclusion": ("success", "failure", "timed_out", "skipped", "cancelled", "neutral",
                   "action_required", "stale", "startup_failure"),
}
REQUEST_FIELDS = {"repository", "branch", "workflow", "event", "run_id", "attempt", "sha",
                  "created_at", "slots", "limitations"}
JOB_FIELDS = {"job_id", "url", "sha", "status", "conclusion", "created_at", "started_at", "completed_at", "probe"}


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
    # Python 3.10 accepts only 3 or 6 fractional digits. seconds() uses the original fraction.
    return datetime.fromisoformat(value[:-1].partition(".")[0] + "+00:00")


def validate_probe(data: dict, identity: dict) -> None:
    if (not isinstance(data, dict)
            or data.keys() != identity.keys() | {"read_ok", "read_ms", "versions", "digest", "outputs"}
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
    slot = {"label": label, **dict.fromkeys(sorted(JOB_FIELDS)), "limitations": issues}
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
    for field, allowed in OUTCOMES.items():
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


def valid_repo(repo: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", repo)
                and repo.split("/")[1] not in (".", ".."))


def collect(repo: str, run: str, attempt: str) -> dict:
    if not valid_repo(repo) or not all(re.fullmatch("[1-9][0-9]{0,19}", n) for n in (run, attempt)):
        raise ValueError("invalid repository, run or attempt")
    path = f"repos/{repo}"
    endpoint = f"{path}/actions/runs/{run}/attempts/{attempt}"
    repository = parse_json(api(path))
    branch = repository["default_branch"]
    info = parse_json(api(endpoint))
    if (repository["full_name"] != repo or info["repository"]["full_name"] != repo
            or info["head_repository"]["full_name"] != repo
            or not re.fullmatch(BRANCH, branch) or info["head_branch"] != branch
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


def seconds(value: str) -> Decimal:
    whole = timestamp(value)
    return Decimal(int(whole.timestamp())) + Decimal("0." + value[:-1].partition(".")[2])


def distribution(values):
    values = sorted(values)
    if not values:
        return None, None
    return median(values), values[(95 * len(values) - 1) // 100]


@dataclass
class Timing:
    eligible: Decimal
    wait: Decimal
    pickup: Decimal
    execution: Decimal
    read_ms: int


@dataclass
class Row:
    counts: Counter = field(default_factory=Counter)
    samples: list[Timing] = field(default_factory=list)
    jobs: list = field(default_factory=list)
    parity: set = field(default_factory=set)
    compatibility: set = field(default_factory=set)

    @property
    def failed(self):
        return self.counts["failure"] + self.counts["timed_out"]

    @property
    def total(self):
        return self.counts["success"] + self.failed

    def metric(self, name):
        return distribution(getattr(sample, name) for sample in self.samples)


@dataclass
class Window:
    bounds: str
    start: Decimal
    end: Decimal
    rows: dict = field(default_factory=lambda: {label: Row() for label in LABELS})
    offsets: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def validate_limitations(record: dict) -> None:
    reasons = record["limitations"]
    if not isinstance(reasons, list) or not all(isinstance(s, str) and 0 < len(s) <= 200 for s in reasons):
        raise ValueError("invalid limitations")


def validate_record(record: dict, attempts: set, jobs: set) -> None:
    if record.keys() != REQUEST_FIELDS or not isinstance(record["slots"], dict):
        raise ValueError("invalid request fields")
    run, attempt = record["run_id"], record["attempt"]
    repo, sha = record["repository"], record["sha"]
    if (not positive(run) or not positive(attempt) or (run, attempt) in attempts
            or not valid_repo(repo) or not re.fullmatch(BRANCH, record["branch"])
            or not re.fullmatch("[0-9a-f]{40}", sha) or record["event"] != "workflow_dispatch"
            or record["workflow"] != WORKFLOW or set(record["slots"]) != set(LABELS)):
        raise ValueError("invalid or duplicate attempt")
    attempts.add((run, attempt))
    validate_limitations(record)
    for label, job in record["slots"].items():
        if (not isinstance(job, dict)
                or job.keys() - {"prerequisite_completed_at"} != JOB_FIELDS | {"label", "limitations"}
                or any(job[k] is not None and job[k] not in allowed for k, allowed in OUTCOMES.items())):
            raise ValueError("invalid job fields")
        job_id = job["job_id"]
        validate_limitations(job)
        if job["label"] != label:
            raise ValueError("wrong job label")
        for key in ("created_at", "started_at", "completed_at", "prerequisite_completed_at"):
            if job.get(key) is not None:
                timestamp(job[key])
        if job_id is None:
            if any(job[k] is not None for k in JOB_FIELDS):
                raise ValueError("unexpected evidence for missing job")
            continue
        if (not positive(job_id) or job_id in jobs or job["sha"] != sha
                or job["url"] != f"https://github.com/{repo}/actions/runs/{run}/job/{job_id}"):
            raise ValueError("invalid or duplicate job")
        jobs.add(job_id)
        if job["probe"] is not None:
            validate_probe(job["probe"], {"label": label, "run_id": run, "attempt": attempt, "sha": sha})


def measure(job: dict, created: Decimal, window: Window, problems: list) -> Timing | None:
    fields = ["created_at", "started_at", "completed_at"]
    if "prerequisite_completed_at" in job:
        fields.append("prerequisite_completed_at")
    if any(job[key] is None for key in fields):
        problems.append("missing timing")
        return None
    queued, started, finished, *prerequisite = (seconds(job[key]) for key in fields)
    eligible = max([queued, *prerequisite])
    if not window.start <= eligible < window.end:
        problems.append("eligibility skew across window boundary")
    if queued < created or started < eligible or finished < started:
        problems.append("reversed timing")
        return None
    return Timing(eligible, eligible - queued, started - eligible, finished - started, job["probe"]["read_ms"])


def assess_job(row: Row, job: dict, expected: dict, problems: list) -> None:
    outcome = job["conclusion"]
    if job["job_id"] is None:
        outcome = "missing"
    elif job["status"] != "completed" or outcome not in ("success", "failure", "timed_out", "cancelled", "skipped"):
        outcome = "unknown"
    row.counts[outcome] += 1
    if outcome in ("unknown", "missing", "cancelled", "skipped"):
        problems.append(outcome)
    probe = job["probe"]
    if probe is None:
        row.parity.add("unknown")
        row.compatibility.add("fail" if f"failed: {PYTHON_CHECK}" in problems else "unknown")
        problems.append("missing probe")
        return
    differences = [key for key in ("digest", "outputs") if probe[key] != expected[key]]
    row.parity.add("fail" if differences else "pass")
    problems.extend(f"{key} mismatch" for key in differences)
    failed = [tool for tool, version in probe["versions"].items() if version is None]
    python = probe["versions"]["python"]
    if python and not (3, 10) <= tuple(map(int, python.split("."))) < (4, 0):
        failed.append("python")
    if not probe["read_ok"]:
        failed.append("PR read")
    row.compatibility.add("fail" if failed else "pass")
    problems.extend(f"{check} failed" for check in failed)


def add_attempt(window: Window, record: dict, created: Decimal, expected: dict) -> None:
    run, attempt = record["run_id"], record["attempt"]
    name = f"run {run}/{attempt}"
    problems = list(record["limitations"])
    if attempt != 1 and "rerun" not in problems:
        problems.append("rerun")
    times = {}
    slots = record["slots"]
    for label, row in window.rows.items():
        job = slots[label]
        row.jobs.append((run, attempt, job["url"]))
        reasons = list(job["limitations"])
        assess_job(row, job, expected, reasons)
        if job["probe"] is not None:
            timing = measure(job, created, window, reasons)
            if timing:
                times[label] = timing
        problems.extend(f"{label}: {reason}" for reason in reasons)
        if job["conclusion"] in ("failure", "timed_out"):
            window.notes.append(f"{name} {label}: {job['conclusion']} excluded from paired timings")
    if len(times) == 2:
        left, right = LABELS
        offset = abs(times[left].eligible - times[right].eligible)
        window.offsets.append(offset)
        if offset:
            window.notes.append(f"{name}: eligibility offset {number(offset)} s")
        if slots[left]["probe"]["versions"] != slots[right]["probe"]["versions"]:
            window.notes.append(f"{name}: tool versions differ")
    if (slots[LABELS[0]]["job_id"] is None) != (slots[LABELS[1]]["job_id"] is None):
        problems.append("uneven runner coverage (skew)")
    if problems:
        window.problems.append(f"{name}: " + "; ".join(problems))
    elif all(job["conclusion"] == "success" for job in slots.values()):
        for label, timing in times.items():
            window.rows[label].samples.append(timing)
    if any("prerequisite_completed_at" in job for job in slots.values()):
        window.problems.append(f"{name}: simulated dependency; illustrative only")


def analyze(records: list, bounds: list) -> tuple[list, list]:
    windows = []
    for interval in bounds:
        start, end = map(seconds, interval.split("/"))
        if start >= end:
            raise ValueError("empty or reversed window")
        windows.append(Window(interval, start, end))
    windows.sort(key=lambda w: w.start)
    if not windows or not records or any(a.end > b.start for a, b in zip(windows, windows[1:])):
        raise ValueError("missing evidence or overlapping windows")
    attempts, jobs = set(), set()
    for record in records:
        validate_record(record, attempts, jobs)
        if any(record[k] != records[0][k] for k in ("repository", "branch", "sha")):
            raise ValueError("mixed benchmark sources")
    expected = replay()
    outside = []
    for record in sorted(records, key=lambda r: (r["run_id"], r["attempt"])):
        created = seconds(record["created_at"])
        window = next((w for w in windows if w.start <= created < w.end), None)
        if window is None:
            outside.append(record)
        else:
            add_attempt(window, record, created, expected)
    return windows, outside


def decision_limits(window: Window) -> list:
    baseline, slim = (window.rows[label] for label in LABELS)
    reasons = list(window.problems)
    if len(baseline.samples) < 20:
        reasons.append(f"insufficient evidence: {len(baseline.samples)}/20 comparable pairs")
    if slim.failed * baseline.total > baseline.failed * slim.total:
        reasons.append("higher failure rate on slim")
    if baseline.samples:
        b, b95 = baseline.metric("pickup")
        s, s95 = slim.metric("pickup")
        if b == 0:
            reasons.append("zero baseline median pickup")
        elif b - s < 2 or 10 * (b - s) < b:
            reasons.append("median pickup did not improve by both 2 s and 10%")
        if s95 > b95:
            reasons.append("worse pickup p95 on slim")
    return reasons


def number(value) -> str:
    return "N/A" if value is None else f"{value:.10f}".rstrip("0").rstrip(".")


def job_link(run, attempt, url):
    return f"[{run}/{attempt}]({url})" if url else f"{run}/{attempt} missing"


def table_row(bounds: str, label: str, row: Row) -> str:
    rate = number(round(100 * Decimal(row.failed) / row.total, 2)) + "%" if row.total else "N/A"
    metrics = [" / ".join(map(number, row.metric(name))) for name in ("pickup", "execution")]
    other = " / ".join(str(row.counts[k]) for k in ("missing", "cancelled", "skipped", "unknown"))
    checks = [", ".join(sorted(check)) or "N/A" for check in (row.parity, row.compatibility)]
    links = ", ".join(job_link(*job) for job in row.jobs) or "N/A"
    cells = [bounds, label, str(len(row.jobs)), str(len(row.samples)), *metrics,
             number(row.metric("wait")[0]), number(row.metric("read_ms")[0]),
             f"{row.failed}/{row.total} ({rate})", other, *checks, links]
    return "| " + " | ".join(cells) + " |"


def safe_text(text: str) -> str:
    text = escape(" ".join(text.split()))
    return re.sub(r"[\\`*_\[\]|@~]", lambda m: f"&#{ord(m[0])};", text)


def report(records: list, bounds: list) -> str:
    windows, outside = analyze(records, bounds)
    columns = ("UTC window", "Runner", "Attempts", "Pairs", "Pickup s (median / p95)",
               "Execution s (median / p95)", "Dependency s (median)", "PR read ms (median)",
               "Failures", "Missing / cancelled / skipped / unknown", "Parity", "Compatibility", "Jobs (run/attempt)")
    lines = [f"Discovery benchmark: `{records[0]['repository']}` at `{records[0]['sha']}`", "",
             "| " + " | ".join(columns) + " |", "|" + " --- |" * len(columns)]
    limits, notes = [], []
    if len(windows) < 2:
        limits.append("insufficient evidence: need at least two non-overlapping windows")
    for window in windows:
        for label in LABELS:
            lines.append(table_row(window.bounds, label, window.rows[label]))
        limits.extend(f"{window.bounds}: {safe_text(reason)}" for reason in decision_limits(window))
        notes.extend(f"{window.bounds}: {safe_text(note)}" for note in window.notes)
        offset = number(max(window.offsets, default=None))
        notes.append(f"{window.bounds}: maximum within-pair eligibility offset (s): {offset}")
    for record in outside:
        run, attempt = record["run_id"], record["attempt"]
        links = ", ".join(job_link(run, attempt, record["slots"][label]["url"]) for label in LABELS)
        limits.append(f"Request outside declared windows at {record['created_at']}: {links}")
    recommendation = "Retain `ubuntu-latest`." if limits else "Consider `ubuntu-slim` for discovery only."
    lines.extend(["", "## Limitations and exclusions", ""])
    lines.extend(f"- {item}" for item in limits + notes)
    lines.extend([
        "", "## Method", "",
        "Each UTC window includes its start but not its end. Timings use only complete, successful pairs "
        "with matching fixtures and compatible probes. Pickup estimates eligibility to start, not provisioning "
        "alone. Eligibility is job creation or later prerequisite completion; the difference is dependency wait. "
        "Execution runs from start to finish, including the separate PR read.",
        "",
        "Median uses the middle value or mean of the middle two; nearest-rank p95 uses ceil(0.95 × pairs). "
        "Failures count failed and timed-out jobs over successes, failures and timeouts, even if excluded "
        "from timings. N/A means no evidence. Different tool versions alone are not failures.",
        "",
        "Require at least two windows with 20 comparable pairs each, median pickup at least 2 s and 10% "
        "lower in every window, no worse pickup p95 or failure rate, and no unresolved exclusions. "
        "Verify all linked jobs and dispatches before acting; simulated data is illustrative only.",
        "", f"**Recommendation:** {recommendation}",
    ])
    return "\n".join(lines)


def read_records(paths: list) -> list:
    records = []
    for path in paths:
        if not path.is_file():
            raise ValueError("expected a regular file")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("oversized record")
        records.append(parse_json(data))
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("replay", "permission", "probe"):
        commands.add_parser(name)
    collector = commands.add_parser("collect")
    for option in ("repo", "run", "attempt"):
        collector.add_argument("--" + option, required=True)
    reporter = commands.add_parser("report", help="compare saved attempts offline")
    reporter.add_argument("--window", action="append", required=True, metavar="START/END")
    reporter.add_argument("files", nargs="+", type=Path, metavar="FILE")
    args = parser.parse_args()
    if args.command == "report":
        try:
            print(report(read_records(args.files), args.window))
        except (OSError, KeyError, TypeError, ValueError, RecursionError, RuntimeError):
            print("report failed: check UTC windows and benchmark records", file=sys.stderr)
            return 1
        return 0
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

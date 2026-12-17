"""Measure GitHub Actions and SDD handoff latency over one or two UTC windows."""

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from urllib.parse import urlencode


class ReportParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can contain arbitrary argument values.
        self.print_usage(sys.stderr)
        self.exit(2, "error: invalid arguments; see --help for the expected format\n")


class StoreOnce(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.exit(2, "error: specify each option only once\n")
        setattr(namespace, self.dest, values)


def utc_instant(value: str) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z", value):
        raise ValueError("expected a UTC timestamp ending in Z")
    return datetime.fromisoformat(value[:-1]).replace(tzinfo=timezone.utc)


def local_file(value: str) -> Path:
    path = Path(value)
    if (not path.name or value.startswith("-") or "://" in value or not value.isprintable()
            or ".." in value.replace("\\", "/").split("/")):
        raise ValueError("expected a local file path")
    return path


def valid_repo(value: str) -> bool:
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*/[A-Za-z0-9_.][A-Za-z0-9_.-]{0,99}", value):
        return False
    owner, repo = value.split("/")
    return len(owner) <= 39 and repo not in (".", "..")


def parse_args(argv=None, *, observed_at=None) -> argparse.Namespace:
    parser = ReportParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", action=StoreOnce, required=True, metavar="OWNER/REPO")
    parser.add_argument("--window", action=StoreOnce, required=True, nargs=2, type=utc_instant, metavar=("START", "END"),
                        help="baseline UTC timestamps (YYYY-MM-DDTHH:MM:SSZ), start inclusive, end exclusive")
    parser.add_argument("--compare", action=StoreOnce, nargs=2, type=utc_instant, metavar=("START", "END"),
                        help="optional second UTC window")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--replay", action=StoreOnce, type=local_file, metavar="FILE",
                       help="use offline JSON instead of GitHub")
    modes.add_argument("--evidence", action=StoreOnce, type=local_file, metavar="FILE",
                       help="supplement live reads with local JSON")
    args = parser.parse_args(argv)

    if not valid_repo(args.repo):
        parser.exit(2, "error: expected --repo OWNER/REPO\n")

    args.observed_at = observed_at if observed_at is not None else datetime.now(timezone.utc)
    for window in (args.window, args.compare):
        if window and not window[0] < window[1] <= args.observed_at:
            parser.exit(2, "error: expected start < end <= observation time for each window\n")
    return args


@dataclass
class Pages:
    records: list[dict]
    gap: str | None = None


def positive_int(value) -> bool:
    return type(value) is int and value > 0


def _get_page(endpoint):
    try:
        result = subprocess.run(
            ["gh", "api", "--method", "GET", "--hostname", "github.com", endpoint],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
            env={**os.environ, "GH_PROMPT_DISABLED": "1"})
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError:
        return None, "unavailable"
    if result.returncode:
        error = result.stderr.lower()
        if b"rate limit" in error or b"http 429" in error:
            return None, "rate limited"
        if b"http 403" in error or b"http 401" in error:
            return None, "denied"
        return None, "unavailable"
    try:
        return json.loads(result.stdout), None
    except (ValueError, RecursionError):
        return None, "invalid response"


def read_pages(repo: str, path: str, *, created: str | None = None) -> Pages:
    """Keep verified pages even when a later request fails or pagination shifts."""
    if not valid_repo(repo):
        raise ValueError("invalid repository")
    params = {"per_page": 100}
    key = None
    limit = 100
    if path == "actions/runs" and created:
        key = "workflow_runs"
        params["created"] = created
        limit = 10  # Filtered Actions searches stop at 1,000 results.
    elif re.fullmatch(r"actions/runs/[1-9][0-9]*/attempts/[1-9][0-9]*/jobs", path):
        key = "jobs"
    elif path == "events":
        limit = 3
    elif path == "pulls":
        params.update(state="all", sort="updated", direction="desc")
    elif not re.fullmatch(r"pulls/[1-9][0-9]*/(?:reviews|comments)|issues/[1-9][0-9]*/comments", path):
        raise ValueError("unsupported endpoint")

    records = []
    seen = set()
    total = None
    for number in range(1, limit + 1):
        params["page"] = number
        page, gap = _get_page(f"repos/{repo}/{path}?{urlencode(params)}")
        if gap:
            return Pages(records, gap)
        if key:
            count = page.get("total_count") if isinstance(page, dict) else None
            if type(count) is not int or count < 0:
                return Pages(records, "invalid response")
            if total is not None and count != total:
                return Pages(records, "inconsistent pages")
            total = count
            page = page.get(key)
        if not isinstance(page, list) or len(page) > 100:
            return Pages(records, "invalid response")
        ids = set()
        for row in page:
            identity = row.get("id") if isinstance(row, dict) else None
            if not positive_int(identity) and not (path == "events" and isinstance(identity, str)
                                                   and re.fullmatch(r"[1-9][0-9]*", identity)):
                return Pages(records, "invalid response")
            ids.add(str(identity))
        if len(ids) != len(page) or seen.intersection(ids) or (total is not None and len(seen) + len(ids) > total):
            return Pages(records, "inconsistent pages")
        seen.update(ids)
        records.extend(page)
        if total == len(records):
            return Pages(records, "capped" if key == "workflow_runs" and total == 1000 else None)
        if len(page) < 100:
            return Pages(records, "inconsistent pages" if total is not None else None)
    return Pages(records, "capped")


@dataclass
class Evidence:
    observed_at: datetime
    runs: list[dict]
    jobs: list[dict]
    events: list[dict]
    actions: list[dict]
    coverage: list[dict]
    gaps: list[tuple]


def _unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def _invalid_constant(value):
    raise ValueError("invalid JSON number")


def _rows(data, key):
    rows = data.get(key, [])
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("expected an array of records")
    return rows


def _distinct(stream, rows, keys, gaps):
    """Quarantine conflicting identities, retaining independent verified live facts."""
    indexed = {}
    conflicts = set()
    for row in rows:
        if row is None:
            continue
        identity = tuple(row.get(k) for k in keys)
        if stream == "events" and "pr" in row:
            identity = (row["pr"], *identity)
        if None in identity:
            gaps.append((stream, identity, "incomplete"))
            continue
        if identity in conflicts:
            continue
        previous = indexed.setdefault(identity, row)
        if previous == row:
            continue
        if previous.get("origin") == "live" and row.get("origin") == "supplied":
            if previous != dict(row, origin="live"):
                gaps.append((stream, identity, "conflicting supplement"))
                conflicts.add(identity)
            continue
        del indexed[identity]
        conflicts.add(identity)
        gaps.append((stream, identity, "ambiguous"))
    return list(indexed.values())


def _timestamp(instant):
    return instant.isoformat().replace("+00:00", "Z")


def _history(row, stream, repo, observed_at):
    """Project GitHub metadata; retain partial records but not future endpoints."""
    fields = {
        "runs": ("id", "workflow_id", "run_attempt", "path", "event", "status", "conclusion",
                 "created_at", "attempt_created_at", "display_title"),
        "jobs": ("id", "run_id", "run_attempt", "name", "status", "conclusion", "runner_id",
                 "runner_name", "created_at", "started_at", "completed_at", "attempt_created_at"),
        "steps": ("name", "status", "conclusion", "started_at", "completed_at"),
    }
    if "repository" in row:
        repository = row["repository"]
        if not isinstance(repository, dict) or repository.get("full_name") != repo:
            raise ValueError("wrong repository")
    if stream == "jobs" and not all(positive_int(row.get(k)) for k in ("run_id", "run_attempt")):
        raise ValueError("missing job linkage")
    record = {}
    future = set()
    for key in fields[stream]:
        value = row.get(key)
        if value is not None:
            if key in ("id", "workflow_id", "run_id", "run_attempt", "runner_id"):
                if not positive_int(value) and not (key == "runner_id" and type(value) is int and value == 0):
                    raise ValueError("invalid numeric identity")
            elif key.endswith("_at"):
                instant = utc_instant(value)
                if instant > observed_at:
                    future.add(key)
                    value = None
                else:
                    value = _timestamp(instant)
            elif not isinstance(value, str):
                raise ValueError("invalid metadata")
        if key in row:
            record[key] = value
    if "created_at" in future or (stream == "steps" and "started_at" in future):
        return None
    if "started_at" in future or "completed_at" in future:
        record.pop("conclusion", None)
        record.pop("status", None)
    if stream == "jobs" and row.get("steps") is not None:
        steps = (_history(step, "steps", repo, observed_at) for step in _rows(row, "steps"))
        record["steps"] = [step for step in steps if step is not None]
    return record


EVENTS = ("push", "review", "task", "pause")
ACTIONS = ("dispatch", "outcome", "continue", "start", "noop", "miss")


def _source(repo, source, pr):
    prefix = f"https://github.com/{repo}/"
    if not isinstance(source, str) or not source.startswith(prefix):
        raise ValueError("invalid source repository")
    path = source[len(prefix):]
    match = re.fullmatch(
        r"(?:pull|issues)/([1-9][0-9]*)(?:#(?:issuecomment-|pullrequestreview-|discussion_r)[1-9][0-9]*)?"
        r"|actions/runs/[1-9][0-9]*(?:/(?:attempts|job)/[1-9][0-9]*)?"
        r"|commit/[a-fA-F0-9]{7,40}", path)
    if not match or (match[1] and pr is not None and match[1] != str(pr)):
        raise ValueError("invalid record reference")


def _identifier(value):
    if positive_int(value):
        return str(value)
    if not isinstance(value, str) or not value.isprintable() or not value.strip() or value != value.strip():
        raise ValueError("invalid identifier")
    return value


def _fact(row, stream, repo, observed_at, origin, gaps):
    kind = row.get("kind")
    fact = {"kind": kind, "origin": origin}
    if stream == "coverage":
        if kind not in EVENTS + ACTIONS + ("runs", "jobs", "events", "actions") or type(row.get("complete")) is not bool:
            raise ValueError("invalid coverage")
        start, end = utc_instant(row.get("start")), utc_instant(row.get("end"))
        if not start < end <= observed_at:
            raise ValueError("invalid coverage bounds")
        fact.update(start=_timestamp(start), end=_timestamp(end), complete=row["complete"])
    else:
        if kind not in (EVENTS if stream == "events" else ACTIONS):
            raise ValueError("unknown kind")
        fact["id"] = _identifier(row.get("id"))
        if kind in ("review", "pause") or stream == "actions":
            if not positive_int(row.get("pr")):
                raise ValueError("invalid PR")
            fact["pr"] = row["pr"]
        if kind in ("review", "pause"):
            if type(row.get("eligible")) is not bool:
                raise ValueError("invalid eligibility")
            fact["eligible"] = row["eligible"]
        if stream == "actions":
            trigger = row.get("trigger_kind")
            if (trigger not in ("review", "pause") or (trigger == "review" and kind in ("continue", "start"))
                    or (trigger == "pause" and kind in ("dispatch", "outcome"))):
                raise ValueError("invalid trigger")
            fact.update(trigger_kind=trigger, trigger_id=_identifier(row.get("trigger_id")),
                        obligation=_identifier(row.get("obligation")))
            if "final" in row:
                if type(row["final"]) is not bool:
                    raise ValueError("invalid final flag")
                fact["final"] = row["final"]
            if kind == "miss" and not fact.get("final"):
                gaps.append((stream, (kind, fact["id"]), "incomplete"))
                return None
        if row.get("at") is None:
            gaps.append((stream, (kind, fact["id"]), "incomplete"))
            return None
        instant = utc_instant(row["at"])
        if instant > observed_at:
            return None
        fact["at"] = _timestamp(instant)
    if row.get("source") is None:
        gaps.append((stream, (kind, fact.get("id")), "unavailable"))
        return None
    _source(repo, row["source"], fact.get("pr"))
    fact["source"] = row["source"]
    if stream == "events" and kind == "task" and (
            not re.fullmatch(r".+[:/#-]T[0-9]+", fact["id"]) or "/commit/" not in fact["source"]):
        raise ValueError("expected feature, task and revision")
    return fact


def load_evidence(args, *, live=None) -> Evidence:
    """Validate local input without fetching it or following any source reference."""
    path = args.replay or args.evidence
    observed_at = args.observed_at
    data = {}
    if path:
        try:
            if not path.is_file():
                raise ValueError("expected a regular file")
            data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields,
                              parse_constant=_invalid_constant)
        except (OSError, ValueError, RecursionError):
            raise ValueError("invalid or unreadable evidence file") from None
        if not isinstance(data, dict) or data.get("repo") != args.repo:
            raise ValueError("wrong repository")
        allowed = {"repo", "events", "actions", "coverage"}
        if args.replay:
            if not {"runs", "jobs", "observed_at"} <= data.keys():
                raise ValueError("missing history")
            allowed.update(("runs", "jobs", "observed_at"))
            observed_at = utc_instant(data["observed_at"])
            if observed_at > args.observed_at or any(w and w[1] > observed_at for w in (args.window, args.compare)):
                raise ValueError("invalid observation")
        if data.keys() - allowed:
            raise ValueError("unsupported fields")

    gaps = []
    live = {} if args.replay else live or {}
    history = data if args.replay else live
    runs = _distinct("runs", (_history(r, "runs", args.repo, observed_at) for r in _rows(history, "runs")),
                     ("id",), gaps)
    jobs = _distinct("jobs", (_history(j, "jobs", args.repo, observed_at) for j in _rows(history, "jobs")),
                     ("run_id", "run_attempt", "id"), gaps)
    attempts = {r["id"]: r.get("run_attempt") for r in runs}
    linked = []
    for job in jobs:
        run_id = job["run_id"]
        if run_id not in attempts or (attempts[run_id] and job["run_attempt"] > attempts[run_id]):
            gaps.append(("jobs", (run_id, job["run_attempt"], job["id"]), "unlinked"))
        else:
            linked.append(job)

    def facts(stream, keys):
        sources = (("live", live), ("replay" if args.replay else "supplied", data))
        rows = (_fact(row, stream, args.repo, observed_at, origin, gaps)
                for origin, source in sources for row in _rows(source, stream))
        return _distinct(stream, rows, keys, gaps)

    events = facts("events", ("kind", "id"))
    coverage = facts("coverage", ("kind", "start", "end"))
    triggers = {(e["pr"], e["kind"], e["id"]): e for e in events if e.get("eligible")}
    actions = []
    for action in facts("actions", ("kind", "id")):
        key = (action["pr"], action["trigger_kind"], action["trigger_id"])
        if key not in triggers or utc_instant(action["at"]) < utc_instant(triggers[key]["at"]):
            gaps.append(("actions", key, "ambiguous" if key in triggers else "unlinked"))
        else:
            actions.append(action)
    return Evidence(observed_at, runs, linked, events, actions, coverage, gaps)


SWEEP_PATH = ".github/workflows/sdd-triage-sweep.yml"
WAIT_JOB = "Wait for Copilot's review"
WAIT_STEP = "Wait until Copilot's review lands"


def _run_pages(repo, window, gaps):
    # GitHub's inclusive, second-resolution search is a superset of [start, end).
    start, end = window
    first = start.replace(microsecond=0)
    last = (end - timedelta(microseconds=1)).replace(microsecond=0)
    pending = [(first, last)]
    splits = 0
    while pending:
        left, right = pending.pop()
        bounds = f"{_timestamp(left)}..{_timestamp(right)}"
        page = read_pages(repo, "actions/runs", created=bounds)
        if page.gap == "capped" and left < right and splits < 64:
            middle = left + timedelta(seconds=(right - left) // timedelta(seconds=2))
            pending.extend([(middle + timedelta(seconds=1), right), (left, middle)])
            splits += 1
        elif page.gap:
            gaps.append(("runs", (bounds,), page.gap))
        # Preserve the parent's evidence if a subrange fails. Deduplicate by run ID.
        yield from page.records
        if page.gap in ("denied", "rate limited"):
            break


def collect_history(args, *, job_cache=None):
    evidence = load_evidence(args)
    if args.replay:
        return evidence
    cache = {} if job_cache is None else job_cache
    gaps = evidence.gaps
    runs = []
    for row in _run_pages(args.repo, args.window, gaps):
        try:
            run = _history(row, "runs", args.repo, args.observed_at)
        except ValueError:
            gaps.append(("runs", (row.get("id"),), "invalid metadata"))
            continue
        if run is None:
            continue
        if not run.get("created_at"):
            gaps.append(("runs", (run.get("id"),), "unattributed"))
        elif args.window[0] <= utc_instant(run["created_at"]) < args.window[1]:
            runs.append(run)
    evidence.runs = _distinct("runs", runs, ("id",), gaps)
    jobs = []
    if evidence.runs and any(reason == "rate limited" for _, _, reason in gaps):
        gaps.append(("jobs", (), "rate limited"))
        return evidence
    rate_limited = False
    for run in evidence.runs:
        if rate_limited:
            break
        run_id = run["id"]
        attempts = run.get("run_attempt")
        if not attempts or attempts > 100:
            gaps.append(("jobs", (run_id,), "unknown attempt count" if not attempts else "capped"))
        for attempt in range(1, min(attempts or 0, 100) + 1):
            key = (args.repo, run_id, attempt)
            if key not in cache:
                cache[key] = read_pages(args.repo, f"actions/runs/{run_id}/attempts/{attempt}/jobs")
            page = cache[key]
            if page.gap:
                gaps.append(("jobs", (run_id, attempt), page.gap))
            for row in page.records:
                if row.get("run_id", run_id) != run_id or row.get("run_attempt", attempt) != attempt:
                    gaps.append(("jobs", (run_id, attempt), "unlinked"))
                    continue
                try:
                    job = _history({"run_id": run_id, "run_attempt": attempt, **row}, "jobs",
                                   args.repo, args.observed_at)
                except ValueError:
                    gaps.append(("jobs", (run_id, attempt), "invalid metadata"))
                    continue
                jobs.append(job)
            if page.gap == "rate limited":
                rate_limited = True
                break
    evidence.jobs = _distinct("jobs", jobs, ("run_id", "run_attempt", "id"), gaps)
    return evidence


@dataclass
class Observation:
    run: dict
    job: dict
    spillover: bool


def window_runs(evidence, window):
    return {run["id"]: run for run in evidence.runs
            if run.get("created_at") and window[0] <= utc_instant(run["created_at"]) < window[1]}


def workflow_key(run):
    if run.get("workflow_id"):
        return f'id:{run["workflow_id"]}'
    return f'path:{run["path"]}' if run.get("path") else f'unknown:run-{run["id"]}'


def group_jobs(evidence, window):
    runs = window_runs(evidence, window)
    waiters = {(job["run_id"], job["run_attempt"]) for job in evidence.jobs
               if job.get("name") == WAIT_JOB and job.get("conclusion") != "skipped"}
    groups = {}
    for job in evidence.jobs:
        run = runs.get(job["run_id"])
        if not run:
            continue
        name = job.get("name") or f'unknown:job-{job["id"]}'
        variant = ""
        if run.get("path") == SWEEP_PATH:
            name = re.sub(r"^(Start review triage|Reconcile required CI) for PR #[0-9]+$", r"\1 for PR #", name)
            if (run["id"], job["run_attempt"]) in waiters:
                variant = "wait path"
        key = (workflow_key(run), run.get("event") or "unknown", variant, name, job["run_attempt"])
        spillover = any(job.get(k) and utc_instant(job[k]) >= window[1]
                        for k in ("attempt_created_at", "created_at", "started_at", "completed_at"))
        groups.setdefault(key, []).append(Observation(run, job, spillover))
    return groups


def _state(record):
    conclusion = record.get("conclusion")
    status = record.get("status")
    if conclusion in ("cancelled", "skipped"):
        return conclusion
    if conclusion == "action_required" or status in ("waiting", "action_required"):
        return "held"
    if conclusion or status == "completed":
        return "completed"
    if status in ("queued", "pending", "requested"):
        return "queued"
    if status == "in_progress":
        return "running"
    return "unknown"


def count_runs(runs):
    counts = Counter(_state(run) for run in runs)
    counts["created"] = len(runs)
    counts["outstanding"] = counts["queued"] + counts["running"]
    return counts


def _interval(start, end):
    if not start or not end:
        return "incomplete"
    seconds = (utc_instant(end) - utc_instant(start)).total_seconds()
    return seconds if seconds >= 0 else "ambiguous"


def _executed(step):
    if not step.get("started_at") or _state(step) in ("skipped", "queued", "held"):
        return False
    if step.get("status") == "in_progress" or step.get("conclusion") in ("success", "failure"):
        return True
    return bool(step.get("completed_at") and utc_instant(step["completed_at"]) > utc_instant(step["started_at"]))


def _creation_delay(run, job):
    if job["run_attempt"] == 1:
        return _interval(run.get("created_at"), job.get("created_at"))
    origin = job.get("attempt_created_at")
    if job["run_attempt"] == run.get("run_attempt") and run.get("attempt_created_at"):
        if origin and origin != run["attempt_created_at"]:
            return "ambiguous"
        origin = run["attempt_created_at"]
    if origin and _interval(run.get("created_at"), origin) == "ambiguous":
        return "ambiguous"
    return _interval(origin, job.get("created_at"))


def _wait_seconds(job, execution):
    if isinstance(execution, str):
        return execution
    spans = []
    for step in job.get("steps", []):
        if step.get("name") != WAIT_STEP or step.get("conclusion") == "skipped":
            continue
        if not step.get("started_at") or not step.get("completed_at"):
            return "incomplete"
        start, end = utc_instant(step["started_at"]), utc_instant(step["completed_at"])
        if not utc_instant(job["started_at"]) <= start <= end <= utc_instant(job["completed_at"]):
            return "ambiguous"
        if _executed(step):
            spans.append((start, end))
    if not spans:
        return "unavailable"
    total = timedelta()
    through = utc_instant(job["started_at"])
    for start, end in sorted(spans):
        if end > through:
            total += end - max(through, start)
            through = end
    return total.total_seconds()


@dataclass
class Measurements:
    counts: Counter
    samples: dict[str, list[tuple[Observation, float | str]]]

    @property
    def runner_seconds(self):
        measured = [v for _, v in self.samples["execution"] if not isinstance(v, str)]
        return sum(measured) if measured else None


def measure_jobs(rows):
    counts = Counter()
    samples = {key: [] for key in ("creation", "pickup", "execution", "wait")}
    for row in rows:
        run, job = row.run, row.job
        state = _state(job)
        counts["jobs"] += 1
        counts[state] += 1
        counts["spillover"] += row.spillover
        samples["creation"].append((row, _creation_delay(run, job)))
        if state in ("skipped", "held", "queued"):
            continue

        # A placeholder start on a skipped or unallocated job is not a pickup.
        allocated = (job.get("runner_id") or (job.get("runner_name") or "").strip()
                     or any(_executed(step) for step in job.get("steps", [])))
        start = job.get("started_at") if allocated else None
        if state == "cancelled":
            if start:
                counts["cancelled after start"] += 1
            elif not allocated and "runner_id" in job and not job.get("steps"):
                counts["cancelled before start"] += 1
                continue
            else:
                counts["cancelled unknown"] += 1
                continue
        if start:
            counts["started"] += 1
        pickup = _interval(job.get("created_at"), start)
        execution = _interval(start, None if state == "running" else job.get("completed_at"))
        if job.get("started_at") and not allocated:
            pickup = execution = "unavailable"
        samples["pickup"].append((row, pickup))
        samples["execution"].append((row, execution))
        if run.get("path") == SWEEP_PATH and job.get("name") == WAIT_JOB:
            samples["wait"].append((row, _wait_seconds(job, execution)))
    counts["outstanding"] = counts["queued"] + counts["running"]
    return Measurements(counts, samples)


METRICS = {"creation": "Job creation delay", "pickup": "Pickup", "execution": "Execution",
           "wait": "Evidenced wait (including polling)"}
STATES = ("cancelled", "skipped", "held", "outstanding", "queued", "running")


def _number(value):
    return "unavailable" if value is None else f"{value:.7f}".rstrip("0").rstrip(".")


def _distribution(samples):
    values = sorted(v for _, v in samples if not isinstance(v, str))
    gaps = Counter(v for _, v in samples if isinstance(v, str))
    size = len(values)
    # Nearest rank ceil(0.95 * n), converted to a zero-based index.
    stats = (f"median {_number(median(values))} s; p95 {_number(values[(95 * size - 1) // 100])} s"
             if values else "unavailable")
    return f"{size}/{len(samples)}; {stats}" + "".join(f"; {k} {gaps[k]}" for k in sorted(gaps))


def _label(text):
    # Encode Markdown syntax as entities without introducing new cells or mentions.
    return "".join(c if c.isalnum() or c in " ._:-/" else f"&#{ord(c)};" if c.isprintable() else " "
                   for c in text)


def _breakdown(counts, *, jobs=False, compact=False):
    fields = STATES
    if jobs:
        fields += ("cancelled before start", "cancelled after start", "cancelled unknown")
    return ", ".join(f"{key} {counts[key]}" for key in fields if not compact or counts[key]) or "—"


def _coverage(evidence, window):
    gaps = Counter((stream, reason) for stream, _, reason in evidence.gaps)
    for run in evidence.runs:
        if not run.get("created_at"):
            gaps["runs", "unattributed"] += 1
    for row in evidence.coverage:
        if (not row["complete"] and utc_instant(row["start"]) < window[1]
                and utc_instant(row["end"]) > window[0]):
            gaps[row["kind"], f'{row["origin"]} partial'] += 1
    return gaps


def _outliers(repo, samples):
    for key, label in METRICS.items():
        valid = [(row, v) for row, v in samples[key] if not isinstance(v, str)]
        if not valid:
            continue
        row, value = min(valid, key=lambda pair: (-pair[1], pair[0].job["id"]))
        job = row.job
        url = f'https://github.com/{repo}/actions/runs/{row.run["id"]}/job/{job["id"]}'
        yield f'- {label}: [{_number(value)} s · job {job["id"]}]({url})'


def render_baseline(args, evidence):
    window = args.window
    runs = window_runs(evidence, window)
    groups = group_jobs(evidence, window)
    measurements = measure_jobs(row for rows in groups.values() for row in rows)
    counts = measurements.counts
    gaps = _coverage(evidence, window)
    source = "offline replay (caller-supplied)" if args.replay else "live GitHub Actions"
    if args.evidence:
        source += " with caller-supplied evidence"
    coverage = "replay snapshot; completeness not inferred" if args.replay else "all requested pages read"
    if gaps:
        coverage = "partial — " + "; ".join(
            f"{stream}: {reason} ({count})" for (stream, reason), count in sorted(gaps.items()))
    missing_runs = not runs and any(stream == "runs" for stream, _ in gaps)
    missing_jobs = missing_runs or (not counts["jobs"] and any(stream == "jobs" for stream, _ in gaps))
    run_counts = count_runs(runs.values())
    summary = {
        "Created runs": "unavailable" if missing_runs else run_counts["created"],
        "Observed jobs": "unavailable" if missing_jobs else counts["jobs"],
        "Started jobs": "unavailable" if missing_jobs else counts["started"],
        "Runner-seconds": _number(measurements.runner_seconds),
        "Spillover jobs": "unavailable" if missing_jobs else counts["spillover"],
        **{label: _distribution(measurements.samples[key]) for key, label in METRICS.items()},
    }
    lines = [
        f"# Actions latency · {args.repo}", "",
        f"Original run creation in [{_timestamp(window[0])}, {_timestamp(window[1])}); "
        f"observed through {_timestamp(evidence.observed_at)} UTC. Source: {source}.",
        f"Coverage: {coverage}.", "",
        "| Metric | Baseline |", "| --- | --- |",
        *(f"| {label} | {value} |" for label, value in summary.items()), "",
        "Intervals show valid/eligible samples. Spillover includes job evidence at or beyond the window end. "
        "Runner-seconds sum measured execution, not wall time; wait is part of execution.", "",
        f'Runs: {"unavailable" if missing_runs else _breakdown(run_counts)}.', "",
        f'Jobs: {"unavailable" if missing_jobs else _breakdown(counts, jobs=True)}. '
        "Started cancellations also count as started. Outstanding includes queued and running.",
    ]
    if runs:
        by_workflow = {}
        for run in runs.values():
            key = (workflow_key(run), run.get("event") or "unknown")
            by_workflow.setdefault(key, []).append(run)
        lines.extend(["", "## Runs", "", "| Workflow | Event | Created | Status counts |", "| --- | --- | --- | --- |"])
        for (workflow, event), records in sorted(by_workflow.items()):
            lines.append(f"| {_label(workflow)} | {_label(event)} | {len(records)} | "
                         f"{_breakdown(count_runs(records), compact=True)} |")
    if groups:
        lines.extend(["", "## Jobs by attempt", "",
                      "| Workflow | Event | Path | Job | Attempt | Jobs | Started | Spillover | "
                      "Creation | Pickup | Execution | Wait | Status counts |",
                      "|" + " --- |" * 13])
        for (workflow, event, variant, name, attempt), rows in sorted(groups.items()):
            group = measure_jobs(rows)
            cells = [_label(workflow), _label(event), variant or "—", _label(name), attempt, len(rows),
                     group.counts["started"], group.counts["spillover"],
                     *(_distribution(group.samples[k]) for k in METRICS),
                     _breakdown(group.counts, jobs=True, compact=True)]
            lines.append("| " + " | ".join(map(str, cells)) + " |")
    outliers = list(_outliers(args.repo, measurements.samples))
    if outliers:
        lines.extend(["", "## Slowest observed jobs", "", *outliers])
    return "\n".join(lines)


def main(argv=None):
    args = parse_args(argv)
    cache = {}
    reports = []
    for window in (args.window, args.compare):
        if window is None:
            continue
        current = argparse.Namespace(**{**vars(args), "window": window})
        try:
            evidence = collect_history(current, job_cache=cache)
        except ValueError:
            print("error: invalid or unreadable evidence file", file=sys.stderr)
            return 2
        if not args.replay and not evidence.runs and any(g[0] == "runs" for g in evidence.gaps):
            print("error: primary Actions history unavailable", file=sys.stderr)
            return 1
        reports.append(render_baseline(current, evidence))
    print("\n\n".join(reports))
    return 0


if __name__ == "__main__":
    sys.exit(main())

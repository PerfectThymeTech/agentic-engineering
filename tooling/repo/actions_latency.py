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


def _updated_before(row, cutoff):
    try:
        return utc_instant(row.get("updated_at")) < cutoff
    except ValueError:
        return False


def read_pages(repo: str, path: str, *, created: str | None = None, updated_since: datetime | None = None) -> Pages:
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
        if len(page) < 100 or (path == "pulls" and updated_since and page and _updated_before(page[-1], updated_since)):
            # The updated-descending listing holds no later pull request updated since the cutoff.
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


@dataclass
class _DatedGap:
    identity: tuple
    origins: set

    def outside(self, window):
        return all(at and not window[0] <= utc_instant(at) < window[1] for at in self.origins)


def _distinct(stream, rows, keys, gaps):
    """Quarantine conflicting identities, retaining independent verified live facts."""
    indexed = {}
    conflicts = {}
    origin = {"events": "at", "runs": "created_at"}.get(stream)
    disputed_actions = set()
    for row in rows:
        if row is None:
            continue
        identity = tuple(row.get(k) for k in keys)
        if stream == "events" and "pr" in row:
            identity = (row["pr"], *identity)
        if stream == "events" and row["kind"] == "task":
            # A reopened task may be completed again in a different revision.
            identity = (*identity, row["source"])
        if stream == "actions" and row["kind"] == "dispatch":
            # One dispatched round can publish replies to several reviews.
            identity = (row["pr"], row["trigger_id"], *identity)
        if None in identity:
            if origin:
                identity = _DatedGap(identity, {row.get(origin)})
            gaps.append((stream, identity, "incomplete"))
            continue
        if identity in conflicts:
            if origin:
                conflicts[identity].origins.add(row.get(origin))
            if stream == "actions" and identity not in indexed:
                disputed_actions.add(_action_key(row))
            continue
        previous = indexed.setdefault(identity, row)
        if previous == row:
            continue
        supplement = previous.get("origin") == "live" and row.get("origin") == "supplied"
        if supplement and previous == dict(row, origin="live"):
            continue
        gap = _DatedGap(identity, {previous.get(origin), row.get(origin)}) if origin else identity
        conflicts[identity] = gap
        if not supplement:
            del indexed[identity]
        if stream == "actions" and not supplement:
            disputed_actions.update((_action_key(previous), _action_key(row)))
        else:
            gaps.append((stream, gap, "conflicting supplement" if supplement else "ambiguous"))
    gaps.extend((stream, key, "ambiguous") for key in sorted(disputed_actions))
    return list(indexed.values())


def _action_key(action):
    return (action["pr"], action["trigger_kind"], action["trigger_id"], action["kind"], action["obligation"])


def _timestamp(instant):
    return instant.isoformat().replace("+00:00", "Z")


def _history(row, stream, repo, observed_at):
    """Project GitHub metadata; retain partial records but not future endpoints."""
    fields = {
        "runs": ("id", "workflow_id", "run_attempt", "path", "event", "status", "conclusion",
                 "created_at", "attempt_created_at", "updated_at", "display_title"),
        "jobs": ("id", "run_id", "run_attempt", "name", "status", "conclusion", "runner_id",
                 "runner_name", "created_at", "started_at", "completed_at", "attempt_created_at"),
        "steps": ("name", "status", "conclusion", "started_at", "completed_at"),
    }
    if "repository" in row:
        repository = row["repository"]
        name = repository.get("full_name") if isinstance(repository, dict) else None
        # GitHub repository names are case-insensitive; responses use canonical capitalization.
        if not isinstance(name, str) or name.lower() != repo.lower():
            raise ValueError("wrong repository")
    if stream == "jobs" and not all(positive_int(row.get(k)) for k in ("run_id", "run_attempt")):
        raise ValueError("missing job linkage")
    record = {}
    if stream == "runs" and isinstance(row.get("pull_requests"), list):
        record["pull_requests"] = [{"number": pr["number"]} for pr in row["pull_requests"]
                                   if isinstance(pr, dict) and positive_int(pr.get("number"))]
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
    if stream == "runs" and "attempt_created_at" in future:
        record["attempt_after_observation"] = True
    if "started_at" in future or "completed_at" in future:
        record.pop("conclusion", None)
        record.pop("status", None)
    if stream == "jobs" and row.get("steps") is not None:
        steps = (_history(step, "steps", repo, observed_at) for step in _rows(row, "steps"))
        record["steps"] = [step for step in steps if step is not None]
    if "completed_at" in future and record.get("started_at") and row.get("conclusion") != "skipped":
        if stream == "steps" or _allocated(record):
            record["status"] = "in_progress"
    return record


def _future_jobs(gaps):
    """Attempts with at least one job record dropped because it was created after the observation."""
    return {identity[:2] for stream, identity, reason in gaps
            if stream == "jobs" and reason == "future" and len(identity) == 3}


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
        identity = (kind, fact["id"])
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
            identity = (fact["pr"], trigger, fact["trigger_id"], kind)
            if "final" in row:
                if type(row["final"]) is not bool:
                    raise ValueError("invalid final flag")
                fact["final"] = row["final"]
            if kind == "miss" and not fact.get("final"):
                gaps.append((stream, identity, "incomplete"))
                return None
        if row.get("at") is None:
            gaps.append((stream, identity, "incomplete"))
            return None
        instant = utc_instant(row["at"])
        if instant > observed_at:
            return None
        fact["at"] = _timestamp(instant)
    if row.get("source") is None:
        if stream == "events":
            identity = _DatedGap(identity, {fact["at"]})
        gaps.append((stream, identity if stream != "coverage" else (kind,), "unavailable"))
        return None
    _source(repo, row["source"], fact.get("pr"))
    fact["source"] = row["source"]
    if stream == "events" and kind == "task" and (
            not re.fullmatch(r".+[:/#-]T[0-9]+", fact["id"]) or "/commit/" not in fact["source"]):
        raise ValueError("expected feature, task and revision")
    return fact


def load_evidence(args, *, live=None, defer_links=False) -> Evidence:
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
    job_rows = []
    for row in _rows(history, "jobs"):
        try:
            job = _history(row, "jobs", args.repo, observed_at)
        except ValueError:
            raise
        if job is None:
            gaps.append(("jobs", (row.get("run_id"), row.get("run_attempt"), row.get("id")), "future"))
        else:
            job_rows.append(job)
    jobs = _distinct("jobs", job_rows, ("run_id", "run_attempt", "id"), gaps)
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
    actions = facts("actions", ("kind", "id"))
    evidence = Evidence(observed_at, runs, linked, events, actions, coverage, gaps)
    _runs_as_of(evidence, replay=bool(args.replay))
    if not defer_links:
        _link_actions(evidence)
    return evidence


def _link_actions(evidence):
    triggers = {(e["pr"], e["kind"], e["id"]): e for e in evidence.events if e.get("eligible")}
    linked = []
    for action in evidence.actions:
        key = (action["pr"], action["trigger_kind"], action["trigger_id"])
        if key not in triggers or utc_instant(action["at"]) < utc_instant(triggers[key]["at"]):
            evidence.gaps.append(("actions", (*key, action["kind"]), "ambiguous" if key in triggers else "unlinked"))
        else:
            linked.append(action)
    evidence.actions = linked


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


def collect_history(args, *, job_cache=None, defer_links=False):
    evidence = load_evidence(args, defer_links=defer_links)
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
        _runs_as_of(evidence)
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
                if job is None:
                    gaps.append(("jobs", (run_id, attempt, row.get("id")), "future"))
                else:
                    jobs.append(job)
            if page.gap == "rate limited":
                rate_limited = True
                break
    evidence.jobs = _distinct("jobs", jobs, ("run_id", "run_attempt", "id"), gaps)
    _runs_as_of(evidence)
    return evidence


TRIAGE_PATH = ".github/workflows/sdd-review-triage.lock.yml"
SESSION_PATH = "dynamic/copilot-swe-agent/copilot"
RELAY = re.compile(r"<!-- sdd-auto-continue:relay after=([1-9][0-9]{0,19}) approval=[0-9]+ "
                   r"session=[0-9]+ tasks=[0-9]+ passes=[0-9]+ -->$")


def _user(row):
    return row["user"] if isinstance(row.get("user"), dict) else {}


def _copilot(row):
    user = _user(row)
    return user.get("type") == "Bot" and user.get("login") in (
        "Copilot", "copilot-pull-request-reviewer", "copilot-pull-request-reviewer[bot]")


def _actions_bot(row):
    user = _user(row)
    return user.get("type") == "Bot" and user.get("login") == "github-actions[bot]"


def _workflow_footer(row, workflow):
    """Return the final gh-aw footer when the Actions bot posted it for `workflow`."""
    if not _actions_bot(row):
        return None
    body = row.get("body")
    if not isinstance(body, str):
        return None
    footers = re.findall(r"<!--\s*gh-aw-agentic-workflow:([^>]*?)-->", body)
    if footers and re.search(r"(?:^|[\s,])workflow_id:\s*" + re.escape(workflow) + r"[\s,]", footers[-1] + " "):
        return footers[-1]
    return None


def _triage_footer(comment):
    return _workflow_footer(comment, "sdd-review-triage")


def _spec_review(review):
    return _workflow_footer(review, "sdd-spec-review") is not None


class HandoffReader:
    """Cache reduced references, not GitHub comment bodies, across windows."""

    def __init__(self, args, job_cache=None):
        self.repo = args.repo
        self.base = f"https://github.com/{args.repo}"
        self.since = min(args.window[0], args.compare[0]) if args.compare else args.window[0]
        self.observed = args.observed_at
        self.prs = None
        self.pushes = []
        self.reviews = {}
        self.permissions = {}
        self.runs = {}
        self.session_jobs = {}
        self.session_job_gaps = set()
        self.session_job_future = set()
        self.job_cache = job_cache if job_cache is not None else {}
        self.gaps = []
        self.limited = False

    def _gap(self, stream, identity, reason):
        self.gaps.append((stream, (identity,), reason))
        if reason == "rate limited":
            self.limited = True

    def _pages(self, path, stream, pr=None, **kwargs):
        if self.limited:
            self._gap(stream, pr, "rate limited")
            return []
        page = read_pages(self.repo, path, **kwargs)
        if page.gap:
            self._gap(stream, pr, page.gap)
        return page.records

    def _time(self, value, stream, pr, *, allow_earlier=False):
        try:
            instant = utc_instant(value)
        except ValueError:
            self._gap(stream, pr, "incomplete")
            return None
        if instant <= self.observed and (allow_earlier or instant >= self.since):
            return _timestamp(instant)
        return None

    def _discover(self):
        numbers = set()
        for event in self._pages("events", "events"):
            payload = event.get("payload")
            if event.get("type") == "PushEvent":
                at = self._time(event.get("created_at"), "push", event["id"])
                if not at:
                    continue
                push = payload.get("push_id") if isinstance(payload, dict) else None
                head = payload.get("head") if isinstance(payload, dict) else None
                if not positive_int(push) or not isinstance(head, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", head):
                    self._gap("push", event["id"], "incomplete")
                    continue
                self.pushes.append(dict(kind="push", id=str(push), at=at, origin="live",
                                        source=f"{self.base}/commit/{head}"))
                continue
            if not isinstance(payload, dict):
                continue
            for key in ("pull_request", "issue"):
                pr = payload.get(key)
                if isinstance(pr, dict) and (key == "pull_request" or "pull_request" in pr):
                    if positive_int(pr.get("number")):
                        numbers.add(pr["number"])
        for pr in self._pages("pulls", "pulls", updated_since=self.since):
            number = pr.get("number")
            if positive_int(number):
                try:
                    if utc_instant(pr.get("updated_at")) >= self.since:
                        numbers.add(number)
                except ValueError:
                    self._gap("pulls", number, "incomplete")
            else:
                self._gap("pulls", None, "incomplete")
        return numbers

    def _run(self, run_id):
        if run_id not in self.runs and self.limited:
            self._gap("actions", run_id, "rate limited")
            return {}
        if run_id not in self.runs and not self.limited:
            data, gap = _get_page(f"repos/{self.repo}/actions/runs/{run_id}")
            run = None
            if isinstance(data, dict) and data.get("id") == run_id:
                try:
                    run = _history(data, "runs", self.repo, self.observed)
                except ValueError:
                    pass
            if not run:
                self._gap("actions", run_id, gap or "unavailable run")
            self.runs[run_id] = run
        return self.runs.get(run_id) or {}

    def _review_facts(self, pr):
        comments = self._pages(f"pulls/{pr}/comments", "review comments", pr)
        reviews = [r for r in self._pages(f"pulls/{pr}/reviews", "reviews", pr) if r.get("state") != "PENDING"]
        # Spec-conformance reviews come from the Actions bot with a final sdd-spec-review footer.
        spec = {r["id"] for r in reviews if positive_int(r.get("id")) and _spec_review(r)}
        roots = {c["id"]: c["pull_request_review_id"] for c in comments
                 if not c.get("in_reply_to_id") and positive_int(c.get("pull_request_review_id"))
                 and (_copilot(c) or (_actions_bot(c) and c["pull_request_review_id"] in spec))
                 and self._time(c.get("created_at"), "review comments", pr, allow_earlier=True)}
        eligible = set(roots.values())
        events, actions = [], []
        for review in reviews:
            # Earlier submissions stay linkable; window filters exclude them from measurements.
            at = self._time(review.get("submitted_at"), "reviews", pr, allow_earlier=True)
            if at:
                rid = review["id"]
                events.append(dict(kind="review", id=str(rid), pr=pr, at=at, origin="live",
                                   eligible=rid in eligible and (_copilot(review) or rid in spec),
                                   source=f"{self.base}/pull/{pr}#pullrequestreview-{rid}"))
        first_reply, human, served = {}, {}, {}
        for reply in comments:
            thread = reply.get("in_reply_to_id")
            if positive_int(thread):
                try:
                    order = (utc_instant(reply.get("created_at")), reply["id"])
                except (ValueError, KeyError):
                    order = None
                if _triage_footer(reply):
                    if order and (thread not in first_reply or order < first_reply[thread]):
                        first_reply[thread] = order
                elif _user(reply).get("type") == "User":
                    human.setdefault(thread, []).append(order)
        for reply in comments:
            thread = reply.get("in_reply_to_id")
            if not positive_int(thread):
                continue
            footer = _triage_footer(reply)
            if not footer:
                continue
            at = self._time(reply.get("created_at"), "outcome", pr)
            if not at:
                continue
            if thread not in roots:
                self._gap("outcome", pr, "unlinked")
                continue
            trigger = str(roots[thread])
            # Intervening input may be a new request, so a later round is neither a duplicate nor proven actionable.
            order = (utc_instant(at), reply["id"])
            if order > first_reply[thread] and any(not other or first_reply[thread] < other < order
                                                   for other in human.get(thread, ())):
                self.gaps.append(("actions", (pr, "review", trigger, "follow-up"), "ambiguous follow-up"))
                continue
            common = dict(pr=pr, trigger_kind="review", trigger_id=trigger, origin="live")
            actions.append(dict(common, kind="outcome", id=str(reply["id"]), at=at, obligation=f"thread:{thread}",
                                source=f'{self.base}/pull/{pr}#discussion_r{reply["id"]}'))
            match = re.search(r"(?:^|[\s,])run:\s*" + re.escape(self.base)
                              + r"/actions/runs/([1-9][0-9]{0,19})(?=[\s,]|$)", footer, re.IGNORECASE)
            if not match:
                self._gap("dispatch", pr, "unlinked")
                continue
            run_id = int(match[1])
            run = self._run(run_id)
            if (run.get("event") != "workflow_dispatch" or run.get("path") != TRIAGE_PATH
                    or not run.get("created_at") or utc_instant(run["created_at"]) > utc_instant(at)):
                self._gap("dispatch", pr, "unverified")
                continue
            dispatch = served.setdefault((trigger, run_id), (dict(
                common, kind="dispatch", id=str(run_id), at=run["created_at"], obligation="triage",
                source=f"{self.base}/actions/runs/{run_id}"), set()))
            dispatch[1].add(thread)
        # A later run that serves only other threads may be an overflow batch, not repeated work.
        handled = {}
        for (trigger, run_id), (dispatch, threads) in sorted(
                served.items(), key=lambda item: (utc_instant(item[1][0]["at"]), item[0][1])):
            earlier = handled.setdefault(trigger, set())
            if earlier and not threads & earlier:
                self.gaps.append(("actions", (pr, "review", trigger, "batch"), "ambiguous batch"))
            else:
                actions.append(dispatch)
            earlier |= threads
        return events, actions

    def _writer(self, user):
        login = user.get("login")
        if (user.get("type") != "User" or not isinstance(login, str)
                or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", login)):
            return False
        if login not in self.permissions and self.limited:
            self._gap("permission", login, "rate limited")
            return False
        if login not in self.permissions:
            data, gap = _get_page(f"repos/{self.repo}/collaborators/{login}/permission")
            if gap:
                self._gap("permission", None, gap)
            self.permissions[login] = isinstance(data, dict) and any(
                data.get(k) in ("admin", "maintain", "write") for k in ("role_name", "permission"))
        return self.permissions[login]

    def _relays(self, pr):
        for comment in self._pages(f"issues/{pr}/comments", "issue comments", pr):
            body = comment.get("body")
            if not isinstance(body, str) or not body.startswith("@copilot continue:"):
                continue
            marker = RELAY.search(body.rstrip())
            if not marker or body.count("<!-- sdd-auto-continue:relay") != 1:
                continue
            at = self._time(comment.get("created_at"), "continue", pr)
            if not at:
                continue
            if (comment.get("updated_at", comment["created_at"]) != comment["created_at"]
                    or not self._writer(_user(comment))):
                self._gap("continue", pr, "unverified")
                continue
            yield dict(kind="continue", pr=pr, trigger_kind="pause", trigger_id=marker[1],
                       id=str(comment["id"]), at=at, origin="live", obligation="continuation",
                       source=f'{self.base}/pull/{pr}#issuecomment-{comment["id"]}')

    def _pause(self, relay):
        pr, run_id = relay["pr"], int(relay["trigger_id"])
        run = self._run(run_id)
        attempts = run.get("run_attempt")
        if (run.get("path") != SESSION_PATH or not positive_int(attempts)
                or {"number": pr} not in run.get("pull_requests", [])):
            self._gap("pause", pr, "incomplete")
            return None
        matches = []
        incomplete = attempts > 100
        relay_at = utc_instant(relay["at"])
        for attempt in range(1, min(attempts, 100) + 1):
            key = (run_id, attempt)
            if key not in self.session_jobs:
                # A session can begin before the run window and pause within it.
                path = f"actions/runs/{run_id}/attempts/{attempt}/jobs"
                cached = self.job_cache.get((self.repo, run_id, attempt))
                before = len(self.gaps)
                if cached is None:
                    records = self._pages(path, "pause", pr)
                else:
                    records = cached.records
                    if cached.gap:
                        self._gap("pause", pr, cached.gap)
                self.session_jobs[key] = []
                if len(self.gaps) != before:
                    self.session_job_gaps.add(key)
                for job in records:
                    if job.get("run_id") != run_id or job.get("run_attempt") != attempt:
                        self.session_job_gaps.add(key)
                        continue
                    try:
                        record = _history(job, "jobs", self.repo, self.observed)
                    except ValueError:
                        self.session_job_gaps.add(key)
                        continue
                    if record:
                        self.session_jobs[key].append(record)
                    else:
                        self.session_job_future.add(key)
            incomplete |= key in self.session_job_gaps
            if any(not isinstance(j.get("name"), str) or not j["name"]
                   or not positive_int(j.get("id")) for j in self.session_jobs[key]):
                incomplete = True
            jobs = [j for j in self.session_jobs[key] if j.get("name") == "copilot"]
            if not jobs and attempt > 1 and key not in self.session_job_gaps:
                # A retry proven later than the relay cannot hold the paused session.
                if not self.session_jobs[key] and key in self.session_job_future:
                    continue
                if attempt == attempts and run.get("attempt_after_observation"):
                    continue
                origins = {j.get("attempt_created_at") for j in self.session_jobs[key]}
                if attempt == attempts:
                    origins.add(run.get("attempt_created_at"))
                origins.discard(None)
                if origins and all(utc_instant(at) > relay_at for at in origins):
                    continue
            if not jobs:
                incomplete = True
            for job in jobs:
                if job.get("started_at") and utc_instant(job["started_at"]) > relay_at:
                    continue
                if job.get("completed_at") and utc_instant(job["completed_at"]) > relay_at:
                    continue
                if (_state(job) in ("completed", "cancelled") and _allocated(job)
                        and isinstance(_interval(job.get("started_at"), job.get("completed_at")), float)):
                    matches.append(job)
                else:
                    incomplete = True
        if len(matches) > 1:
            self._gap("pause", pr, "ambiguous")
            return None
        if incomplete or not matches:
            self._gap("pause", pr, "incomplete")
            return None
        job = matches[0]
        return dict(kind="pause", pr=pr, id=str(run_id), at=job["completed_at"], eligible=True, origin="live",
                    source=f'{self.base}/actions/runs/{run_id}/job/{job["id"]}')

    def register(self, evidence):
        if self.prs is None:
            self.prs = self._discover()
        jobs = {}
        for job in evidence.jobs:
            jobs.setdefault(job["run_id"], {}).setdefault(job["run_attempt"], []).append(job)
        future = _future_jobs(evidence.gaps)
        for run in evidence.runs:
            self.runs[run["id"]] = run
            self.prs.update(pr["number"] for pr in run.get("pull_requests", []))
            if run.get("path") == SESSION_PATH:
                retained = jobs.get(run["id"], {})
                for attempt in sorted(retained.keys() | {a for r, a in future if r == run["id"]}):
                    key = (run["id"], attempt)
                    if key not in self.session_jobs:
                        self.session_jobs[key] = retained.get(attempt, [])
                        if key in future:
                            self.session_job_future.add(key)
                        if any(stream == "jobs" and reason != "future"
                               and (not identity or identity[0] == run["id"]
                                    and (len(identity) == 1 or identity[1] == key[1]))
                               for stream, identity, reason in evidence.gaps):
                            self.session_job_gaps.add(key)
        self.prs.update(e["pr"] for e in evidence.events if "pr" in e)

    def add_to(self, evidence):
        self.register(evidence)
        events, actions = self.pushes.copy(), []
        for pr in sorted(self.prs):
            if pr not in self.reviews:
                self.reviews[pr] = (*self._review_facts(pr), list(self._relays(pr)))
            reviews, replies, relays = self.reviews[pr]
            events.extend(reviews)
            actions.extend(replies)
            for relay in relays:
                pause = self._pause(relay)
                if pause:
                    events.append(pause)
                actions.append(relay)
        evidence.gaps.extend(self.gaps)
        evidence.events = _distinct("events", events + evidence.events, ("kind", "id"), evidence.gaps)
        evidence.actions = _distinct("actions", actions + evidence.actions, ("kind", "id"), evidence.gaps)
        _link_actions(evidence)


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


def _runs_as_of(evidence, *, replay=False):
    """Reconcile each run's latest attempt with its jobs at the observation cutoff."""
    partial, everything = set(), False
    for stream, identity, reason in evidence.gaps:
        if stream != "jobs" or isinstance(identity, _DatedGap):
            continue
        if not identity or reason == "rate limited":
            everything = True
        else:
            partial.add(identity[:2] if len(identity) > 1 else (identity[0], None))
    # Partial includes attempts whose jobs were dropped as future-dated.
    gapped = {run_id for run_id, _ in partial}
    attempts = {}
    for job in evidence.jobs:
        attempts.setdefault((job["run_id"], job["run_attempt"]), set()).add(_state(job))
    for run in evidence.runs:
        if _state(run) not in ("completed", "cancelled", "skipped"):
            continue
        key = (run["id"], run.get("run_attempt"))
        run_attempts = {attempt: states for (run_id, attempt), states in attempts.items()
                        if run_id == run["id"]}
        observable = sorted(run_attempts)
        states = run_attempts.get(key[1], set())
        if key in partial or (key[0], None) in partial:
            states = set()
        if not states and observable:
            states = run_attempts[observable[-1]]
        # The final run state can postdate the cutoff; retained jobs show what was still outstanding.
        if "running" in states:
            status = "in_progress"
        elif "queued" in states:
            status = "queued"
        elif (not observable and not everything and run["id"] not in gapped and positive_int(key[1])
              and run.get("updated_at") and run.get("created_at") and not run.get("attempt_after_observation")
              and not (replay and _coverage_gap(evidence, "jobs", _instant(run["created_at"]),
                                                require_record=True))):
            # A complete, empty job list keeps a final state last updated by the cutoff.
            continue
        elif everything or key in partial or (run["id"], None) in partial or "unknown" in states or not observable:
            status = "unknown"
        else:
            continue
        run.pop("conclusion", None)
        run.pop("status", None)
        if status:
            run["status"] = status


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


def _allocated(job):
    return (job.get("runner_id") or (job.get("runner_name") or "").strip()
            or any(_executed(step) for step in job.get("steps", [])))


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
        allocated = _allocated(job)
        start = job.get("started_at") if allocated else None
        if state == "cancelled":
            if start:
                counts["cancelled after start"] += 1
            elif not allocated and job.get("runner_id") == 0 and not job.get("steps"):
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


DENOMINATORS = {"push": ("push", "Pushes"), "review": ("review", "Reviews"), "task": ("completed task", "Completed tasks")}
NUMERATORS = {"runs": "Runs", "jobs": "Started jobs", "seconds": "Runner-seconds"}


@dataclass
class Workload:
    counts: dict
    gaps: dict
    supplied: Counter

    def rate(self, numerator, denominator):
        if numerator in self.gaps or denominator in self.gaps or not self.counts[denominator]:
            return None
        return self.counts[numerator] / self.counts[denominator]


def _window_gaps(evidence, window):
    outside = {run["id"] for run in evidence.runs if run.get("created_at")
               and not window[0] <= utc_instant(run["created_at"]) < window[1]}
    outside.update(gap.identity[0] for stream, gap, _ in evidence.gaps
                   if stream == "runs" and isinstance(gap, _DatedGap) and gap.outside(window))
    other_triggers = {(event["pr"], event["kind"], event["id"]) for event in evidence.events
                      if "pr" in event and not window[0] <= utc_instant(event["at"]) < window[1]}
    for stream, identity, reason in evidence.gaps:
        if isinstance(identity, _DatedGap):
            if identity.outside(window):
                continue
            identity = identity.identity
        if stream == "actions" and identity[:3] in other_triggers:
            continue
        if stream == "jobs" and identity and identity[0] in outside:
            continue
        if stream == "coverage" and len(identity) == 3:
            if utc_instant(identity[1]) >= window[1] or utc_instant(identity[2]) <= window[0]:
                continue
        yield stream, identity, reason


def _instant(at):
    start = utc_instant(at)
    return start, start + timedelta(microseconds=1)


def _coverage_gap(evidence, kind, window, *, require_record):
    """Only a continuous, non-conflicting set of records covers a window."""
    start, end = window
    through = start
    intervals = sorted((utc_instant(row["start"]), utc_instant(row["end"]), row["complete"])
                       for row in evidence.coverage if row["kind"] == kind)
    for left, right, complete in intervals:
        if left >= end or right <= start:
            continue
        if not complete:
            return "partial coverage"
        if left <= through:
            through = max(through, right)
    if require_record and through < end:
        return "partial coverage" if through > start else "coverage unavailable"
    return None


def measure_workload(evidence, window, runs, measurements, *, replay):
    first = {}
    for event in evidence.events:
        kind = event["kind"]
        if kind not in DENOMINATORS:
            continue
        identity = (kind, event.get("pr"), event["id"])
        observation = (utc_instant(event["at"]), event["origin"])
        first[identity] = min(observation, first.get(identity, observation))
    # A quarantined record still dates its identity; each disputed time is a possible first occurrence.
    disputed = {}
    for stream, gap, reason in evidence.gaps:
        if (stream != "events" or reason not in ("ambiguous", "conflicting supplement")
                or not isinstance(gap, _DatedGap) or not all(gap.origins)):
            continue
        pr, rest = (gap.identity[0], gap.identity[1:]) if positive_int(gap.identity[0]) else (None, gap.identity)
        if rest[0] in DENOMINATORS:
            disputed.setdefault((rest[0], pr, rest[1]), set()).update(utc_instant(at) for at in gap.origins)
    counts = Counter()
    supplied = Counter()
    unresolved = set()
    for identity in first.keys() | disputed.keys():
        kind = identity[0]
        at, origin = first.get(identity, (None, None))
        candidates = {min(c, at) if at else c for c in disputed.get(identity, ())} or {at}
        inside = {window[0] <= c < window[1] for c in candidates}
        if len(inside) > 1:
            unresolved.add(kind)
        elif inside.pop():
            counts[kind] += 1
            if origin == "supplied" and at in candidates:
                supplied[kind] += 1
    counts["runs"] = len(runs)
    counts["jobs"] = measurements.counts["started"]
    counts["seconds"] = measurements.runner_seconds

    # Live Actions pages have checked totals. The limited events feed, PR
    # discovery and a replay snapshot cannot by themselves prove coverage.
    gaps = {}
    for kind in ("runs", "jobs", *DENOMINATORS):
        reason = _coverage_gap(evidence, kind, window, require_record=replay or kind in DENOMINATORS)
        if reason:
            gaps[kind] = reason
    if any(not run.get("created_at") for run in evidence.runs):
        gaps["runs"] = "unattributed runs"
    for kind in unresolved:
        gaps[kind] = "partial evidence"
    for stream, identity, _ in _window_gaps(evidence, window):
        if stream == "coverage":
            stream = identity[0]
        if stream == "events" and len(identity) >= 2:
            stream = identity[1] if positive_int(identity[0]) else identity[0]
        if stream == "events" and identity in ((), (None,)):
            gaps["push"] = "partial discovery"
        elif stream in ("events", "handoffs"):
            gaps["push"] = gaps["review"] = "partial discovery"
        elif stream in ("pulls", "reviews", "review comments", "issue comments"):
            gaps["review"] = "partial discovery"
        elif stream in ("runs", "jobs", *DENOMINATORS):
            gaps[stream] = "partial evidence"
    if "runs" in gaps:
        gaps["jobs"] = "partial run history"
    elif measurements.counts["cancelled unknown"] or len(measurements.samples["execution"]) != counts["jobs"]:
        gaps["jobs"] = "unknown starts"
    if "jobs" in gaps:
        gaps["seconds"] = gaps["jobs"]
    elif counts["seconds"] is None or any(isinstance(v, str) for _, v in measurements.samples["execution"]):
        gaps["seconds"] = "incomplete execution"
    return Workload(counts, gaps, supplied)


HANDOFF_METRICS = {"dispatch": "Review → dispatch", "outcome": "Review → published outcome",
                   "continue": "Pause → continuation request", "start": "Pause → next session start"}
ENDPOINTS = {"review": ("dispatch", "outcome"), "pause": ("continue", "start")}


@dataclass
class Handoffs:
    counts: Counter
    samples: dict
    details: list


def _followup_covered(evidence, event):
    start = utc_instant(event["at"])
    comments = "review comments" if event["kind"] == "review" else "issue comments"
    for stream, identity, _ in evidence.gaps:
        if stream == "handoffs" or (stream == comments and identity == (event["pr"],)):
            return False
        # Quarantined or unsourced action coverage leaves the follow-up period unproven.
        if stream == "coverage" and identity[0] == "actions" and (
                len(identity) != 3 or utc_instant(identity[2]) > start):
            return False
    period = (start, max(evidence.observed_at, start + timedelta(microseconds=1)))
    return _coverage_gap(evidence, "actions", period, require_record=True) is None


def measure_handoffs(evidence, window):
    counts = Counter()
    samples = {kind: [] for kind in HANDOFF_METRICS}
    details = []
    by_trigger = {}
    for action in evidence.actions:
        key = (action["pr"], action["trigger_kind"], action["trigger_id"])
        by_trigger.setdefault(key, []).append(action)
    missing = {}
    disputed = {}
    for stream, identity, reason in evidence.gaps:
        if stream == "actions" and len(identity) >= 4:
            missing.setdefault(identity[:3], {})[identity[3]] = reason
            if len(identity) == 5:
                disputed.setdefault(identity[:3], set()).add(identity[3:])

    requests = [event for event in evidence.events if event.get("eligible")
                and window[0] <= utc_instant(event["at"]) < window[1]]
    for event in sorted(requests, key=lambda e: (utc_instant(e["at"]), e["pr"], e["kind"], e["id"])):
        key = (event["pr"], event["kind"], event["id"])
        counts["requests"] += 1
        stages = ENDPOINTS[event["kind"]]
        failures = missing.get(key, {}).copy()
        covered = _followup_covered(evidence, event)
        actions = sorted(by_trigger.get(key, []), key=lambda a: (utc_instant(a["at"]), a["id"], a["kind"]))
        # A dispatch and publication are separate stages; multiple threads may each need a reply.
        obligations = {}
        for kind, obligation in disputed.get(key, ()):
            obligations.setdefault(obligation, set()).add(kind)
        for action in actions:
            obligations.setdefault(action["obligation"], set()).add(action["kind"])
        # A final miss contradicts the trigger's terminal stage; the initiation stays independent.
        terminal = {stages[1], "noop", "miss"}
        conflicts = {name for name, kinds in obligations.items()
                     if "miss" in kinds and ({stages[1], "noop"} & kinds)
                     or "noop" in kinds and stages[1] in kinds}
        first = {}
        seen = set()
        references = []
        resolved = False
        for action in actions:
            kind, obligation = action["kind"], action["obligation"]
            if obligation in conflicts and kind in terminal:
                failures[kind] = "ambiguous"
                continue
            if (kind, obligation) in seen:
                if kind != "miss":
                    counts["duplicates"] += 1
                    references.append((action, "duplicate "))
                continue
            references.append((action, ""))
            seen.add((kind, obligation))
            first.setdefault(kind, action)
            if kind in ("outcome", "noop", "miss", "start"):
                resolved = True
                counts[{"outcome": "actionable", "noop": "no-op", "miss": "missed", "start": "started"}[kind]] += 1
        if conflicts or not resolved:
            pending = not failures and covered
            counts["outstanding" if pending else "unknown"] += 1
        for stage in stages:
            endpoint = first.get(stage)
            if endpoint:
                value = _interval(event["at"], endpoint["at"])
                counts["spillover"] += utc_instant(endpoint["at"]) >= window[1]
            else:
                value = failures.get(stage, "incomplete" if covered else "unavailable")
            samples[stage].append(((event, endpoint), value))
        details.append((event, references, conflicts))
    return Handoffs(counts, samples, details)


METRICS = {"creation": "Job creation delay", "pickup": "Pickup", "execution": "Execution",
           "wait": "Evidenced wait (including polling)"}
STATES = ("cancelled", "skipped", "held", "outstanding", "queued", "running", "unknown")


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
    gaps = Counter((stream, reason) for stream, _, reason in _window_gaps(evidence, window))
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


def _handoff_lines(handoffs, window):
    if not handoffs.details:
        yield "No eligible requests observed; outcomes unavailable."
        return
    fields = ("requests", "actionable", "no-op", "duplicates", "missed", "outstanding", "unknown")
    yield "Observed: " + ", ".join(f"{k} {handoffs.counts[k]}" for k in fields) + "."
    yield ""
    for event, references, conflicts in handoffs.details:
        links = []
        for action, prefix in references:
            spill = " · spillover" if utc_instant(action["at"]) >= window[1] else ""
            links.append(f'[{prefix}{action["kind"]} · {action["origin"]}{spill}]({action["source"]})')
        if conflicts:
            links.append("ambiguous")
        yield (f'- [PR #{event["pr"]} {event["kind"]} · {event["origin"]}]({event["source"]}): '
               + (", ".join(links) or "no linked action"))
    for kind, label in HANDOFF_METRICS.items():
        valid = [(pair, v) for pair, v in handoffs.samples[kind] if not isinstance(v, str)]
        if valid:
            (trigger, action), value = min(valid, key=lambda item: (-item[1], item[0][1]["id"]))
            yield (f'- Slowest {label}: [trigger]({trigger["source"]}) → '
                   f'[{_number(value)} s]({action["source"]})')


@dataclass
class WindowReport:
    name: str
    window: list
    summary: dict
    workflows: dict
    groups: dict
    coverage: str
    partial: bool
    statuses: str
    outliers: list
    handoffs: list


def _window_report(args, evidence, window, name):
    runs = window_runs(evidence, window)
    groups = group_jobs(evidence, window)
    measurements = measure_jobs(row for rows in groups.values() for row in rows)
    handoffs = measure_handoffs(evidence, window)
    workload = measure_workload(evidence, window, runs, measurements, replay=bool(args.replay))
    counts = measurements.counts
    gaps = _coverage(evidence, window)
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
        **{label: _distribution(handoffs.samples[key]) for key, label in HANDOFF_METRICS.items()},
        "Spillover handoff endpoints": handoffs.counts["spillover"] if handoffs.details else "unavailable",
    }
    for kind, (label, plural) in DENOMINATORS.items():
        total = workload.counts[kind]
        reason = workload.gaps.get(kind)
        summary[plural] = total
        if reason:
            summary[plural] = f"{total} observed; {reason}" if total else reason
        if workload.supplied[kind]:
            coverage += f"; {label}: {workload.supplied[kind]} supplied"
        for numerator, title in NUMERATORS.items():
            rate = workload.rate(numerator, kind)
            gap = reason or ("zero denominator" if not total else workload.gaps.get(numerator))
            summary[f"{title} per {label}"] = f"unavailable ({gap})" if gap else _number(rate)

    by_workflow = {}
    for run in runs.values():
        key = (workflow_key(run), run.get("event") or "unknown")
        by_workflow.setdefault(key, []).append(run)
    statuses = (f'Runs: {"unavailable" if missing_runs else _breakdown(run_counts)}. '
                f'Jobs: {"unavailable" if missing_jobs else _breakdown(counts, jobs=True)}.')
    incomplete = any(isinstance(value, str) for samples in (measurements.samples, handoffs.samples)
                     for rows in samples.values() for _, value in rows)
    return WindowReport(name, window, summary, by_workflow, groups, coverage, bool(gaps or workload.gaps or incomplete),
                        statuses, list(_outliers(args.repo, measurements.samples)), list(_handoff_lines(handoffs, window)))


def _comparison_notes(before, after):
    reasons = []
    if before.window[1] - before.window[0] != after.window[1] - after.window[0]:
        reasons.append("different window lengths")
    if before.workflows.keys() != after.workflows.keys() or before.groups.keys() != after.groups.keys():
        reasons.append("unmatched workflow or job groups")
    if (any(before.summary[k] != after.summary[k] for _, k in DENOMINATORS.values())
            or any(len(before.groups[k]) != len(after.groups[k]) for k in before.groups.keys() & after.groups.keys())
            or any(len(before.workflows[k]) != len(after.workflows[k])
                   for k in before.workflows.keys() & after.workflows.keys())):
        reasons.append("different workload counts")
    if before.partial or after.partial:
        reasons.append("partial or unavailable coverage")
    if any(r.summary["Spillover jobs"] not in (0, "unavailable")
           or r.summary["Spillover handoff endpoints"] not in (0, "unavailable") for r in (before, after)):
        reasons.append("spillover")
    if reasons:
        yield "Comparison inconclusive: " + "; ".join(reasons) + "."
    yield "Compare like groups only. Observed differences do not establish causation."


def _group_lines(reports):
    workflows = sorted({key for report in reports for key in report.workflows})
    if workflows:
        yield "## Runs"
        yield ""
        yield "| Workflow | Event | Window | Created | Status counts |"
        yield "| --- | --- | --- | --- | --- |"
        for key in workflows:
            for report in reports:
                records = report.workflows.get(key)
                if records:
                    yield (f"| {_label(key[0])} | {_label(key[1])} | {report.name} | {len(records)} | "
                           f"{_breakdown(count_runs(records), compact=True)} |")
        yield ""
    groups = sorted({key for report in reports for key in report.groups})
    if groups:
        yield "## Jobs by attempt"
        yield ""
        yield ("| Workflow | Event | Path | Job | Attempt | Window | Jobs | Started | Spillover | "
               "Creation | Pickup | Execution | Wait | Status counts |")
        yield "|" + " --- |" * 14
        for key in groups:
            workflow, event, variant, name, attempt = key
            for report in reports:
                rows = report.groups.get(key)
                if not rows:
                    continue
                group = measure_jobs(rows)
                cells = [_label(workflow), _label(event), variant or "—", _label(name), attempt, report.name, len(rows),
                         group.counts["started"], group.counts["spillover"],
                         *(_distribution(group.samples[k]) for k in METRICS),
                         _breakdown(group.counts, jobs=True, compact=True)]
                yield "| " + " | ".join(map(str, cells)) + " |"
        yield ""


def render_baseline(args, evidence, comparison=None):
    reports = [_window_report(args, evidence, args.window, "Baseline")]
    if comparison is not None:
        reports.append(_window_report(args, comparison, args.compare, "Comparison"))
    source = "offline replay (caller-supplied)" if args.replay else "live GitHub Actions"
    if args.evidence:
        source += " with caller-supplied evidence and coverage"
    lines = [
        f"# Actions latency · {args.repo}", "",
        f"Source: {source}. Observed through {_timestamp(evidence.observed_at)} UTC. "
        "Windows include original run creation, request triggers and workload events by their own times.", "",
        *(f"- {r.name}: [{_timestamp(r.window[0])}, {_timestamp(r.window[1])}). Coverage: {r.coverage}."
          for r in reports), "",
        "| Metric | " + " | ".join(r.name for r in reports) + " |", "|" + " --- |" * (len(reports) + 1),
        *(f"| {label} | " + " | ".join(str(r.summary[label]) for r in reports) + " |"
          for label in reports[0].summary), "",
        *(_comparison_notes(*reports) if comparison is not None else ()), "",
        "Intervals show valid/eligible samples. Spillover includes job evidence at or beyond the window end. "
        "Runner-seconds sum measured execution, not wall time; wait is part of execution.", "",
        "Started cancellations also count as started. Outstanding includes queued and running.", "",
        *(f"- {r.name} — {r.statuses}" for r in reports), "", *_group_lines(reports),
    ]
    for report in reports:
        if report.outliers:
            lines.extend([f"## Slowest observed jobs · {report.name}", "", *report.outliers, ""])
    lines.extend(["## SDD handoffs", "",
                  "Each interval starts at the trigger, not the prior stage. Live dispatch uses linked run creation; "
                  "live pause uses the completed Copilot session job."])
    for report in reports:
        lines.extend(["", f"### {report.name}", "", *report.handoffs])
    return "\n".join(lines)


def main(argv=None):
    args = parse_args(argv)
    cache = {}
    handoffs = None if args.replay else HandoffReader(args, job_cache=cache)
    histories = []
    for window in (args.window, args.compare):
        if window is None:
            continue
        if args.replay and histories:
            histories.append(histories[0])
            break
        current = argparse.Namespace(**{**vars(args), "window": window})
        try:
            evidence = collect_history(current, job_cache=cache, defer_links=handoffs is not None)
        except ValueError:
            print("error: invalid or unreadable evidence file", file=sys.stderr)
            return 2
        histories.append(evidence)
    if handoffs:
        if all(not e.runs and any(g[0] == "runs" for g in e.gaps) for e in histories):
            print("error: primary Actions history unavailable", file=sys.stderr)
            return 1
        limited = any(reason == "rate limited" for e in histories for _, _, reason in e.gaps)
        if not limited and args.compare:
            # A PR discovered in the second window may have a trigger in the first.
            handoffs.register(histories[1])
        for evidence in histories:
            if limited:
                evidence.gaps.append(("handoffs", (), "rate limited"))
                _link_actions(evidence)
            else:
                handoffs.add_to(evidence)
    print(render_baseline(args, *histories))
    return 0


if __name__ == "__main__":
    sys.exit(main())

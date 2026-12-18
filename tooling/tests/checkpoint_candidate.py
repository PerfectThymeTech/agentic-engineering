"""Offline checkpoint model adapters. No publisher, network reader or production dispatch."""

import datetime as _dt
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path

from tooling.ci import status_block
from tooling.ci.auto_continue import (
    NEEDS_INPUT_LABEL, RELAY_RE, _int, agent_sessions, handoff_key, manual_command, manual_resume,
    parse_ledger, relays, triage_busy_reason, waiting_reason,
)
from tooling.speckit.extensions.agentic.scripts.python import gates
from tooling.tests import execution_policy as policy


GIT = shutil.which("git")
SHA = re.compile("[0-9a-f]{40}")
TASK_ID = re.compile(r"^\s*- \[([ xX])\] (T[0-9]+)\b", re.M)
EVIDENCE_FILES = ("gates.md", "tasks.md", "spec.md", "plan.md", "research.md")


def _lines(text):
    """Keep the offline checkpoint model's original comparison separate from runtime approval."""
    return [line.rstrip() for line in (text or "").replace("\r\n", "\n").strip("\n").split("\n")]


def _task_blocks(text):
    blocks, other = {}, []
    current = None
    for line in _lines(text):
        line = re.sub(r"^(\s*[-*] )\[[ xX]\] ", r"\1", line)
        task = re.match(r"^\s*[-*] (T\d+)\b", line)
        if task:
            current = blocks.setdefault(task[1], [])
            current.append(line)
        elif line and current is not None and line[0].isspace():
            current.append(line)
        elif line:
            current = None
            other.append(line)
    return blocks, other


def _checks(before, after, spec, tasks):
    """Only newly appended, bounded results. A check field is data, never a command."""
    if not after.startswith(before):
        raise ValueError("check history rewritten")
    for line in after[len(before):].splitlines():
        if not re.match(r"^\| T[0-9]+ ", line):
            continue
        fields = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if len(fields) not in (5, 6) or len(line) > 4096:
            raise ValueError("invalid check record")
        result = policy.Check(*fields)
        if result.source:
            if (not re.fullmatch(r"(FR|SC)-[0-9]+", result.source)
                    or not re.search(rf"\b{result.source}\b", spec)
                    or not re.search(rf"^- \[.?\] {result.task}\b.*\b{result.source}\b", tasks, re.M)):
                raise ValueError("gap outside approved scope")
        yield result


def published_history(directory, head, commit, read):
    """Identical first-parent comparison for local Git and revision-pinned GitHub data."""
    if not SHA.fullmatch(head) or not re.fullmatch(r"specs/[0-9]+-[\w.-]+", directory):
        raise ValueError("invalid feature revision")
    files = {name: read(head, name) for name in EVIDENCE_FILES}
    current = parse_ledger(files["gates.md"], files["tasks.md"])
    steps = []
    sha = head
    for _ in range(256):
        parent, subject, changed, date = commit(sha)
        if not SHA.fullmatch(parent) or parent == sha:
            raise ValueError("missing first parent")
        ledger = parse_ledger(files["gates.md"])
        data = ledger["data"]
        if (data.get("approval") != "approved" or not data.get("approved_by")
                or str(int(directory.split("/")[1].split("-")[0])) != data.get("issue")
                or data.get("feature") != directory.split("/")[1]
                or any(data.get(k) != v for k, v in (("analyze", "passed"), ("tasks", "done"),
                                                     ("plan", "done"), ("clarify", "passed")))):
            raise ValueError("invalid approval")
        prior = files.copy()
        for name in EVIDENCE_FILES:
            if f"{directory}/{name}" in changed:
                prior[name] = read(parent, name)
        for name in ("spec.md", "plan.md"):
            if not files[name] or _lines(prior[name]) != _lines(files[name]):
                raise ValueError("approved scope changed")
        before, lines = _task_blocks(prior["tasks.md"])
        after, others = _task_blocks(files["tasks.md"])
        if (any(after.get(k) != v for k, v in before.items()) or not set(lines) <= set(others)
                or list(after)[:len(before)] != list(before)):
            raise ValueError("approved task changed")
        marks = TASK_ID.findall(files["tasks.md"])
        tasks = tuple(task for _, task in marks)
        done = tuple(task for mark, task in marks if mark != " ")
        checks = tuple(_checks(prior["research.md"], files["research.md"], files["spec.md"], files["tasks.md"]))
        work = any(not path.startswith(directory + "/") for path in changed)
        steps.append(policy.Revision(sha, parent, tasks, done, checks, subject, work))
        old = parse_ledger(prior["gates.md"])["data"]
        if old.get("approval") != "approved":
            if old.get("approval") != "pending" or old.get("feature") != data["feature"]:
                raise ValueError("unverified approval transition")
            if old.get("issue") != data["issue"] or prior["tasks.md"] != files["tasks.md"]:
                raise ValueError("approval baseline mismatch")
            return dict(approval=sha, parent=parent, date=date, human=data["approved_by"].lstrip("@"), ledger=current,
                        issue=data["issue"], plan=files["plan.md"], steps=tuple(reversed(steps)))
        if old.get("approved_by") != data["approved_by"] or old.get("issue") != data["issue"]:
            raise ValueError("approval identity changed")
        sha, files = parent, prior
    raise ValueError("incomplete history")


def _capacity(scope, usage, plan, approval_body, now, *, runtime=None):
    """Fallback amounts come only from the approved version, never the current PR description."""
    def unique_limits(pairs):
        limits = dict(pairs)
        if len(limits) != len(pairs):
            raise ValueError("ambiguous resource limits")
        return limits

    rows = re.findall(r"^SDD capacity: (.+)$", plan + "\n" + approval_body, re.M)
    try:
        bounds = json.loads(rows[0], object_pairs_hook=unique_limits) if len(rows) == 1 and len(rows[0]) <= 1024 else {}
    except ValueError:
        bounds = {}
    resources = {}
    if not isinstance(bounds, dict) or set(bounds) - {"time", "context", "cost"}:
        bounds = {}
    for name in ("time", "context", "cost"):
        resource = (runtime or {}).get(name)
        limits = bounds.get(name)
        bound = policy.Bound(scope, *limits) if isinstance(limits, list) and len(limits) == 3 else None
        if isinstance(resource, policy.Resource):
            resources[name] = replace(resource, bound=bound)
        else:
            resources[name] = policy.Resource(bound.unit, None, bound=bound) if bound else None
    return policy.Capacity(usage, int(now.timestamp()), 60, 12 * 60, **resources)


def execution_evidence(repo, pr, directory, runs, comments, trusted, now, history, *, runtime=None):
    """Bind sessions, capacity and existing relay reservations to one approved first-parent chain."""
    steps, approval, parent = history["steps"], history["approval"], history["parent"]
    head, human = pr["head"], history["human"]
    if (steps[-1].sha != head["sha"] or not human or not history["issue"].isdigit()
            or head["repo"]["full_name"] != repo or pr["state"] != "open"):
        raise ValueError("head or approval mismatch")
    approvals = [c for c in comments if re.match(r"^@copilot\s+approve\b", c.get("body", ""), re.I)
                 and trusted(c) and c["user"]["login"].lower() == human.lower()
                 and c["created_at"] <= history["date"] and c.get("updated_at", c["created_at"]) == c["created_at"]]
    approval_body = approvals[-1]["body"] if approvals else ""
    if (not re.match(rf"@copilot[ \t]+approve[ \t]+{parent}(?=\s|$)", approval_body, re.I)
            or len(re.findall(r"\b[0-9a-f]{40}\b", approval_body, re.I)) != 1):
        raise ValueError("unverified human approval")
    scope = policy.ApprovalScope(repo, int(pr["number"]), directory.split("/")[1], human, parent, approval)
    revisions = [s.sha for s in steps]
    sessions = agent_sessions(runs)
    # The run that integrated approval may have started at the pre-approval revision.
    active = [run for run in sessions if run["created_at"] >= history["date"] or run["head_sha"] in revisions]
    initial = [run for run in sessions if run["head_sha"] == parent and run["created_at"] <= history["date"]]
    if initial and initial[-1] not in active:
        active.insert(0, initial[-1])
    if (not active or active[-1] != sessions[-1] or not initial or active[0] != initial[-1]
            or len({r["id"] for r in active}) != len(active)
            or any(r.get("head_branch") != head["ref"] or r["head_sha"] not in [parent, *revisions]
                   or type(r["id"]) is not int or r["id"] <= 0 for r in active)):
        raise ValueError("session history incomplete")
    starts = {str(r["id"]): r["head_sha"] for r in active}
    latest = str(active[-1]["id"])
    start = starts[latest]
    if start == parent:
        if len(active) != 1:
            raise ValueError("unverified takeover")
        start = approval
    requests, matched = {}, {}
    consumed = approval
    for marker in relays(comments, trusted):
        if marker["created_at"] < history["date"]:
            continue
        after = marker["after"]
        if after not in starts or marker.get("approved", approval) != approval:
            raise ValueError("unattributed continuation")
        index = list(starts).index(after)
        following = active[index + 1] if index + 1 < len(active) else None
        compared = marker.get("head") or (following and following["head_sha"])
        if (compared not in revisions or requests.get(after, compared) != compared
                or marker["created_at"] < active[index]["created_at"]
                or (following and (marker["created_at"] > following["created_at"]
                                    or revisions.index(compared) > revisions.index(following["head_sha"])))):
            raise ValueError("unknown consumed checkpoint")
        requests[after] = compared
        if following and marker["created_at"] <= following["created_at"] and not any(
                marker["created_at"] <= c["created_at"] <= following["created_at"] and trusted(c)
                and manual_command(c["body"]) and not RELAY_RE.search(c["body"]) for c in comments):
            matched[str(following["id"])] = after
        if revisions.index(compared) > revisions.index(consumed):
            consumed = compared
    if any("run_attempt" in r and (type(r["run_attempt"]) is not int or r["run_attempt"] <= 0) for r in active):
        raise ValueError("session history incomplete")
    identities = {str(r["id"]): f'{r["id"]}:{r["run_attempt"]}' if "run_attempt" in r else str(r["id"])
                  for r in active}
    # Every earlier attempt of a run was its own session; only the first can match a relay.
    runs = []
    for r in active:
        run = str(r["id"])
        if "run_attempt" not in r:
            runs.append((run, matched.get(run)))
            continue
        runs.extend((f"{run}:{attempt}", matched.get(run) if attempt == 1 else None)
                    for attempt in range(1, r["run_attempt"] + 1))
    usage = policy.Usage(scope, tuple(requests), tuple(runs), True)
    capacity = _capacity(scope, usage, history["plan"], approval_body, now, runtime=runtime)
    writer = policy.Writer(head["ref"], identities[latest], "agent")
    progress = policy.progress(steps, history["issue"], approval, start, consumed)
    if progress == "unknown":
        raise ValueError("invalid published evidence")
    # A rerun's own starting checkpoint is not recorded; the run's head_sha predates earlier attempts' work.
    if active[-1].get("run_attempt", 1) > 1:
        progress = "unknown"
    completed = []
    for step in steps:
        completed = [t for t in completed if t in step.checked]
        completed.extend(t for t in step.checked if t not in completed)
    checkpoint = policy.Checkpoint(head["sha"], tuple(completed), tuple(t for t in steps[-1].tasks if t not in completed))
    session = policy.Session(start, head["sha"], latest in requests, manual_resume(comments, trusted, active[-1]))
    data = history["ledger"]["data"]
    hold = data.get("awaiting") != "agent" or any(
        label.get("name") == NEEDS_INPUT_LABEL for label in pr.get("labels") or [])
    # History alone proves neither the caller's identity nor applicable check results.
    state = policy.Execution(scope, scope, None, writer, hold, history["ledger"]["questions_open"],
                             _int(data.get("converge_gap_passes", "0")), bool(triage_busy_reason(pr)),
                             False, False, not waiting_reason(history["ledger"]), data.get("converge") == "converged",
                             capacity, session=session)
    return dict(state=state, progress=progress, checkpoint=checkpoint, usage=usage, baseline=consumed)


def execution_details(checkpoint=None, capacity=None, usage=None, *, unfinished=None, writer=None) -> dict:
    """Display confirmed work and remaining allowance, never a forecast from checkbox counts."""
    consumed = usage.consumed() if usage else None
    amounts = []
    if consumed and capacity and capacity.usage == usage:
        for name in ("time", "context", "cost"):
            resource = getattr(capacity, name)
            value = None
            if resource and isinstance(resource.unit, str) and re.fullmatch(r"[A-Za-z][\w.-]{0,31}", resource.unit):
                unit = resource.unit
                value, _ = capacity.available(resource, writer, consumed, restart=writer is None)
            amounts.append(f"{name}: {value} {unit}" if value is not None else f"{name}: unknown")
    published = "unknown"
    if checkpoint is not None:
        published = checkpoint.completed[-1] if checkpoint.completed else "none"
        if not re.fullmatch(r"T[0-9]+|none", published):
            published = "unknown"
    return {"published": published, "remaining": str(len(checkpoint.open)) if checkpoint else "unknown",
            "unfinished": {True: "yes", False: "no", None: "unknown"}[unfinished],
            "replay_bound": policy.MAX_PENDING, "restart_limit": policy.MAX_RESTARTS,
            "restarts": str(consumed.restarts) if consumed else "unknown",
            "capacity": ", ".join(amounts) or "unknown"}


def execution_rows(status: str, details: dict) -> str:
    rows = (f"| Checkpoint | 📌 | Last published: {details['published']}; remaining tasks: {details['remaining']}; "
            f"replay: at most {details['replay_bound']} completed tasks; unfinished: {details['unfinished']} |\n"
            f"| Budget | ⏱️ | Automatic restarts: {details['restarts']}/{details['restart_limit']}; "
            f"remaining capacity: {details['capacity']} |")
    return re.sub(r"^\| Converge loop \|.*$", lambda m: m[0] + "\n" + rows, status, count=1, flags=re.M)


def status_report(feature, evidence, decision, repo):
    """Render both views from the same observation, without running the work preflight."""
    checkpoint = evidence["checkpoint"]
    data = dict(evidence["ledger"]) if checkpoint else gates._read(feature / gates.LEDGER)[0]
    data["feature"] = feature.name
    if not re.fullmatch(r"@?[\w-]+", data.get("approved_by", "")):
        data["approved_by"] = ""
    schema = gates.SCHEMAS["sdd"]
    for key, choices in schema["allowed"].items():
        if data.get(key) not in choices:
            data[key] = "unknown"
    for key in schema["ints"] & data.keys():
        if not data.get(key, "").isdigit():
            data[key] = "unknown"
    phase = gates.compute_phase(feature, data)
    stage = "Converge" if phase == "implement" and data.get("implement") == "done" else phase.capitalize()
    progress, note, links = "unknown", "published progress unknown", ""
    if checkpoint:
        done = len(checkpoint.completed)
        progress = f"{done}/{done + len(checkpoint.open)}"
        note = f"{progress} tasks" + (f"; next {checkpoint.open[0]}" if checkpoint.open else "")
        if re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            base = f"https://github.com/{repo}/blob/{checkpoint.sha}/specs/{feature.name}"
            links = "\n\nArtifacts: " + " · ".join(
                f"[{name[:-3]}]({base}/{name})" for name in status_block.FEATURE_FILES if (feature / name).is_file())
    changes = status_block.change_scope(feature, evidence.get("paths") if checkpoint else None)
    table = gates.render_status(feature, data).split("\n\n❓")[0]
    table = re.sub(r"^(\| Implement \| [^|]+ \| ).*$", lambda m: m[1] + note + " |", table, flags=re.M)
    action = html.escape(f'{decision["actor"]}: {decision["reason"]}').replace("|", "&#124;").replace("@", "&#64;")
    block = (f"{status_block.START}\n### SDD status\n\n| Field | Status |\n| --- | --- |\n"
             f"| **Stage** | {stage} |\n| **Tasks** | {progress} |\n| **Next** | {' '.join(action.split())} |\n"
             f"| **Changes** | {changes} |\n\n<details open>\n<summary>Gate details</summary>\n\n"
             f"{execution_rows(table, decision['details'])}\n\n"
             f"</details>{links}\n{status_block.END}")
    body = evidence["body"] if isinstance(evidence.get("body"), str) else ""
    return dict(**decision, markdown=block, pr_body=status_block.replace_block(body, block) or body)


def task_progress(feature: Path) -> dict:
    result = gates.task_progress(feature)
    if result["exists"]:
        lines = (feature / "tasks.md").read_text(encoding="utf-8").splitlines()
        result["scope"] = [m[2] for line in lines if (m := gates.TASK_RE.match(line)) and m[1] == " "]
    return result


def _git(directory: Path, *args: str, objects=None) -> str:
    if not GIT:
        raise OSError("Git is required for the offline fixture")
    env = {"PATH": str(Path(GIT).parent) + os.pathsep + os.defpath,
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
    if objects:
        env.update(GIT_OBJECT_DIRECTORY=objects, GIT_ALTERNATE_OBJECT_DIRECTORIES=str(directory / ".git/objects"))
    return subprocess.run([GIT, "--no-replace-objects", "--literal-pathspecs", *args], cwd=directory,
                          env=env, timeout=30, check=True, capture_output=True, encoding="utf-8").stdout.rstrip("\n")


def local_history(feature: Path, head: str) -> dict:
    """Never read working-tree edits as published approval or verification evidence."""
    root = Path(_git(feature, "rev-parse", "--show-toplevel")).resolve()
    directory = feature.resolve().relative_to(root).as_posix()

    def commit(sha):
        parents, date, subject = _git(root, "show", "-s", "--format=%P%n%ct%n%s", sha).split("\n", 2)
        if not parents:
            raise ValueError("incomplete history")
        parent = parents.split()[0]
        names = _git(root, "diff", "--no-renames", "--name-only", "-z", parent, sha, "--")
        timestamp = _dt.datetime.fromtimestamp(int(date), _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return parent, subject, set(names.rstrip("\0").split("\0")), timestamp

    def read(sha, name):
        ref = f"{sha}:{directory}/{name}"
        if name == "research.md" and not _git(root, "ls-tree", sha, "--", f"{directory}/{name}"):
            return ""
        if int(_git(root, "cat-file", "-s", ref)) > 512_000:
            raise ValueError("oversized evidence")
        return _git(root, "show", ref)

    return published_history(directory, head, commit, read)


def _remote_tip(root: Path, branch: str, *, read_only=False) -> str:
    ref = f"refs/heads/{branch}"
    _git(root, "check-ref-format", ref)
    # Fetch objects without updating the checkout, tracking refs or another worker's FETCH_HEAD.
    if not read_only:
        _git(root, "fetch", "--no-tags", "--no-write-fetch-head", "--refmap=", "origin", ref)
    return _advertised_tip(root, ref)


def _advertised_tip(root: Path, ref: str) -> str:
    sha, name = _git(root, "ls-remote", "--exit-code", "--refs", "origin", ref).split("\t")
    if name != ref or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("ambiguous remote head")
    _git(root, "cat-file", "-e", f"{sha}^{{commit}}")
    return sha


def dependency_paths(plan):
    """Accept only the complete, literal path list in the approved plan."""
    marker = "approved dependency paths are"
    if plan.count(marker) != 1:
        raise ValueError("dependency scope unknown")
    text = plan.split(marker)[1].lstrip()
    path = r"`([\w./-]+)`"
    match = re.match(rf"{path}(?:(?:,\s+|\s+and\s+){path})*\.(?:\s|$)", text)
    if not match:
        raise ValueError("dependency scope unknown")
    paths = re.findall(path, match[0])
    if any(set(p.removesuffix("/").split("/")) & {"", ".", "..", ".git"} for p in paths):
        raise ValueError("dependency scope unknown")
    return tuple(paths)


def _positive(*ids):
    return all(type(value) is int and value > 0 for value in ids)


def _owner(data, caller, state):
    runs = agent_sessions(data["runs"])
    active = [run for run in runs if run["status"] != "completed"]
    if len(active) != 1 or active[0] != runs[-1]:
        raise ValueError("writer ambiguous")
    run = active[0]
    jobs = [job for job in data["jobs"] if job["id"] == caller["job"]]
    if (not _positive(caller["run"], caller["attempt"], caller["job"], caller["pr"])
            or not _positive(run["id"], run["run_attempt"])
            or run["status"] != "in_progress" or run["id"] != caller["run"]
            or run["run_attempt"] != caller["attempt"] or run["head_branch"] != caller["branch"]
            or any(run[k] != caller[k] for k in ("repo", "pr", "actor"))
            or not isinstance(run["actor"], str) or not run["actor"].strip()
            or len(jobs) != 1 or jobs[0]["status"] != "in_progress"
            or jobs[0]["run"] != run["id"] or jobs[0]["attempt"] != run["run_attempt"]):
        raise ValueError("writer not verified")
    return replace(state.writer, actor=run["actor"])


def _validate_checks(root, pr, records, required, latest):
    """Join the latest recorded workflow attempts to their jobs and check runs."""
    head, base = pr["head"], pr["base"]
    if not required or len(records) != len(required) or {r["name"] for r in records} != set(required):
        raise ValueError("missing or ambiguous checks")
    jobs, checks = set(), set()
    failed = False
    for row in records:
        job, check = row["job"], row["check"]
        name, tested = row["name"], row["tested"]
        attempt = latest[required[name]]
        if (not _positive(row["run"], row["attempt"], row["suite"], job["id"], check["id"])
                or row["workflow"] != required[name] or row["event"] != "pull_request"
                or row["repo"] != head["repo"]["full_name"] or row["pr"] != pr["number"]
                or row["branch"] != head["ref"] or row["head"] != head["sha"]
                or any(attempt[key] != row[key] for key in ("run", "attempt", "suite"))
                or job["run"] != row["run"] or job["attempt"] != row["attempt"]
                or job["name"] != name or check["name"] != name or check["app"] != "github-actions"
                or check["suite"] != row["suite"] or check["sha"] != tested
                or job["id"] != check["job"] or job["check"] != check["id"]
                or job["id"] in jobs or check["id"] in checks
                or job["status"] != "completed" or check["status"] != "completed"
                or job["conclusion"] != check["conclusion"] or job["conclusion"] not in ("success", "failure")):
            raise ValueError("check evidence unknown")
        if tested != head["sha"]:
            if (not SHA.fullmatch(tested) or _git(root, "show", "-s", "--format=%P", tested).split()
                    != [base["sha"], head["sha"]]):
                raise ValueError("test merge mismatch")
        jobs.add(job["id"])
        checks.add(check["id"])
        failed |= job["conclusion"] == "failure"
    if failed:
        raise ValueError("validation failed")


def _pending_tasks(feature, history, tip, results):
    """Local checks must attest each exact pending commit; post-push CI is separate."""
    head = history["steps"][-1].sha
    local = history if tip == head else local_history(feature, tip)
    steps = local["steps"]
    if steps[:len(history["steps"])] != history["steps"]:
        raise ValueError("published history changed")
    pending = steps[len(history["steps"]):]
    if len(pending) > policy.MAX_PENDING:
        raise ValueError("unverified local batch")
    for step in steps:
        if step.checked != step.tasks[:len(step.checked)]:
            raise ValueError("task prerequisites unknown")
        for check in step.checks:
            rows = [r for r in results if r["sha"] == step.sha and r["task"] == check.task]
            if len(rows) != 1 or rows[0]["check"] != check.check or rows[0]["result"] != check.result:
                raise ValueError("local validation missing or failed")
    previous = history["steps"][-1]
    for index, step in enumerate(pending, len(history["steps"])):
        if (step.tasks != previous.tasks or len(step.checked) != len(previous.checked) + 1
                or len(step.checks) != 1 or step.checks[0].task != step.checked[-1]
                or step.checks[0].result != "pass" or not step.substantive
                or _git(feature, "show", "-s", "--format=%P", step.sha) != previous.sha
                or policy.progress(steps[:index + 1], history["issue"], history["approval"],
                                   previous.sha, previous.sha) != "verified"):
            raise ValueError("unverified task commit")
        previous = step
    return tuple(step.sha for step in pending)


def fixture_root(feature):
    root = feature.resolve().parents[1]
    remote = root.parent / "remote.git"
    if (not root.is_relative_to(Path(tempfile.gettempdir()).resolve()) or root.name != "work"
            or (root / ".git").is_symlink() or not (root / ".git").is_dir()
            or remote.is_symlink() or not remote.is_dir()
            or Path(_git(root, "rev-parse", "--show-toplevel")).resolve() != root
            or _git(root, "remote", "get-url", "--all", "origin") != str(remote)
            or _git(root, "remote", "get-url", "--push", "--all", "origin") != str(remote)
            or _git(remote, "rev-parse", "--is-bare-repository") != "true"):
        raise ValueError("not an isolated checkpoint fixture")
    return root


def _recorded_resources(rows):
    """Decode the fixture's observations, never a computed capacity or policy decision."""
    # A malformed reading stays present but untrusted, so it can neither authorize nor yield to a fallback.
    unverified = policy.Reading("", 0, 0, None, False, None)

    def reading(row):
        if row is None:
            return None
        try:
            return policy.Reading(**{**row, "scope": policy.ApprovalScope(**row["scope"])})
        except (TypeError, KeyError, ValueError):
            return unverified

    def resource(row):
        if not isinstance(row, dict):
            return policy.Resource(None, None, live=unverified)
        return policy.Resource(row.get("unit"), row.get("needed"), live=reading(row.get("live")),
                               spent=reading(row.get("spent")), remaining=reading(row.get("remaining")),
                               reserved=row.get("reserved", False))

    return {name: resource(row) for name, row in rows.items()}


def observe(feature, read, *, caller, trusted, required, now, runtime=None, read_only=False):
    """Read a disposable fixture twice. Partial facts are for display, never authorization."""
    result = dict(state=None, checkpoint=None, reason="observation unavailable")
    try:
        feature = feature.resolve()
        root = fixture_root(feature)
        directory = feature.relative_to(root).as_posix()
        result["unfinished"] = bool(_git(root, "status", "--porcelain=v1", "--untracked-files=all",
                                         "--ignore-submodules=none"))
        data = deepcopy(read())
        if data["next_page"] is not None or len(data["prs"]) != 1:
            raise ValueError("incomplete or ambiguous observation")
        pr, = data["prs"]
        head, base = pr["head"], pr["base"]
        branch = _git(root, "symbolic-ref", "--short", "HEAD")
        if (pr["state"] != "open" or pr["number"] != caller["pr"]
                or any(ref["repo"]["full_name"] != caller["repo"] for ref in (head, base))
                or head["ref"] != branch or branch != caller["branch"] or branch == base["ref"]
                or not isinstance(pr["labels"], list)):
            raise ValueError("PR identity changed")
        local = _git(root, "rev-parse", "HEAD")
        result["body"] = pr.get("body", "")
        if _remote_tip(root, branch, read_only=read_only) != head["sha"]:
            raise ValueError("remote head changed")
        history = local_history(feature, head["sha"])
        done, opened, _ = _task_history(root, f"{directory}/tasks.md", history["approval"], head["sha"])
        result["checkpoint"] = policy.Checkpoint(head["sha"], done, opened)
        result["ledger"] = history["ledger"]["data"]
        if _remote_tip(root, base["ref"], read_only=read_only) != base["sha"]:
            raise ValueError("base revision changed")
        if read_only:
            paths = _git(root, "diff", "--name-only", "--no-renames", "-z", f'{base["sha"]}...{head["sha"]}', "--")
            result["paths"] = paths.rstrip("\0").split("\0") if paths else []
        if any(RELAY_RE.search(c["body"]) and (not trusted(c) or c.get("updated_at", c["created_at"]) != c["created_at"])
               for c in data["comments"]):
            raise ValueError("unverified continuation")
        if runtime is None:
            runtime = _recorded_resources(data.get("readings", {}))
        evidence = execution_evidence(caller["repo"], pr, directory, data["runs"], data["comments"],
                                      trusted, now, history, runtime=runtime)
        state = evidence["state"]
        result["usage"] = evidence["usage"]
        writer = _owner(data, caller, state)
        result.update(capacity=state.capacity, writer=writer)
        if not all(type(data[key]) is bool for key in ("require_fresh", "final")):
            raise ValueError("freshness policy unknown")
        paths = dependency_paths(history["plan"])
        base_policy = policy.BasePolicy(base["ref"], paths, data["require_fresh"], data["final"], head["sha"])
        state = replace(state, writer=writer, owner=writer, base=base_policy,
                        session=replace(state.session, intended_tip=local))
        questions = feature / "questions.md"
        if questions.exists() and gates._read(questions)[0].get("status") == "open":
            state = replace(state, questions_open=True)
        if not state.may_publish() or state.questions_open:
            raise ValueError(policy.decide(state).reason)
        _validate_checks(root, pr, data["checks"], required, data["latest"])
        pending = _pending_tasks(feature, history, local, data["local_checks"])
        impact = result["base"] = inspect_base(feature, state, local, read_only=read_only)
        if impact.sha != base["sha"] or impact.action not in ("skip", "recheck"):
            raise ValueError(impact.reason)
        if impact.recheck and not pending:
            raise ValueError("rerun affected checks")
        if (read() != data or local != _git(root, "rev-parse", "HEAD")
                or branch != _git(root, "symbolic-ref", "--short", "HEAD")
                or any(_advertised_tip(root, "refs/heads/" + ref["ref"]) != ref["sha"] for ref in (head, base))):
            result.update(checkpoint=None, usage=None, capacity=None, writer=None)
            raise ValueError("observation changed")
        if result["unfinished"] or _git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
            result["unfinished"] = True
            raise ValueError("unfinished work in checkout")
        key = (state.approval.revision, handoff_key(pr, {"id": caller["run"]}), caller["attempt"])
        result.update(evidence, pending=pending, reason="", handoff=key,
                      state=replace(state, validated=True, dependencies_ready=True,
                                    base=replace(base_policy, validated_revision=local)))
    except ValueError as error:
        result["reason"] = str(error)
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, AttributeError, IndexError, StopIteration):
        pass
    return result


def _task_history(root: Path, path: str, start: str, tip: str):
    """Order completions by first-parent checkbox transitions, not task number or file order."""
    def tasks_at(sha):
        tasks = {}
        for line in _git(root, "show", f"{sha}:{path}").splitlines():
            match = gates.TASK_RE.match(line)
            if match:
                mark, task = match.groups()
                if task in tasks:
                    raise ValueError("duplicate task")
                tasks[task] = mark != " "
        if not tasks:
            raise ValueError("missing tasks")
        return tasks

    tasks = tasks_at(start)
    completed = [task for task, done in tasks.items() if done]
    commits = []
    changes = _git(root, "rev-list", "--first-parent", "--reverse", f"{start}..{tip}", "--", path)
    for sha in changes.splitlines():
        after = tasks_at(sha)
        ticks = [task for task, done in after.items() if done and not tasks.get(task)]
        if not tasks.keys() <= after.keys() or len(ticks) > 1 or any(task not in tasks for task in ticks):
            raise ValueError("ambiguous task transition")
        completed = [task for task in completed if after[task]]
        if ticks:
            completed.extend(ticks)
            commits.append(sha)
        tasks = after
    return tuple(completed), tuple(task for task, done in tasks.items() if not done), tuple(commits)


def inspect_checkpoint(feature: Path, state, batch):
    """Read a local fixture snapshot. Never push, reset, or infer publication from a tool result."""
    session = state.session
    if not state.may_publish() or session is None:
        return policy.Recovery("yield", "writer or approval unverified")
    try:
        feature = feature.resolve()
        root = Path(_git(feature, "rev-parse", "--show-toplevel")).resolve()
        path = (feature / "tasks.md").relative_to(root).as_posix()
        branch = _git(root, "symbolic-ref", "--short", "HEAD")
        if branch != state.writer.branch or feature.name != state.scope.feature:
            return policy.Recovery("yield", "checkout does not match writer")
        start, expected, intended = session.start_revision, session.expected_head, session.intended_tip
        approval = state.approval.revision
        revisions = [approval, start, expected] + ([intended] if intended is not None else [])
        if not all(isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha) for sha in revisions):
            raise ValueError("invalid revision")
        remote = _remote_tip(root, branch)
        local = _git(root, "rev-parse", "HEAD")
        _git(root, "merge-base", "--is-ancestor", start, expected)
        _git(root, "merge-base", "--is-ancestor", expected, remote)
        history = _git(root, "rev-list", "--first-parent", "--max-count=4096", remote).splitlines()
        if approval not in history or expected not in history:
            raise ValueError("incomplete checkpoint history")
        completed, opened, _ = _task_history(root, path, approval, remote)
        checkpoint = policy.Checkpoint(remote, completed, opened)
        pending = None
        if local != remote and expected == remote:
            _git(root, "merge-base", "--is-ancestor", remote, local)
            local_done, _, pending = _task_history(root, path, remote, local)
            if len(local_done) != len(completed) + len(pending):
                pending = None
        dirty = bool(_git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"))
        if local != _git(root, "rev-parse", "HEAD"):
            raise ValueError("local head changed")
        return policy.recovery(state, batch, checkpoint, local=local, included=intended in history,
                               unfinished=dirty, pending=pending)
    except (OSError, ValueError, subprocess.SubprocessError):
        return policy.Recovery("stop", "checkpoint history unavailable or ambiguous")


def inspect_base(feature: Path, state, head: str, *, read_only=False):
    """Compare pinned revisions without merging into the worktree or trusting a cached tracking ref."""
    base = state.base
    if (base is None or not state.may_publish() or not isinstance(base.branch, str)
            or not base.branch or base.branch == state.writer.branch
            or not isinstance(base.validated_revision, str) or not re.fullmatch("[0-9a-f]{40}", base.validated_revision)):
        return policy.BaseDecision("stop", "base evidence unavailable")
    try:
        root = Path(_git(feature, "rev-parse", "--show-toplevel"))
        sha = _remote_tip(root, base.branch, read_only=read_only)
        checked = base.validated_revision
        _git(root, "merge-base", "--is-ancestor", checked, head)
        fork, = _git(root, "merge-base", "--all", head, sha).splitlines()
        previous, = _git(root, "merge-base", "--all", checked, sha).splitlines()

        def changed(start, end):
            if start == end:
                return ()
            names = _git(root, "diff", "--name-only", "--no-renames", "-z", start, end, "--")
            return tuple(names.rstrip("\0").split("\0")) if names else ()

        conflict = False
        if sha != fork:
            try:
                # A merge preview otherwise deposits new objects in the observed checkout.
                with tempfile.TemporaryDirectory() as objects:
                    _git(root, "merge-tree", "--write-tree", head, sha, objects=objects)
            except subprocess.CalledProcessError as error:
                if error.returncode != 1:
                    raise
                conflict = True
        upstream, unchecked = changed(fork, sha), changed(checked, head)
        if head != _git(root, "rev-parse", "HEAD") or state.writer.branch != _git(root, "symbolic-ref", "--short", "HEAD"):
            return policy.BaseDecision("stop", "checkout changed during base comparison")
        return policy.compare_base(base, sha, head, current=sha == fork, conflict=conflict,
                                   integrated=previous != fork, upstream=upstream, unchecked=unchecked)
    except (OSError, ValueError, subprocess.SubprocessError):
        return policy.BaseDecision("stop", "base impact unknown")


def _timer_path(runtime: Path, session: str) -> Path | None:
    if not session:
        return None
    digest = hashlib.sha256(session.encode("utf-8", errors="surrogatepass")).hexdigest()
    return runtime / f"checkpoint-{digest}.json"


def _valid_commits(commits) -> bool:
    return (isinstance(commits, list) and len(commits) <= policy.MAX_PENDING
            and all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha) for sha in commits)
            and len(set(commits)) == len(commits))


def _read_timer(path: Path | None) -> dict:
    if path is None:
        return {}
    try:
        with path.open(encoding="utf-8") as stream:
            timer = json.loads(stream.read(2048))
        if (isinstance(timer, dict) and _valid_commits(timer.get("commits"))
                and timer.get("publish") in ("none", "due", "reconcile")
                and timer.get("next") in ("work", "handoff", "human", "complete")
                and timer.get("actor") in ("human", "agent", "triage", "reviewers")
                and isinstance(timer.get("feature"), str)
                and (timer.get("start") is None or type(timer["start"]) is int)):
            return timer
    except FileNotFoundError:
        return {}
    except (OSError, ImportError, ValueError, RecursionError):
        pass
    return {"invalid": True}


def _feature_timer(path, feature):
    identity = hashlib.sha256(os.fsencode(feature.resolve())).hexdigest()
    timer = _read_timer(path)
    return identity, timer if timer.get("feature") == identity else {}


def status_decision(feature, state, runtime, budget):
    """A timer may warn of a failed publication but can never authorize work or a save."""
    _, timer = _feature_timer(_timer_path(runtime, state.writer.session), feature)
    if timer.get("publish") == "reconcile":
        state = replace(state, publish="reconcile")
    decision = policy.decide(state)
    if decision.publish == "reconcile":
        return policy.Decision("none", "human", decision.reason, "human")
    if decision.can_work:
        reason = "shutdown reserve" if budget["stop"] else "work preflight required"
        return policy.Decision("none", "handoff", reason, "agent")
    return decision


def _write_timer(path: Path | None, timer: dict) -> bool:
    if path is None:
        return False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        stream = tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8")
        try:
            with stream:
                json.dump(timer, stream)
            os.replace(stream.name, path)
        finally:
            Path(stream.name).unlink(missing_ok=True)
        return True
    except OSError:
        return False


def hook_notice(runtime: Path, session: str, budget: dict) -> str:
    timer = _read_timer(_timer_path(runtime, session))
    reminder = _checkpoint_notice(timer, budget["stop"])
    if budget["stop"]:
        reminder += f" under the {budget['reserve']}-minute reserve; check base freshness"
    return reminder.strip()


def _checkpoint_notice(timer: dict, reserve: bool) -> str:
    """A reminder only. In particular, seeing report_progress is not confirmation."""
    if not timer:
        return ""
    if timer.get("invalid"):
        return "Invalid checkpoint timer; recheck unpublished work before continuing."
    publish = timer["publish"]
    if timer["commits"] and publish == "none" and timer["next"] == "work":
        batch = policy.Batch(tuple(timer["commits"]), timer.get("start"))
        publish = batch.publication(int(time.monotonic()), events=("reserve",) if reserve else ())
    if publish != "none" or timer["next"] != "work":
        return (f"Execution checkpoint: publish={publish} next={timer['next']} actor={timer['actor']}; "
                "stop and rerun the execution preflight before more work.")
    if timer.get("base_action") in ("integrate", "recheck", "dependency"):
        return (f"Execution checkpoint: base={timer['base_action']} actor=agent; "
                "rerun affected checks and the execution preflight before more work.")
    return ""


def _pending_batch(args, timer, now):
    """Only a first commit following a known empty batch can start a new clock."""
    if (not set(args.event) <= policy.BATCH_EVENTS | {"before", "commit", "confirmed", "resume"}
            or not _valid_commits(args.pending)
            or (args.duration_seconds is not None and args.duration_seconds < 0)
            or ("commit" in args.event and not args.pending)):
        raise ValueError("invalid checkpoint input")
    if "confirmed" in args.event:
        if args.pending or args.outcome != "pending" or len(args.event) != 1:
            raise ValueError("ambiguous checkpoint confirmation")
        return policy.Batch()
    previous = timer.get("commits", [])
    commits = args.pending or previous
    outcome = args.outcome
    if (timer.get("publish") == "reconcile" or commits[:len(previous)] != previous
            or (timer.get("publish") == "due" and commits != previous)):
        outcome = "unknown"
    start = timer.get("start")
    if timer and not previous and len(commits) == 1 and "commit" in args.event:
        start = now
    return policy.Batch(tuple(commits), start, outcome)


def preflight(args, session: str, budget: dict, execution, runtime: Path) -> dict:
    """Use the current evidence on every action; persist only a disposable monotonic timer."""
    feature = Path(args.feature_dir)
    data, _ = gates._read(feature / gates.LEDGER)
    if (gates.kind_of(data) != "sdd" or gates._validate(data) or gates.compute_phase(feature, data) != "implement"
            or not data.get("approved_by")):
        return dict(stop=True, publish="none", next="human", actor="human", reason="implementation approval required")
    if execution is None:
        return dict(stop=True, publish="none", next="human", actor="human", reason="execution evidence unavailable")

    path = _timer_path(runtime, session)
    identity, timer = _feature_timer(path, feature)
    now = int(time.monotonic())
    batch = _pending_batch(args, timer, now)
    events = tuple(args.event)
    duration = args.duration_seconds
    if "commit" in events and "before" not in events and duration is None:
        duration = 0
    if budget["stop"] or (budget["limited"] and duration is not None
                          and duration > (budget["minutes_left"] - budget["reserve"]) * 60):
        events += ("reserve",)
    reserve = "reserve" in events
    publish = batch.publication(now, duration=duration, events=events)
    if execution.publish not in ("none", "due") or (execution.publish == "due" and not batch.commits):
        publish = "reconcile"
    elif batch.commits and publish == "none" and (execution.publish == "due" or timer.get("publish") == "due"):
        publish = "due"

    scope = execution.scope
    if not scope or scope.feature != data.get("feature") or scope.human != data["approved_by"].lstrip("@"):
        scope = None
    writer = execution.writer
    if not writer or writer.session != session:
        writer = None
    questions = feature / "questions.md"
    opened = questions.exists() and gates._read(questions)[0].get("status") == "open"
    capacity = execution.capacity
    if capacity and capacity.time and duration and type(capacity.time.needed) is int and capacity.time.needed >= 0:
        required = max(capacity.time.needed, duration)
        capacity = replace(capacity, time=replace(capacity.time, needed=required))
    gap_passes = execution.gap_passes
    if type(gap_passes) is int and gap_passes >= 0:
        gap_passes = max(gap_passes, int(data.get("converge_gap_passes", "0")))
    state = replace(execution, scope=scope, writer=writer, publish=publish, capacity=capacity,
                    hold=execution.hold is not False or data.get("awaiting") != "agent",
                    questions_open=execution.questions_open is not False or opened,
                    gap_passes=gap_passes)
    decision = policy.decide(state)
    if batch.commits and publish == "none" and decision.next != "work":
        # A stop is an early checkpoint, but only the policy can authorize publication.
        decision = policy.decide(replace(state, publish="due"))
    details = {}
    outstanding = timer.get("base_action")
    boundary = ("resume" in events or "handoff" in events or (reserve and state.session is not None)
                or outstanding in ("integrate", "recheck", "stop"))
    if boundary and state.session is None:
        return dict(stop=True, publish="none", next="human", actor="human", reason="session evidence unavailable")
    if state.session and state.may_publish() and (decision.publish != "none" or "confirmed" in events or boundary):
        recovery = inspect_checkpoint(feature, state, batch)
        # A fresh observation after a lost acknowledgement already names the new remote head.
        if ("confirmed" in events and recovery.action == "resume" and timer.get("commits")
                and timer["commits"][-1] == recovery.checkpoint.sha == state.session.intended_tip):
            recovery = replace(recovery, action="confirmed", reason="remote includes intended tip")
        details["recovery"] = asdict(recovery)
        if recovery.action == "yield":
            return dict(**details, stop=True, publish="none", next="handoff", actor="current writer",
                        reason=recovery.reason)
        if recovery.action == "stop":
            decision = policy.Decision("reconcile", "human", recovery.reason, "human")
        elif "confirmed" in events and recovery.action != "confirmed":
            decision = policy.Decision("reconcile", "work", "publication unconfirmed", "agent")
        elif recovery.action == "confirmed" and "confirmed" not in events:
            decision = policy.Decision("reconcile", "work", "record verified confirmation", "agent")
        elif recovery.action == "resume" and "resume" in events:
            batch = policy.Batch()
            decision = policy.decide(replace(state, publish="none"))
        elif recovery.action == "resume" and decision.publish != "none":
            decision = policy.Decision("reconcile", "human", "no matching local batch", "human")
        if "confirmed" in events and decision.publish == "reconcile":
            batch = policy.Batch(tuple(timer.get("commits", [])), timer.get("start"), "unknown")
        if decision.publish == "reconcile":
            decision = replace(decision, next="human", actor="human")
        elif "confirmed" in events and decision.can_work:
            decision = policy.Decision("none", "handoff", "rerun work preflight after confirmation", "agent")

    base = None
    if state.may_publish() and decision.can_work:
        if boundary:
            base = inspect_base(feature, state, recovery.checkpoint.sha)
            outstanding = base.action
        elif state.base and state.base.dependency_change is not None:
            base = policy.BaseDecision("recheck", "rerun affected checks", recheck=True)
            outstanding = "dependency"
        elif outstanding == "dependency":
            if state.base is None:
                base = policy.BaseDecision("stop", "dependency evidence unavailable")
            else:
                outstanding = None
    if base:
        details["base"] = asdict(base)
        if base.action == "stop":
            decision = policy.Decision("none", "human", base.reason, "human")
        elif base.recheck:
            decision = replace(decision, reason=base.reason)
    if reserve and decision.next == "work" and decision.publish != "reconcile":
        decision = replace(decision, next="handoff", reason="shutdown reserve")
    if state.may_publish():
        saved = _write_timer(path, {"feature": identity, "commits": batch.commits, "start": batch.start,
                                    "base_action": outstanding,
                                    "publish": decision.publish, "next": decision.next, "actor": decision.actor})
        if not saved and batch.commits and decision.can_work:
            decision = replace(decision, publish="due", reason="checkpoint timer unavailable")
    # Keep the batch clock running across notifications, but never grant work from one.
    request = set(events) - {"test", "local-dependency", "shared-state"}
    if decision.next == "work" and request not in ({"resume"}, {"before"}):
        reason = decision.reason if decision.publish != "none" or (base and base.recheck) else "work preflight required"
        decision = replace(decision, next="handoff", reason=reason)
    start = batch.start
    left = max(0, policy.CHECKPOINT_SECONDS - (now - start)) if start is not None and 0 <= start <= now else None
    return {**asdict(decision), **details, "pending": len(batch.commits), "seconds_left": left,
            "stop": not decision.can_work or bool(base and base.recheck)}

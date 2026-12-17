#!/usr/bin/env python3
"""Automatic continuation of paused SDD work (repository variable SDD_AUTO_CONTINUE=on).

A Copilot cloud agent session on GitHub Actions ends at 59 minutes. When a session ends with agent
work left, the triage sweep (triage_sweep.py, trusted code from the default branch) posts one
`@copilot continue` comment with GH_AW_AGENT_TOKEN, so it comes from the maintainer and Copilot starts
the next session. That session keeps the task's model and effort, not its custom agent; the
repository instructions carry the agent's rules.

It relays only on an open, same-repository pull request on a `copilot/*` branch whose ledger (read
through the API at the head commit, never executed) has `implement` or `converge` `in-progress`,
`awaiting=agent`, `approval=approved`, no open questions, and no `sdd:needs-input` label, and only
once Copilot's own Actions run for the branch (AGENT_PATH) has completed. A run that was cancelled at
the time limit counts like a clean pause. Each relay carries a marker naming the run it follows, so a
session end gets one relay.

Guards: at most CAP relays per verified approval transition; each needs verified published
progress and capacity for another session. A relay that Copilot doesn't pick up within
NO_START_MINUTES stops. A stop posts one 🔔 (notify.py continue-stopped) and relays nothing more
until a person acts.

`status_note` renders the status block's line (status_block.py) from the same `decide` result and
the same trust rule (`write_checker`, `comment_trust`), so the block says when continuation stopped.
When the sweep stops while the block still shows CONTINUES_MARK, it reruns SDD gates to refresh it.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import quote

# Isolated review-triage bundles import the comment helpers without the execution modules.
try:
    import execution_policy as policy
    import sdd_gates
except ModuleNotFoundError:
    policy = None

CAP = policy.MAX_RESTARTS if policy else 0
NO_START = timedelta(minutes=20)
AGENT_PATH = "dynamic/copilot-swe-agent/copilot"
ENABLED_VALUES = frozenset({"on", "true", "1", "yes"})
WRITE_ROLES = frozenset({"admin", "maintain", "write"})
# The status block's line while the next session starts by itself; the sweep refreshes a block that
# still shows it after continuation stopped.
CONTINUES_MARK = "🔁 **Continues automatically**"
NEEDS_INPUT_LABEL = "sdd:needs-input"
TRIAGE_LOCK_LABEL = "sdd:review-triage"
TRIAGE_BUSY_LABELS = (TRIAGE_LOCK_LABEL, "sdd:re-triage")

FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)
LINE_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*$")
TASK_RE = re.compile(r"^\s*- \[([ xX])\] T\d+\b", re.M)
HISTORY_ENTRY_RE = re.compile(r"^- \d{4}-\d{2}-\d{2} — (.+)$", re.M)
RELAY_RE = re.compile(r"<!-- sdd-auto-continue:relay((?: [a-z]+=\S*)*) -->")
MANUAL_RE = re.compile(r"^ {0,3}@copilot\s+continue\b", re.I)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
LEDGER_PATH_RE = re.compile(r"^specs/[^/]+/gates\.md$")
# gates.py's pause hint, which the status block replaces while continuation is on.
MANUAL_HINT = ("To continue, comment `@copilot continue` on the pull request "
               "(or run `/speckit-agentic-start` in a live session).")


def enabled(value: str | None) -> bool:
    return (value or "").strip().lower() in ENABLED_VALUES


# --- Ledger ---------------------------------------------------------------------

def parse_ledger(gates_text: str, tasks_text: str = "", questions_text: str = "") -> dict:
    """The fields the relay needs, from the raw files (never executed)."""
    data: dict[str, str] = {}
    front = FRONT_RE.match(gates_text or "")
    if front:
        for line in front.group(1).splitlines():
            match = LINE_RE.match(line)
            if match:
                value = match.group(2)
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                data[match.group(1)] = value
    body = (gates_text or "")[front.end():] if front else ""
    history = HISTORY_ENTRY_RE.findall(body.split("## History", 1)[-1]) if "## History" in body else []
    marks = TASK_RE.findall(tasks_text or "")
    questions = FRONT_RE.match(questions_text or "")
    passes = data.get("converge_passes", "0")
    return {
        "data": data,
        "history": [entry.strip() for entry in history],
        "approval_round": sum("approved for implementation" in entry for entry in history),
        "tasks_done": sum(mark != " " for mark in marks),
        "tasks_total": len(marks),
        "converge_passes": int(passes) if passes.isdigit() else 0,
        "questions_open": bool(questions and re.search(r"^status:\s*open\s*$", questions.group(1), re.M)),
    }


def waiting_reason(ledger: dict) -> str:
    """Why the ledger doesn't wait on agent work that a new session should continue; '' when it does."""
    data = ledger["data"]
    if data.get("kind", "sdd") != "sdd":
        return "not a feature ledger"
    if data.get("approval") != "approved":
        return "implementation isn't approved"
    if "in-progress" not in (data.get("implement"), data.get("converge")):
        return "no implement or converge work is in progress"
    if data.get("awaiting") != "agent":
        return f"the ledger waits on `{data.get('awaiting')}`"
    if ledger["questions_open"]:
        return "questions.md has open questions"
    return ""


# --- Relays ---------------------------------------------------------------------

def _stamp(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def write_checker(repo: str, blocked_users: str = "", *, strict: bool = False,
                  deadline: float | None = None) -> Callable[[str], bool]:
    """Whether a login has write access and isn't blocked (gh-aw's GH_AW_GITHUB_BLOCKED_USERS). The
    triage sweep's own check, for the status block."""
    blocked = {u.lower().removesuffix("[bot]") for u in re.split(r"[\s,]+", blocked_users or "") if u}
    cache: dict[str, bool] = {}

    def has_write(login: str) -> bool:
        if not login or login.lower().removesuffix("[bot]") in blocked:
            return False
        if login not in cache:
            try:
                args = ["api", f"repos/{repo}/collaborators/{quote(login)}/permission"]
                data = json.loads(gh_text(args, deadline=deadline))
                if strict and not (data.get("role_name") or data.get("permission")):
                    raise ValueError("couldn't verify comment author permissions")
                cache[login] = data.get("role_name") in WRITE_ROLES or data.get("permission") in WRITE_ROLES
            except subprocess.CalledProcessError as err:
                # A 404 is GitHub's definitive answer for someone who isn't a collaborator.
                if strict and "HTTP 404" not in (err.stderr or ""):
                    raise
                cache[login] = False
            except json.JSONDecodeError:
                if strict:
                    raise
                cache[login] = False
        return cache[login]

    return has_write


def comment_trust(has_write: Callable[[str], bool]) -> Callable[[dict], bool]:
    """Relay markers count only in comments by a person with write access."""
    def trusted(comment: dict) -> bool:
        user = comment.get("user") or {}
        return user.get("type") == "User" and has_write(user.get("login") or "")
    return trusted


def relays(comments: list[dict], trusted: Callable[[dict], bool]) -> list[dict]:
    """Earlier relays, oldest first: their marker attributes and when they were posted."""
    found = []
    for comment in comments:
        if not RELAY_RE.search(comment.get("body") or "") or not trusted(comment):
            continue
        for match in RELAY_RE.finditer(comment.get("body") or ""):
            attrs = dict(pair.split("=", 1) for pair in match.group(1).split())
            attrs["created_at"] = comment.get("created_at") or ""
            found.append(attrs)
    return sorted(found, key=lambda r: r["created_at"])


def _int(value: str | None) -> int:
    return int(value) if (value or "").isdigit() else -1


def agent_sessions(runs: list[dict]) -> list[dict]:
    return sorted((r for r in runs if r.get("path") == AGENT_PATH), key=lambda r: (r["created_at"], r["id"]))


def handoff_key(pr: dict, session: dict) -> str:
    head = pr["head"]
    if not re.fullmatch(r"[0-9a-f]{40}", head["sha"]) or not isinstance(session["id"], int) or session["id"] <= 0:
        raise ValueError("invalid paused revision or session ID")
    identity = [head["repo"]["full_name"], pr["number"], head["ref"], head["sha"], session["id"]]
    return hashlib.sha256(json.dumps(identity).encode()).hexdigest()


def manual_command(body: str) -> bool:
    """Whether any unquoted line outside a code block starts with `@copilot continue`."""
    fence = ""
    for line in body.splitlines():
        if match := FENCE_RE.match(line):
            marker = match.group(1)
            if not fence:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = ""
            continue
        if not fence and MANUAL_RE.match(line):
            return True
    return False


def manual_resume(comments: list[dict], trusted: Callable[[dict], bool], session: dict) -> bool:
    return any(manual_command(c.get("body") or "") and not RELAY_RE.search(c["body"])
               and c["created_at"] > session["created_at"] and trusted(c) for c in comments)


def decide(ledger: dict, runs: list[dict], earlier: list[dict], now: datetime, *, evidence=None) -> dict:
    """What the sweep does for one pull request: `skip`, `relay` (with `session`), or `stop` (with a `key`
    that the 🔔 is posted once for). `runs` are the branch's Actions runs; only Copilot's own count."""
    reason = waiting_reason(ledger)
    if reason:
        return {"action": "skip", "reason": reason}
    agent = agent_sessions(runs)
    if not agent:
        return {"action": "skip", "reason": "no Copilot session has run on this branch"}
    candidate = after_session(agent[-1], earlier, now, evidence)
    # An older session can still be working. Only a verified candidate may arrange a wait.
    if any(r.get("status") != "completed" for r in agent):
        return {"action": "skip", "reason": "a Copilot session is running", "running": True,
                "expected": candidate["action"] == "relay", "candidate": candidate}
    return candidate


def after_session(latest: dict, earlier: list[dict], now: datetime, evidence) -> dict:
    """Apply the same progress and stop rules before scheduling a wait and after completion."""
    after = str(latest.get("id"))
    followed = [r for r in earlier if r.get("after") == after]
    if followed:
        if now - _stamp(followed[-1]["created_at"]) > NO_START:
            return {"action": "stop", "key": f"nostart-{after}",
                    "reason": f"Copilot didn't start a session for the `@copilot continue` posted at "
                              f"{followed[-1]['created_at']}"}
        return {"action": "skip", "reason": "already continued after this session; waiting for Copilot to start",
                "expected": True}
    if not evidence or evidence["state"].writer.session != after:
        return {"action": "stop", "key": f"evidence-{after}", "reason": "execution evidence unavailable"}
    state = evidence["state"]
    handoff = policy.Handoff(True, True, False, state.session.manual_takeover, state.session.duplicate,
                             evidence["progress"])
    result = policy.decide(state, handoff=handoff)
    if not result.can_relay:
        key = "stall" if result.reason == "no progress" else "blocked"
        return {"action": "stop", "key": f"{key}-{after}", "reason": result.reason}
    session = state.capacity.usage.consumed().restarts + 1
    return {"action": "relay", "after": after, "session": session, "expected": True,
            "approved": state.approval.revision, "head": state.session.expected_head,
            "reason": f"verified progress; starting automatic session {session} of up to {CAP}"}


def evaluate(repo, pr, directory, ledger, runs, comments, trusted, now):
    """Shared read-only assessment for wait, sweep, pre-post recheck and status."""
    sessions = agent_sessions(runs)
    if sessions and manual_resume(comments, trusted, sessions[-1]):
        return {"action": "skip", "reason": "a maintainer already requested continuation"}, None
    earlier = relays(comments, trusted)
    evidence = None
    if sessions:
        try:
            evidence = remote_evidence(repo, pr, directory, sessions, comments, trusted, now)
        except (OSError, subprocess.SubprocessError, KeyError, ValueError, IndexError, TypeError, AttributeError):
            # Never expose raw API or PR content in the stop notification.
            pass
    return decide(ledger, sessions, earlier, now, evidence=evidence), evidence


def relay_body(ledger: dict, decision: dict, cap: int = CAP) -> str:
    issue = ledger["data"].get("issue", "")
    target = f" {issue}" if issue.isdigit() else ""
    done, total = ledger["tasks_done"], ledger["tasks_total"]
    marker = (f"<!-- sdd-auto-continue:relay after={decision['after']} approval={ledger['approval_round']} "
              f"session={decision['session']} tasks={done} passes={ledger['converge_passes']} "
              f"approved={decision['approved']} head={decision['head']} -->")
    return "\n".join([
        f"@copilot continue: run `/speckit-agentic-start{target}` and resume from the gate ledger and the "
        "last confirmed checkpoint. Continue approved work with bounded checkpoints as the "
        "implement and converge commands describe. Follow the *Implementing an SDD feature* rules in "
        "`.github/copilot-instructions.md`: this session runs without the custom agent.",
        "",
        f"Automatic continuation {decision['session']} of up to {cap} (`SDD_AUTO_CONTINUE`): the previous "
        f"session ended with {done}/{total} tasks done.",
        marker,
    ])


def status_note(enabled_value: str | None, ledger: dict, earlier: list[dict], decision: dict, cap: int = CAP) -> str:
    """The status block's line about continuation, from the sweep's own `decide` result, or ''."""
    if not enabled(enabled_value) or waiting_reason(ledger):
        return ""
    if decision.get("action") == "stop":
        return (f"⏹️ **Automatic continuation stopped**: {decision['reason']}. "
                "Comment `@copilot continue` to go on.")
    if not decision.get("expected"):
        return ""
    candidate = decision.get("candidate", decision)
    if "session" not in candidate:
        return "Continuation requested; waiting for Copilot to start."
    used = candidate["session"] - 1
    # The renderer can't check the relay token's owner (the sweep does, with the token), so the manual
    # fallback always stays visible.
    return (f"{CONTINUES_MARK}: when the current session ends, the sweep starts the next one "
            f"({used} of up to {cap} automatic sessions used since the approval). If no session starts "
            f"within about {int(NO_START.total_seconds() // 60)} minutes, comment `@copilot continue`.")


def apply_note(status_md: str, note: str) -> str:
    """The gates.py status with the note, in place of its manual pause hint when continuation is on."""
    if not note:
        return status_md
    if note.startswith(CONTINUES_MARK) and MANUAL_HINT in status_md:
        return status_md.replace(MANUAL_HINT, "It should continue automatically (see below).").rstrip() + "\n\n" + note
    return status_md.rstrip() + "\n\n" + note


# --- GitHub I/O -------------------------------------------------------------------

def gh_text(args: list[str], token: str | None = None, *, deadline: float | None = None) -> str:
    env = dict(os.environ, GH_TOKEN=token) if token else None
    timeout = None if deadline is None else deadline - time.monotonic()
    if timeout is not None and timeout <= 0:
        raise subprocess.TimeoutExpired("gh", 0)
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, encoding="utf-8",
                          env=env, timeout=timeout).stdout


def gh_pages(path: str, *, deadline: float | None = None) -> list:
    args = ["api", "--paginate", "--slurp", path]
    pages = json.loads(gh_text(args, deadline=deadline))
    if not isinstance(pages, list) or not pages:
        raise ValueError("missing GitHub response pages")
    return pages


def ledger_dir(repo: str, number: int) -> str:
    """The pull request's one feature directory (the gates.md it adds or changes), or ''."""
    files = [f.get("filename") or "" for page in gh_pages(f"repos/{repo}/pulls/{number}/files?per_page=100")
             for f in page]
    dirs = sorted({str(Path(name).parent.as_posix()) for name in files if LEDGER_PATH_RE.match(name)})
    return dirs[0] if len(dirs) == 1 else ""


def read_file(repo: str, path: str, ref: str) -> str:
    """A file at `ref`, or '' when it doesn't exist."""
    try:
        return gh_text(["api", f"repos/{repo}/contents/{quote(path)}?ref={ref}",
                        "-H", "Accept: application/vnd.github.raw"])
    except subprocess.CalledProcessError as err:
        if "HTTP 404" in (err.stderr or ""):
            return ""
        raise


def read_ledger(repo: str, directory: str, ref: str) -> dict:
    return parse_ledger(read_file(repo, f"{directory}/gates.md", ref), read_file(repo, f"{directory}/tasks.md", ref),
                        read_file(repo, f"{directory}/questions.md", ref))


SHA = re.compile("[0-9a-f]{40}")
TASK_ID = re.compile(r"^\s*- \[([ xX])\] (T[0-9]+)\b", re.M)
EVIDENCE_FILES = ("gates.md", "tasks.md", "spec.md", "plan.md", "research.md")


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
    if policy is None:
        raise ValueError("execution policy unavailable")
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
            if not files[name] or sdd_gates._lines(prior[name]) != sdd_gates._lines(files[name]):
                raise ValueError("approved scope changed")
        before, lines = sdd_gates._task_blocks(prior["tasks.md"])
        after, others = sdd_gates._task_blocks(files["tasks.md"])
        if any(after.get(k) != v for k, v in before.items()) or not set(lines) <= set(others):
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
            if old.get("issue") != data["issue"] or before != after:
                raise ValueError("approval baseline mismatch")
            return dict(approval=sha, parent=parent, date=date, human=data["approved_by"].lstrip("@"), ledger=current,
                        issue=data["issue"], plan=files["plan.md"], steps=tuple(reversed(steps)))
        if old.get("approved_by") != data["approved_by"] or old.get("issue") != data["issue"]:
            raise ValueError("approval identity changed")
        sha, files = parent, prior
    raise ValueError("incomplete history")


def remote_history(repo, directory, head, deadline):
    def commit(sha):
        raw = gh_text(["api", f"repos/{repo}/commits/{sha}?per_page=100"], deadline=deadline)
        item = json.loads(raw)
        if (item["sha"] != sha or not item["parents"] or len(item["files"]) >= 100
                or any(not f.get("filename") for f in item["files"])):
            raise ValueError("truncated or mismatched commit")
        changed = {f[k] for f in item["files"] for k in ("filename", "previous_filename") if k in f}
        if len(item["parents"]) > 1:
            # GitHub's merge file list can omit changes relative to the first parent.
            changed.update(f"{directory}/{name}" for name in EVIDENCE_FILES)
        meta = item["commit"]
        return item["parents"][0]["sha"], meta["message"].split("\n")[0], changed, meta["committer"]["date"]

    def read(sha, name):
        path = f"repos/{repo}/contents/{quote(directory)}/{name}?ref={sha}"
        try:
            text = gh_text(["api", path, "-H", "Accept: application/vnd.github.raw"], deadline=deadline)
        except subprocess.CalledProcessError as err:
            if name == "research.md" and "HTTP 404" in (err.stderr or ""):
                return ""
            raise
        if len(text) > 512_000:
            raise ValueError("oversized evidence")
        return text

    return published_history(directory, head, commit, read)


def _capacity(scope, usage, plan, approval_body, now, *, runtime=None):
    """Fallback amounts come only from the approved version, never the current PR description."""
    rows = re.findall(r"^SDD capacity: (.+)$", plan + "\n" + approval_body, re.M)
    if len(rows) > 1 or (rows and len(rows[0]) > 1024):
        raise ValueError("ambiguous resource limits")
    bounds = json.loads(rows[0]) if rows else {}
    resources = {}
    if not isinstance(bounds, dict) or set(bounds) - {"time", "context", "cost"}:
        raise ValueError("invalid resource limits")
    for name in ("time", "context", "cost"):
        resource = (runtime or {}).get(name)
        if name in bounds:
            if not isinstance(bounds[name], list) or len(bounds[name]) != 3:
                raise ValueError("invalid resource bound")
            unit, maximum, total = bounds[name]
            bound = policy.Bound(scope, unit, maximum, total)
            if resource is None:
                resource = policy.Resource(unit, 1, bound=bound)
            else:
                resource = policy.Resource(resource.unit, resource.needed, resource.live, bound,
                                           resource.spent, resource.reserved)
        if resource is None:
            return None
        resources[name] = resource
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
    if not approvals or not re.search(rf"\b{parent}\b", approvals[-1]["body"]):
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
    usage = policy.Usage(scope, tuple(requests), tuple((run, matched.get(run)) for run in starts), True)
    capacity = _capacity(scope, usage, history["plan"], approvals[-1]["body"], now, runtime=runtime)
    writer = policy.Writer(head["ref"], latest, "agent")
    progress = policy.progress(steps, history["issue"], approval, start, consumed)
    if progress == "unknown":
        raise ValueError("invalid published evidence")
    completed = []
    for step in steps:
        completed = [t for t in completed if t in step.checked]
        completed.extend(t for t in step.checked if t not in completed)
    checkpoint = policy.Checkpoint(head["sha"], tuple(completed), tuple(t for t in steps[-1].tasks if t not in completed))
    session = policy.Session(start, head["sha"], latest in requests, manual_resume(comments, trusted, active[-1]))
    data = history["ledger"]["data"]
    hold = data.get("awaiting") != "agent" or any(
        label.get("name") == NEEDS_INPUT_LABEL for label in pr.get("labels") or [])
    state = policy.Execution(scope, scope, writer, writer, hold, history["ledger"]["questions_open"],
                             _int(data.get("converge_gap_passes", "0")), bool(triage_busy_reason(pr)),
                             True, True, not waiting_reason(history["ledger"]), data.get("converge") == "converged",
                             capacity, session=session)
    return dict(state=state, progress=progress, checkpoint=checkpoint, usage=usage, baseline=consumed)


def remote_evidence(repo, pr, directory, runs, comments, trusted, now, *, deadline=None):
    deadline = deadline if deadline is not None else time.monotonic() + 90
    history = remote_history(repo, directory, pr["head"]["sha"], deadline)
    return execution_evidence(repo, pr, directory, runs, comments, trusted, now, history)


def branch_runs(repo: str, branch: str, *, deadline: float | None = None) -> list[dict]:
    path = f"repos/{repo}/actions/runs?branch={quote(branch, safe='')}&event=dynamic&per_page=100"
    pages = gh_pages(path, deadline=deadline)
    runs = [run for page in pages for run in page["workflow_runs"]]
    if any(page.get("total_count", len(runs)) != len(runs) for page in pages):
        raise ValueError("incomplete branch run history")
    if any(run.get("path") == AGENT_PATH and run.get("head_branch", branch) != branch for run in runs):
        raise ValueError("Copilot session branch mismatch")
    return runs


def triage_busy_reason(pr: dict) -> str:
    labels = {label.get("name") for label in pr.get("labels") or []}
    return next((f"`{label}` is set" for label in TRIAGE_BUSY_LABELS if label in labels), "")


def pr_skip_reason(repo: str, pr: dict) -> str:
    """Why the pull request itself is ineligible for a relay, or '' when eligible."""
    head = pr.get("head") or {}
    if pr.get("state") != "open" or not (head.get("ref") or "").startswith("copilot/"):
        return "not an open Copilot pull request"
    if (head.get("repo") or {}).get("full_name") != repo:
        return "the branch isn't in this repository"
    if any(label.get("name") == NEEDS_INPUT_LABEL for label in pr.get("labels") or []):
        return "`sdd:needs-input` is set; waiting for a human decision"
    return triage_busy_reason(pr)


def paused_work(ledger: dict) -> bool:
    return bool(ledger["history"] and ledger["history"][-1].lower().startswith("paused")
                and (ledger["tasks_done"] < ledger["tasks_total"] or ledger["data"].get("converge") == "in-progress"))


def check_pr(repo: str, pr: dict, has_write: Callable[[str], bool], relay_token: str, dry_run: bool,
             now: datetime | None = None, *, handoff: str = "",
             start_wait: Callable[[dict, dict], tuple[str, str]] | None = None) -> tuple[str, str]:
    """Decide one pull request and carry it out. Returns (action, reason) for the sweep's summary."""
    if reason := pr_skip_reason(repo, pr):
        return "skip", reason
    number = int(pr["number"])
    head = pr["head"]
    directory = ledger_dir(repo, number)
    if not directory:
        return "skip", "no single feature ledger in the pull request"
    ledger = read_ledger(repo, directory, head["sha"])
    if reason := waiting_reason(ledger):
        return "skip", reason

    def comments_for_pr() -> list[dict]:
        return [c for page in gh_pages(f"repos/{repo}/issues/{number}/comments?per_page=100") for c in page]

    trusted = comment_trust(has_write)
    sessions = agent_sessions(branch_runs(repo, head["ref"]))
    if handoff and (not sessions or handoff_key(pr, sessions[-1]) != handoff or not paused_work(ledger)):
        return "skip", "the paused handoff changed or could not be verified"
    comments = comments_for_pr()
    now = now or datetime.now(timezone.utc)
    decision, _ = evaluate(repo, pr, directory, ledger, sessions, comments, trusted, now)
    if (decision.get("running") and start_wait and not handoff and relay_token and paused_work(ledger)
            and sessions[-1]["status"] in ("in_progress", "completed")
            and any(s.get("status") == "in_progress" for s in sessions)
            and decision["expected"]):
        return start_wait(pr, sessions[-1])
    if decision["action"] == "relay":
        if not relay_token:
            return "skip", "GH_AW_AGENT_TOKEN isn't available, so the sweep can't post `@copilot continue`"
        args = ["api", "--method", "POST", f"repos/{repo}/issues/{number}/comments",
                "-f", f"body={relay_body(ledger, decision)}"]
        if dry_run:
            print("DRY RUN: gh " + " ".join(args[:4]))
        else:
            # The relay's marker counts only when its sender passes the same trust rule; otherwise every
            # sweep would post "automatic session 1" again.
            try:
                sender = json.loads(gh_text(["api", "user"], token=relay_token)).get("login") or ""
            except (subprocess.CalledProcessError, json.JSONDecodeError):
                sender = ""
            if not sender or not has_write(sender):
                print(f"::warning::PR #{number}: the owner of GH_AW_AGENT_TOKEN ({sender or 'unknown'}) needs write "
                      "access and must not be in GH_AW_GITHUB_BLOCKED_USERS for automatic continuation.")
                return "skip", "the relay token's owner isn't trusted or couldn't be verified; continue manually"
            live = json.loads(gh_text(["api", f"repos/{repo}/pulls/{number}"]))
            if (live.get("state") != "open" or (live.get("head") or {}).get("sha") != head["sha"]
                    or live["head"].get("ref") != head["ref"]):
                return "skip", "the pull request closed or its head changed while checking continuation"
            if reason := pr_skip_reason(repo, live):
                return "skip", reason
            # A manual request can be visible before GitHub lists the replacement session.
            current = branch_runs(repo, head["ref"])
            comments = comments_for_pr()
            checked, _ = evaluate(repo, live, directory, ledger, current, comments, trusted, now)
            if checked != decision:
                return "skip", "sessions or continuation requests changed before posting"
            # History reads may take longer than shutdown. Check the mutable inputs last.
            final = json.loads(gh_text(["api", f"repos/{repo}/pulls/{number}"]))
            if (pr_skip_reason(repo, final) or final["head"]["sha"] != head["sha"]
                    or final["head"]["ref"] != head["ref"]
                    or agent_sessions(branch_runs(repo, head["ref"])) != agent_sessions(current)
                    or comments_for_pr() != comments):
                return "skip", "handoff changed before posting"
            gh_text(args, token=relay_token)
    elif decision["action"] == "stop":
        args = [sys.executable, str(Path(__file__).with_name("notify.py")), "continue-stopped", "--number", str(number),
                "--key", decision["key"], "--reason", decision["reason"]]
        if dry_run:
            print("DRY RUN: " + " ".join(args))
        else:
            subprocess.run(args, check=True)
    return decision["action"], decision["reason"]

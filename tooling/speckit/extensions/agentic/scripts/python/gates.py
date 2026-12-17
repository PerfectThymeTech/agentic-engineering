#!/usr/bin/env python3
"""Gate ledger helper for the agentic SDD harness (stdlib only).

Every feature directory (specs/<NNN>-<slug>/) and every idea assessment
directory (.specify/assessments/<NNN>-<slug>/) carries a ``gates.md`` file
whose flat ``key: value`` front matter records the state of each human-gated
step. Agents update it through this script, and CI calls ``check`` to enforce
the process deterministically before merge.

Two ledger kinds exist. ``sdd`` (the default, and implied when ``kind`` is
absent) tracks a feature; ``assess`` tracks an idea assessment.

Usage:
  gates.py init     --feature-dir DIR [--issue N] [--kind sdd|assess]
  gates.py get      --feature-dir DIR [KEY]
  gates.py set      --feature-dir DIR KEY=VALUE [KEY=VALUE ...]
  gates.py log      --feature-dir DIR MESSAGE
  gates.py phase    --feature-dir DIR
  gates.py status   --feature-dir DIR [--format markdown|json]
  gates.py check    --feature-dir DIR [--require any|merge]
  gates.py progress --feature-dir DIR [--format text|json]
  gates.py converge-limit --feature-dir DIR
  gates.py budget   [--feature-dir DIR] [--reserve MIN] [--format text|json|hook]
                    [--event EVENT ...] [--duration-seconds N] [--pending SHA ...]

For execution, supply the ordered unpublished task SHAs (repeat ``--pending``)
with ``--event commit`` immediately after a tested commit. Use ``--event before``
before work, repeat ``--event`` for coincident triggers, and use ``--event
confirmed`` only after verifying remote inclusion. Use ``--event resume`` to
reconcile a new session against the live branch. Resume and handoff check
the live base; integrate only the reported revision when required and
rerun affected checks before continuing. The timer is advisory.
Omitted duration before an action means unknown. Only the trusted adapter can
supply an Execution snapshot; CLI flags and disposable timers cannot grant work.

``progress`` counts the tasks in ``tasks.md`` and lists all open candidates in
file order, not permission to skip prerequisites. ``budget`` reports the minutes left in a Copilot
cloud agent session on GitHub Actions. ``copilot-setup-steps.yml`` records the
session start in SDD_SESSION_START (epoch seconds) and, for hooks that don't
inherit GITHUB_ENV, in the gitignored ``.runtime/session-start`` next to the
extension and in ``/tmp/sdd-session-start``. Copilot sets the session limit in
COPILOT_AGENT_TIMEOUT_MIN (default 59). It exits 1 when fewer than
``--reserve`` minutes remain. Without a recorded start (a local or live
session), there's no time limit and it exits 0. ``--format hook`` backs the
agentic extension's ``post_tool_use`` event, so the check runs after every
tool call without the agent having to remember it: it reads the hook's JSON
payload on stdin, always exits 0, and prints Copilot hook output
(``{"additionalContext": ...}``) for checkpoint reminders, under the reserve
(once per agent per minute left) or after a push (a tool whose name ends in
``report_progress``). Each hook run also appends one line (time, tool name,
working directory, where the session start came from; never other payload
content) to the gitignored ``.runtime/budget-hook.log``, kept to its last
HOOK_LOG_MAX_LINES lines.
``converge-limit`` exits 1 after five nonconverging passes without a new
human decision, regardless of how many sessions ran those passes.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, replace
from functools import lru_cache
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

LEDGER = "gates.md"

SCHEMAS = {
    "sdd": {
        "allowed": {
            "awaiting": {"human", "agent", "none"},
            "clarify": {"pending", "in-progress", "passed"},
            "plan": {"pending", "done"},
            "tasks": {"pending", "done"},
            "analyze": {"pending", "in-progress", "passed"},
            "approval": {"pending", "approved"},
            "implement": {"pending", "in-progress", "done"},
            "converge": {"pending", "in-progress", "converged"},
        },
        "ints": {"clarify_rounds", "analyze_passes", "accepted_risks", "converge_passes",
                 "converge_gap_passes", "review_rounds"},
        "defaults": {
            "feature": "",
            "issue": "none",
            "awaiting": "agent",
            "clarify": "pending",
            "clarify_rounds": "0",
            "plan": "pending",
            "tasks": "pending",
            "analyze": "pending",
            "analyze_passes": "0",
            "accepted_risks": "0",
            "approval": "pending",
            "approved_by": "",
            "implement": "pending",
            "converge": "pending",
            "converge_passes": "0",
            "converge_gap_passes": "0",
            "review_rounds": "0",
            "updated": "",
        },
        "labels": {
            "specify": "sdd:specify",
            "clarify": "sdd:clarify",
            "plan": "sdd:plan",
            "analyze": "sdd:analyze",
            "approval": "sdd:approval",
            "implement": "sdd:implement",
            "review": "sdd:review",
        },
        "template": "gates-template.md",
        "name_key": "feature",
    },
    "assess": {
        "allowed": {
            "awaiting": {"human", "agent", "none"},
            "intake": {"pending", "done"},
            "research": {"pending", "done", "skipped"},
            "define": {"pending", "done"},
            "shape": {"pending", "done", "skipped"},
            "decide": {"pending", "done"},
            "verdict": {"pending", "go", "needs-clarification", "kill"},
            "approval": {"pending", "approved"},
        },
        "ints": {"clarify_rounds", "review_rounds"},
        "defaults": {
            "kind": "assess",
            "assessment": "",
            "issue": "none",
            "awaiting": "agent",
            "intake": "pending",
            "research": "pending",
            "define": "pending",
            "shape": "pending",
            "decide": "pending",
            "verdict": "pending",
            "clarify_rounds": "0",
            "approval": "pending",
            "approved_by": "",
            "review_rounds": "0",
            "updated": "",
        },
        "labels": {
            "running": "assess:running",
            "clarify": "assess:clarify",
            "approval": "assess:approval",
            "review": "assess:review",
        },
        "template": "assess-gates-template.md",
        "name_key": "assessment",
    },
}

# Backwards-compatible aliases for the SDD schema.
ALLOWED = SCHEMAS["sdd"]["allowed"]
DEFAULTS = SCHEMAS["sdd"]["defaults"]
PHASE_LABELS = SCHEMAS["sdd"]["labels"]

FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
LINE_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*$")
VERDICT_RE = re.compile(r"^\s*[-*]\s*\*\*Verdict\*\*\s*:\s*`?([a-z-]+)`?\s*$", re.MULTILINE)
TASK_RE = re.compile(r"^\s*- \[([ xX])\] (T\d+)\b")
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")
HISTORY_ENTRY_RE = re.compile(r"^- \d{4}-\d{2}-\d{2} — (.+)$", re.MULTILINE)

MAX_CONVERGE_GAP_PASSES = 5
SESSION_START_ENV = "SDD_SESSION_START"
SESSION_LIMIT_ENV = "COPILOT_AGENT_TIMEOUT_MIN"
DEFAULT_SESSION_MINUTES = 59
# Enough to merge the default branch, run the tests, push, and refresh the status block.
DEFAULT_RESERVE_MINUTES = 12
# Gitignored files in the checkout, next to the extension: the setup steps' copy of the session start and the
# budget hook's breadcrumb log.
RUNTIME_DIR = Path(__file__).resolve().parents[2] / ".runtime"
SESSION_START_FILE = "session-start"
SESSION_START_TMP_FILE = "sdd-session-start"
HOOK_LOG_FILE = "budget-hook.log"
HOOK_LOG_MAX_LINES = 200


def _today() -> str:
    return _dt.date.today().isoformat()


def kind_of(data: dict[str, str]) -> str:
    kind = data.get("kind", "sdd") or "sdd"
    if kind not in SCHEMAS:
        raise SystemExit(f"error: unknown ledger kind {kind!r} (allowed: {', '.join(SCHEMAS)})")
    return kind


def _schema(data: dict[str, str]) -> dict:
    return SCHEMAS[kind_of(data)]


def _template_path(kind: str) -> Path:
    # Installed layout: .specify/extensions/agentic/scripts/python/gates.py
    return Path(__file__).resolve().parents[2] / "templates" / SCHEMAS[kind]["template"]


def _read(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    match = FRONT_RE.match(text)
    if not match:
        raise SystemExit(f"error: {path} has no front matter block")
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = LINE_RE.match(line)
        if not m:
            raise SystemExit(f"error: unparseable front matter line in {path}: {line!r}")
        value = m.group(2)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        data[m.group(1)] = value
    return data, text[match.end():]


def _write(path: Path, data: dict[str, str], body: str) -> None:
    defaults = _schema(data)["defaults"]
    order = list(defaults.keys())
    keys = order + sorted(k for k in data if k not in order)
    lines = [f"{k}: {data.get(k, defaults.get(k, ''))}".rstrip() for k in keys]
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + body, encoding="utf-8", newline="\n")


def _validate(data: dict[str, str]) -> list[str]:
    schema = _schema(data)
    errors = []
    for key, allowed in schema["allowed"].items():
        value = data.get(key, schema["defaults"][key])
        if value not in allowed:
            errors.append(f"{key}={value!r} (allowed: {', '.join(sorted(allowed))})")
    for key in schema["ints"]:
        value = data.get(key, schema["defaults"][key])
        if not value.isdigit():
            errors.append(f"{key}={value!r} must be a non-negative integer")
    return errors


def _ledger(feature_dir: str) -> Path:
    return Path(feature_dir) / LEDGER


def decision_verdict(feature_dir: Path) -> str:
    """The verdict recorded in decision.md, or "" when absent or unfilled."""
    decision = feature_dir / "decision.md"
    if not decision.exists():
        return ""
    match = VERDICT_RE.search(decision.read_text(encoding="utf-8"))
    return match.group(1) if match else ""


def _stages_done(data: dict[str, str]) -> bool:
    return (data.get("intake") == "done" and data.get("research") in ("done", "skipped")
            and data.get("define") == "done" and data.get("shape") in ("done", "skipped")
            and data.get("decide") == "done")


def compute_phase(feature_dir: Path, data: dict[str, str]) -> str:
    if kind_of(data) == "assess":
        if not _stages_done(data):
            return "running"
        if data.get("approval") == "approved":
            return "review"
        if data.get("verdict") in ("pending", "needs-clarification"):
            return "clarify"
        return "approval"
    if not (feature_dir / "spec.md").exists():
        return "specify"
    if data.get("clarify") != "passed":
        return "clarify"
    if data.get("plan") != "done" or data.get("tasks") != "done":
        return "plan"
    if data.get("analyze") != "passed":
        return "analyze"
    if data.get("approval") != "approved":
        return "approval"
    if data.get("implement") != "done" or data.get("converge") != "converged":
        return "implement"
    return "review"


def _open_questions(feature_dir: Path) -> int:
    qfile = feature_dir / "questions.md"
    if not qfile.exists():
        return 0
    text = qfile.read_text(encoding="utf-8")
    match = FRONT_RE.match(text)
    if match and re.search(r"^status:\s*open\s*$", match.group(1), re.MULTILINE):
        return len(re.findall(r"^## Q\d+", text, re.MULTILINE))
    return 0


def _assess_merge_problems(feature_dir: Path, data: dict[str, str]) -> list[str]:
    problems = []
    for key in ("intake", "define", "decide"):
        if data.get(key) != "done":
            problems.append(f"stage `{key}` is `{data.get(key)}` (needs `done`)")
    verdict = data.get("verdict")
    for key in ("research", "shape"):
        needed = ("done",) if verdict == "go" else ("done", "skipped")
        if data.get(key) not in needed:
            problems.append(f"stage `{key}` is `{data.get(key)}` (needs `{' or '.join(needed)}`"
                            f"{' for a go verdict' if verdict == 'go' else ''})")
    if verdict == "pending":
        problems.append("no verdict recorded")
    if data.get("approval") != "approved":
        problems.append(f"gate `approval` is `{data.get('approval')}` (needs `approved`)")
    recorded = decision_verdict(feature_dir)
    if not recorded:
        problems.append("decision.md is missing or has no filled-in `**Verdict**:` line")
    elif recorded != verdict:
        problems.append(f"decision.md says `{recorded}` but the ledger says `{verdict}`")
    return problems


def merge_problems(feature_dir: Path, data: dict[str, str]) -> list[str]:
    if kind_of(data) == "assess":
        problems = _assess_merge_problems(feature_dir, data)
    else:
        problems = []
        expectations = {
            "clarify": "passed",
            "plan": "done",
            "tasks": "done",
            "analyze": "passed",
            "approval": "approved",
            "implement": "done",
            "converge": "converged",
        }
        for key, expected in expectations.items():
            if data.get(key) != expected:
                problems.append(f"gate `{key}` is `{data.get(key)}` (needs `{expected}`)")
        spec = feature_dir / "spec.md"
        if spec.exists() and "[NEEDS CLARIFICATION" in spec.read_text(encoding="utf-8"):
            problems.append("spec.md still contains [NEEDS CLARIFICATION] markers")
        tasks = feature_dir / "tasks.md"
        if tasks.exists():
            unchecked = re.findall(r"^\s*- \[ \] (T\d+)", tasks.read_text(encoding="utf-8"), re.MULTILINE)
            if unchecked:
                problems.append(f"tasks.md has {len(unchecked)} unchecked task(s): {', '.join(unchecked[:10])}")
        else:
            problems.append("tasks.md is missing")
    if data.get("awaiting") == "human":
        problems.append("ledger says the item is still awaiting human input")
    if _open_questions(feature_dir):
        problems.append("questions.md still has open questions")
    return problems


def task_progress(feature_dir: Path) -> dict:
    """Keep the next task's phase count separate from the ordered cross-phase candidates."""
    tasks = feature_dir / "tasks.md"
    result = {"exists": tasks.exists(), "done": 0, "total": 0, "next": "", "phase": "", "phase_open": 0, "scope": []}
    if not tasks.exists():
        return result
    section = ""
    in_first_open_phase = False
    for line in tasks.read_text(encoding="utf-8").splitlines():
        heading = SECTION_RE.match(line)
        if heading:
            section = heading.group(1)
            in_first_open_phase = False
            continue
        task = TASK_RE.match(line)
        if not task:
            continue
        result["total"] += 1
        if task.group(1) != " ":
            result["done"] += 1
            continue
        if not result["next"]:
            result["next"], result["phase"] = task.group(2), section
            in_first_open_phase = True
        if in_first_open_phase:
            result["phase_open"] += 1
        result["scope"].append(task.group(2))
    return result


def session_start(environ: dict) -> tuple[str, str]:
    """The recorded session start (epoch seconds) and its source: ``env``, or the setup steps' copies for hooks
    that don't inherit GITHUB_ENV (``file`` in the checkout, ``tmp``). ``("", "none")`` without one."""
    value = str(environ.get(SESSION_START_ENV, "")).strip()
    if value.isdigit():
        return value, "env"
    for source, path in (("file", RUNTIME_DIR / SESSION_START_FILE),
                         ("tmp", Path(tempfile.gettempdir()) / SESSION_START_TMP_FILE)):
        try:
            value = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if value.isdigit():
            return value, source
    return "", "none"


def session_budget(environ: dict, now: float, reserve: int = DEFAULT_RESERVE_MINUTES) -> dict:
    """Minutes left in the cloud agent session, from the recorded start and Copilot's session limit."""
    try:
        start = int(environ.get(SESSION_START_ENV, ""))
    except ValueError:
        return {"limited": False, "reserve": reserve, "stop": False}
    try:
        limit = int(environ.get(SESSION_LIMIT_ENV, ""))
    except ValueError:
        limit = DEFAULT_SESSION_MINUTES
    if limit <= 0:
        limit = DEFAULT_SESSION_MINUTES
    left = max(0, math.floor((start + limit * 60 - now) / 60))
    return {"limited": True, "minutes_total": limit, "minutes_left": left, "reserve": reserve, "stop": left < reserve}


def hook_message(budget: dict, tool_name: str, last_stop: int | None, *, executing: bool = False) -> str:
    """What the post_tool_use hook adds to a tool's result: under the reserve, the stop notice, once per minute
    left (``last_stop`` is the minutes left it was last given at); otherwise the minutes left after each push."""
    if not budget["limited"]:
        return ""
    left, total, reserve = budget["minutes_left"], budget["minutes_total"], budget["reserve"]
    if budget["stop"]:
        if last_stop == left:
            return ""
        base = "check base freshness and integrate only if required" if executing else "merge the default branch"
        return (f"⏱️ Session time budget: {left} of {total} minutes left, under the {reserve}-minute reserve "
                "(checked automatically after each tool call). Don't start another task, round, or pass. Pause "
                "cleanly now as the active Spec Kit command describes: commit and push the finished work "
                f"(`report_progress` in a cloud agent session), {base}, log the pause with "
                "`gates.py log \"paused ...: session time budget\"`, push, refresh the status block with "
                "`/speckit-agentic-pr`, and end the session with **How to continue**. Outside SDD work, commit and "
                "push what you have now.")
    # The cloud agent may namespace its tools, for example `engine-tools-report_progress`.
    if tool_name.endswith("report_progress"):
        return f"Session time budget: {left} of {total} minutes left (reserve {reserve})."
    return ""


def _hook_breadcrumb(now: float, tool_name: str, source: str, budget: dict, said: str) -> None:
    """Append one line per hook run to the runtime log, so a session can show whether and how the hook ran."""
    name = re.sub(r"[^\w.:/-]", "?", tool_name)[:80] or "-"
    stamp = _dt.datetime.fromtimestamp(now, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = RUNTIME_DIR / HOOK_LOG_FILE
    try:
        line = (f"{stamp} tool={name} cwd={os.getcwd()} start={source} "
                f"left={budget.get('minutes_left', '-')} said={said}\n")
        path.parent.mkdir(parents=True, exist_ok=True)
        # Keep the lock file stable and separate so readers can still open the log directly.
        with path.with_suffix(".log.lock").open("a+b") as lock:
            if os.name == "nt":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                lines = path.read_text(encoding="utf-8").splitlines(keepends=True) if path.exists() else []
                path.write_text("".join(lines[-(HOOK_LOG_MAX_LINES - 1):] + [line]), encoding="utf-8")
            finally:
                # Closing releases flock; Windows may release a byte-range lock late, so unlock it explicitly.
                if os.name == "nt":
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    except (OSError, ValueError):
        pass


def _hook_state(environ: dict, agent_id: str) -> Path | None:
    """Per-session stop notice state, with separate files for identified agents."""
    start = environ.get(SESSION_START_ENV, "")
    if not start.isdigit():
        return None
    # Use a fixed-length filename suffix even for IDs containing path separators.
    suffix = ""
    if agent_id:
        digest = hashlib.sha256(agent_id.encode("utf-8", errors="surrogatepass")).hexdigest()
        suffix = f"-agent-{digest}"
    return Path(tempfile.gettempdir()) / f"sdd-budget-{start}{suffix}"


def _hook_payload() -> dict:
    """Read the hook payload on stdin; missing or invalid input supplies no metadata."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        payload = json.loads(sys.stdin.read() or "{}")
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def last_history_entry(body: str) -> str:
    entries = HISTORY_ENTRY_RE.findall(body.split("## History", 1)[-1]) if "## History" in body else []
    return entries[-1].strip() if entries else ""


def paused_entry(data: dict[str, str], body: str) -> str:
    """The pause the ledger ends on (a session stopped cleanly with agent work left), or ''."""
    entry = last_history_entry(body)
    return entry if data.get("awaiting") == "agent" and entry.lower().startswith("paused") else ""


ICONS = {"passed": "✅", "done": "✅", "approved": "✅", "converged": "✅", "skipped": "➖",
         "in-progress": "🔄", "pending": "⏳", "go": "🟢", "kill": "🛑", "needs-clarification": "❓"}


def _approver(data: dict[str, str]) -> str:
    return f"@{data['approved_by'].lstrip('@')}" if data.get("approved_by") else ""


def render_status(feature_dir: Path, data: dict[str, str], body: str = "") -> str:
    phase = compute_phase(feature_dir, data)
    kind = kind_of(data)
    if kind == "assess":
        title = "Assessment"
        rows = [
            ("Intake", data.get("intake"), "intake.md"),
            ("Research", data.get("research"), "research.md"),
            ("Define", data.get("define"), "problem.md"),
            ("Shape", data.get("shape"), "concept.md"),
            ("Decide", data.get("decide"), "decision.md"),
            ("Verdict", data.get("verdict"), f"{data.get('clarify_rounds')} clarification round(s)"),
            ("Human approval of the verdict", data.get("approval"), _approver(data)),
        ]
    else:
        title = "Feature"
        rows = [
            ("Clarify loop", data.get("clarify"), f"{data.get('clarify_rounds')} round(s)"),
            ("Plan", data.get("plan"), ""),
            ("Tasks", data.get("tasks"), ""),
            ("Analyze loop", data.get("analyze"),
             f"{data.get('analyze_passes')} pass(es), {data.get('accepted_risks')} accepted risk(s)"),
            ("Approval to implement", data.get("approval"), _approver(data)),
            ("Implement", data.get("implement"), _progress_note(feature_dir)),
            ("Converge loop", data.get("converge"), f"{data.get('converge_passes')} pass(es)"),
        ]
    if data.get("review_rounds", "0") not in ("", "0"):
        rows.append(("Review triage", "", f"{data.get('review_rounds')} round(s); see the PR summary comments"))
    issue = data.get("issue", "none")
    name = data.get(SCHEMAS[kind]["name_key"]) or feature_dir.name
    out = [
        f"**{title}** `{name}` · "
        f"**Issue** {'#' + issue if issue.isdigit() else 'none'} · "
        f"**Phase** `{phase}` · **Waiting on** `{data.get('awaiting')}`",
        "",
        "| Gate | State | Notes |",
        "| --- | --- | --- |",
    ]
    for gate, state, note in rows:
        out.append(f"| {gate} | {ICONS.get(state or '', '•')} {state} | {note} |")
    open_q = _open_questions(feature_dir)
    if open_q:
        out += ["", f"❓ **{open_q} open question(s)** in `{feature_dir.as_posix()}/questions.md` — "
                "answer them in a PR comment that starts with `@copilot`."]
    paused = paused_entry(data, body) if kind == "sdd" else ""
    if paused:
        out += ["", f"⏸️ **Paused** {paused[len('paused'):].strip().rstrip('.')}. To continue, comment "
                "`@copilot continue` on the pull request (or run `/speckit-agentic-start` in a live session)."]
    return "\n".join(out)


def _progress_note(feature_dir: Path) -> str:
    progress = task_progress(feature_dir)
    if not progress["total"]:
        return ""
    note = f"{progress['done']}/{progress['total']} tasks"
    return note + (f"; next {progress['next']}" if progress["next"] else "")


def cmd_init(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    path = _ledger(args.feature_dir)
    if path.exists():
        print(f"exists: {path.as_posix()}")
        return 0
    feature_dir.mkdir(parents=True, exist_ok=True)
    schema = SCHEMAS[args.kind]
    template = _template_path(args.kind)
    body = "\n# Gate ledger\n\n## History\n\n"
    if template.exists():
        _, body = _read(template)
    data = dict(schema["defaults"])
    data[schema["name_key"]] = feature_dir.name
    issue = args.issue
    if not issue:
        m = re.match(r"^(\d{1,7})-", feature_dir.name)
        issue = str(int(m.group(1))) if m else "none"
    data["issue"] = issue
    data["updated"] = _today()
    body = body.replace("[FEATURE]", feature_dir.name)
    _write(path, data, body)
    print(f"created: {path.as_posix()}")
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    data, _ = _read(_ledger(args.feature_dir))
    if args.key:
        print(data.get(args.key, _schema(data)["defaults"].get(args.key, "")))
    else:
        print(json.dumps(data, indent=2))
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    path = _ledger(args.feature_dir)
    data, body = _read(path)
    kind = kind_of(data)
    for pair in args.pairs:
        if "=" not in pair:
            raise SystemExit(f"error: expected KEY=VALUE, got {pair!r}")
        key, value = pair.split("=", 1)
        key, value = key.strip(), value.strip()
        if key == "kind" and value != kind:
            raise SystemExit("error: a ledger's kind can't change")
        foreign = {k for other, schema in SCHEMAS.items() if other != kind for k in schema["allowed"]}
        if key in foreign - set(SCHEMAS[kind]["allowed"]):
            raise SystemExit(f"error: `{key}` isn't a gate of a `{kind}` ledger")
        if key == "approved_by":
            # A leading "@" would make the front matter invalid YAML.
            value = value.lstrip("@")
        data[key] = value
    data["updated"] = _today()
    errors = _validate(data)
    if errors:
        raise SystemExit("error: invalid ledger values: " + "; ".join(errors))
    _write(path, data, body)
    print(json.dumps(data, indent=2))
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    path = _ledger(args.feature_dir)
    data, body = _read(path)
    entry = f"- {_today()} — {args.message.strip()}\n"
    if "## History" in body:
        trimmed = body.rstrip("\n")
        separator = "\n\n" if trimmed.endswith("## History") else "\n"
        body = trimmed + separator + entry
    else:
        body = body.rstrip("\n") + "\n\n## History\n\n" + entry
    data["updated"] = _today()
    _write(path, data, body)
    print(entry.strip())
    return 0


def cmd_phase(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    data, _ = _read(_ledger(args.feature_dir))
    schema = _schema(data)
    phase = compute_phase(feature_dir, data)
    print(json.dumps({
        "kind": kind_of(data),
        "phase": phase,
        "label": schema["labels"][phase],
        "phase_labels": sorted(schema["labels"].values()),
        "needs_input": data.get("awaiting") == "human",
    }))
    return 0


def _status_checkpoint(feature: Path):
    """Do not fetch, modify tracking refs or substitute local HEAD for the remote branch."""
    unfinished = None
    try:
        branch = _git(feature, "symbolic-ref", "--short", "HEAD")
        unfinished = bool(_git(feature, "status", "--porcelain"))
        head = _advertised_tip(feature, f"refs/heads/{branch}")
        history = local_history(feature, head)
        root = Path(_git(feature, "rev-parse", "--show-toplevel"))
        done, opened, _ = _task_history(root, f"specs/{feature.name}/tasks.md", history["approval"], head)
        return _execution_policy().Checkpoint(head, done, opened), unfinished
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, ImportError):
        return None, unfinished


def cmd_status(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    data, body = _read(_ledger(args.feature_dir))
    payload = dict(data, kind=kind_of(data), phase=compute_phase(feature_dir, data),
                   open_questions=_open_questions(feature_dir))
    if payload["kind"] == "sdd":
        progress = task_progress(feature_dir)
        payload.update(tasks_done=progress["done"], tasks_total=progress["total"], paused=paused_entry(data, body))
    formatter = None
    if payload["phase"] == "implement" and os.environ.get("SDD_STATUS_DETAILS_ONLY") != "1":
        try:
            formatter = _ci_module("status_block")
        except (ImportError, OSError):
            pass  # A standalone ledger remains readable without the execution tooling.
    if formatter:
        checkpoint, unfinished = _status_checkpoint(feature_dir)
        payload["published_progress"] = (f"{len(checkpoint.completed)}/"
                                         f"{len(checkpoint.completed) + len(checkpoint.open)}"
                                         if checkpoint else "unknown")
        state = args.execution
        if state and (not state.scope or state.scope.feature != data.get("feature")
                      or state.scope.human != data.get("approved_by", "").lstrip("@")
                      or not checkpoint or (state.session and state.session.expected_head != checkpoint.sha)):
            state = None
        capacity = state.capacity if state else None
        payload["execution"] = formatter.execution_details(
            checkpoint, capacity, capacity.usage if capacity else None, unfinished=unfinished,
            writer=state.writer if state else None)
        if state:
            decision = _execution_policy().decide(state)
            actor = "Maintainer" if decision.actor == "human" else decision.actor.capitalize()
            payload["execution_next"] = f"{actor}: {decision.reason}"
        else:
            payload["execution_next"] = "Maintainer: execution evidence unavailable"
    if args.format == "json":
        print(json.dumps(payload, indent=2))
    else:
        status = render_status(feature_dir, data, body)
        if formatter:
            print(formatter.feature_summary(feature_dir, payload, None, "", "",
                                            question_count=payload["open_questions"]))
            print()
            status = status.replace("| Implement |", "| Implement (checkout) |", 1)
            status = formatter.execution_rows(status, payload["execution"])
        print(status)
    return 0


def cmd_progress(args: argparse.Namespace) -> int:
    progress = task_progress(Path(args.feature_dir))
    if args.format == "json":
        print(json.dumps(progress))
        return 0
    if not progress["exists"]:
        print("tasks.md is missing")
    elif not progress["next"]:
        print(f"tasks: {progress['done']}/{progress['total']} done; none open")
    else:
        print(f"tasks: {progress['done']}/{progress['total']} done\n"
              f"next: {progress['next']} in \"{progress['phase']}\" ({progress['phase_open']} open in this phase)\n"
              f"candidates: {', '.join(progress['scope'])}")
    return 0


def cmd_converge_limit(args: argparse.Namespace) -> int:
    data, _ = _read(_ledger(args.feature_dir))
    if kind_of(data) != "sdd":
        print("error: converge-limit requires an SDD ledger", file=sys.stderr)
        return 2
    key = "converge_gap_passes"
    value = data.get(key, DEFAULTS[key])
    if not value.isdecimal():
        print(f"error: {key}={value!r} must be a non-negative integer", file=sys.stderr)
        return 2
    count = int(value)
    print(f"{count}/{MAX_CONVERGE_GAP_PASSES} nonconverging passes")
    return 1 if count >= MAX_CONVERGE_GAP_PASSES else 0


@lru_cache(maxsize=1)
def _execution_policy():
    """Load only the repository sibling of this source or installed extension."""
    base = Path(__file__).resolve().parents[4]
    if base.name == ".specify":
        tooling = base.parent / "tooling"
    elif base.name == "speckit" and base.parent.name == "tooling":
        tooling = base.parent
    else:
        raise ImportError("unknown extension layout")
    path = tooling / "ci" / "execution_policy.py"
    spec = importlib.util.spec_from_file_location("execution_policy", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(directory: Path, *args: str) -> str:
    result = subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", *args], cwd=directory,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=30, check=True,
                            capture_output=True, encoding="utf-8")
    return result.stdout.rstrip("\n")


@lru_cache(maxsize=2)
def _ci_module(name):
    directory = Path(_execution_policy().__file__).parent
    original = sys.path.copy()
    sys.path.insert(0, str(directory))
    try:
        module = importlib.import_module(name)
        if Path(module.__file__).resolve().parent != directory:
            raise ImportError("unexpected execution tooling")
        return module
    finally:
        sys.path[:] = original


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

    return _ci_module("auto_continue").published_history(directory, head, commit, read)


def local_evidence(feature: Path, repo, pr, runs, comments, trusted, now, *, runtime=None, base=None,
                   validated=False, dependencies_ready=False):
    """Build the execution snapshot for main(..., execution=...) from trusted session inputs."""
    reader = _ci_module("auto_continue")
    branch = _git(feature, "symbolic-ref", "--short", "HEAD")
    if pr["head"]["ref"] != branch or pr["head"]["repo"]["full_name"] != repo or pr["state"] != "open":
        raise ValueError("checkout does not match pull request")
    head = _remote_tip(feature, branch)
    if head != pr["head"]["sha"]:
        raise ValueError("remote advanced")
    history = local_history(feature, head)
    evidence = reader.execution_evidence(repo, pr, f"specs/{feature.name}", runs, comments, trusted, now, history,
                                         runtime=runtime)
    evidence["state"] = replace(evidence["state"], base=base, validated=validated,
                                dependencies_ready=dependencies_ready)
    return evidence


def _remote_tip(root: Path, branch: str) -> str:
    ref = f"refs/heads/{branch}"
    _git(root, "check-ref-format", ref)
    # Fetch objects without updating the checkout, tracking refs or another worker's FETCH_HEAD.
    _git(root, "fetch", "--no-tags", "--no-write-fetch-head", "--refmap=", "origin", ref)
    return _advertised_tip(root, ref)


def _advertised_tip(root: Path, ref: str) -> str:
    sha, name = _git(root, "ls-remote", "--exit-code", "--refs", "origin", ref).split("\t")
    if name != ref or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("ambiguous remote head")
    _git(root, "cat-file", "-e", f"{sha}^{{commit}}")
    return sha


def _task_history(root: Path, path: str, start: str, tip: str):
    """Order completions by first-parent checkbox transitions, not task number or file order."""
    def tasks_at(sha):
        tasks = {}
        for line in _git(root, "show", f"{sha}:{path}").splitlines():
            match = TASK_RE.match(line)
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
    """Read a live branch snapshot. Never push, reset, or infer publication from a tool result."""
    policy = _execution_policy()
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


def inspect_base(feature: Path, state, head: str):
    """Compare pinned revisions without merging into the worktree or trusting a cached tracking ref."""
    policy = _execution_policy()
    base = state.base
    if (base is None or not state.may_publish() or not isinstance(base.branch, str)
            or not base.branch or base.branch == state.writer.branch
            or not isinstance(base.validated_revision, str) or not re.fullmatch("[0-9a-f]{40}", base.validated_revision)):
        return policy.BaseDecision("stop", "base evidence unavailable")
    try:
        root = Path(_git(feature, "rev-parse", "--show-toplevel"))
        sha = _remote_tip(root, base.branch)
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
                _git(root, "merge-tree", "--write-tree", head, sha)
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


def _timer_path(session: str) -> Path | None:
    if not session:
        return None
    digest = hashlib.sha256(session.encode("utf-8", errors="surrogatepass")).hexdigest()
    return RUNTIME_DIR / f"checkpoint-{digest}.json"


def _valid_commits(commits, policy) -> bool:
    return (isinstance(commits, list) and len(commits) <= policy.MAX_PENDING
            and all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha) for sha in commits)
            and len(set(commits)) == len(commits))


def _read_timer(path: Path | None) -> dict:
    if path is None:
        return {}
    try:
        with path.open(encoding="utf-8") as stream:
            timer = json.loads(stream.read(2048))
        if (isinstance(timer, dict) and _valid_commits(timer.get("commits"), _execution_policy())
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


def _checkpoint_notice(timer: dict, reserve: bool) -> str:
    """A reminder only. In particular, seeing report_progress is not confirmation."""
    if not timer:
        return ""
    if timer.get("invalid"):
        return "Invalid checkpoint timer; recheck unpublished work before continuing."
    publish = timer["publish"]
    if timer["commits"] and publish == "none" and timer["next"] == "work":
        batch = _execution_policy().Batch(tuple(timer["commits"]), timer.get("start"))
        publish = batch.publication(int(time.monotonic()), events=("reserve",) if reserve else ())
    if publish != "none" or timer["next"] != "work":
        return (f"Execution checkpoint: publish={publish} next={timer['next']} actor={timer['actor']}; "
                "stop and rerun the execution preflight before more work.")
    if timer.get("base_action") in ("integrate", "recheck", "dependency"):
        return (f"Execution checkpoint: base={timer['base_action']} actor=agent; "
                "rerun affected checks and the execution preflight before more work.")
    return ""


def _pending_batch(policy, args, timer, now):
    """Only a first commit following a known empty batch can start a new clock."""
    if (not set(args.event) <= policy.BATCH_EVENTS | {"before", "commit", "confirmed", "resume"}
            or not _valid_commits(args.pending, policy)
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


def _preflight(args, session: str, budget: dict, execution) -> dict:
    """Use the current evidence on every action; persist only a disposable monotonic timer."""
    policy = _execution_policy()
    feature = Path(args.feature_dir)
    data, _ = _read(feature / LEDGER)
    if (kind_of(data) != "sdd" or _validate(data) or compute_phase(feature, data) != "implement"
            or not data.get("approved_by")):
        return dict(stop=True, publish="none", next="human", actor="human", reason="implementation approval required")
    if execution is None:
        return dict(stop=True, publish="none", next="human", actor="human", reason="execution evidence unavailable")

    path = _timer_path(session)
    timer = _read_timer(path)
    identity = hashlib.sha256(os.fsencode(feature.resolve())).hexdigest()
    now = int(time.monotonic())
    if timer.get("feature") != identity:
        timer = {}
    batch = _pending_batch(policy, args, timer, now)
    events = tuple(args.event)
    duration = args.duration_seconds
    if "commit" in events and "before" not in events and duration is None:
        duration = 0
    reserve = budget["stop"] or (budget["limited"] and duration is not None
                                 and duration > (budget["minutes_left"] - budget["reserve"]) * 60)
    if reserve:
        events += ("reserve",)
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
    opened = questions.exists() and _read(questions)[0].get("status") == "open"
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
    start = batch.start
    left = max(0, policy.CHECKPOINT_SECONDS - (now - start)) if start is not None and 0 <= start <= now else None
    return {**asdict(decision), **details, "pending": len(batch.commits), "seconds_left": left,
            "stop": not decision.can_work or bool(base and base.recheck)}


def cmd_budget(args: argparse.Namespace) -> int:
    start, source = session_start(os.environ)
    environ = {SESSION_START_ENV: start, SESSION_LIMIT_ENV: os.environ.get(SESSION_LIMIT_ENV, "")}
    now = time.time()
    budget = session_budget(environ, now, args.reserve)
    session = os.environ.get("SDD_SESSION_ID") or os.environ.get("GITHUB_RUN_ID") or start
    if args.format == "hook":
        # The post_tool_use hook: never fails, prints only what the model should see.
        payload = _hook_payload()
        tool_name = payload.get("toolName") or payload.get("tool_name")
        tool_name = tool_name if isinstance(tool_name, str) else ""
        timer = _read_timer(_timer_path(session))
        message = ""
        if budget["limited"]:
            agent_id = payload.get("agentId") or payload.get("agent_id")
            state = _hook_state(environ, agent_id if isinstance(agent_id, str) else "")
            try:
                last = int(state.read_text(encoding="utf-8")) if state and state.exists() else None
            except (OSError, ValueError):
                last = None
            message = hook_message(budget, tool_name, last, executing=bool(timer))
            if message and budget["stop"] and state:
                try:
                    state.write_text(str(budget["minutes_left"]), encoding="utf-8")
                except OSError:
                    pass
        notice = _checkpoint_notice(timer, budget["stop"])
        if notice:
            message = "\n".join(filter(None, (message, notice)))
        _hook_breadcrumb(now, tool_name, source, budget,
                         "stop" if message and budget["stop"] else "note" if message else "none")
        if message:
            print(json.dumps({"additionalContext": message}))
        return 0
    if args.event or args.pending or args.duration_seconds is not None or args.outcome != "pending":
        try:
            if not args.feature_dir or not args.event:
                raise ValueError("missing execution event or feature")
            budget.update(_preflight(args, session, budget, args.execution))
        except (ImportError, OSError, KeyError, ValueError, SystemExit):
            budget.update(stop=True, publish="none", next="human", actor="human",
                          reason="execution policy or evidence unavailable")
    if args.format == "json":
        print(json.dumps(budget))
    elif "publish" in budget:
        print(" ".join(f"{key}={value}" for key, value in budget.items()))
    elif not budget["limited"]:
        print(f"no session time limit ({SESSION_START_ENV} isn't set); the session scope still applies")
    elif budget["stop"]:
        print(f"stop: {budget['minutes_left']} of {budget['minutes_total']} minutes left, under the "
              f"{budget['reserve']}-minute reserve. Pause cleanly now: merge the default branch, log the pause, "
              "push, and refresh the status block.")
    else:
        print(f"continue: {budget['minutes_left']} of {budget['minutes_total']} minutes left "
              f"(reserve {budget['reserve']})")
    return 1 if budget["stop"] else 0


def cmd_check(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    path = _ledger(args.feature_dir)
    if not path.exists():
        print(f"FAIL {feature_dir.as_posix()}: missing {LEDGER}")
        return 1
    data, _ = _read(path)
    problems = [f"invalid value {e}" for e in _validate(data)]
    if kind_of(data) == "sdd" and not (feature_dir / "spec.md").exists():
        problems.append("spec.md is missing")
    if args.require == "merge":
        problems += merge_problems(feature_dir, data)
    if problems:
        print(f"FAIL {feature_dir.as_posix()}:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"OK   {feature_dir.as_posix()} (phase: {compute_phase(feature_dir, data)})")
    return 0


def main(argv: list[str] | None = None, *, execution=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, func) -> argparse.ArgumentParser:
        p = sub.add_parser(name)
        p.add_argument("--feature-dir", required=True)
        p.set_defaults(func=func)
        return p

    init = add("init", cmd_init)
    init.add_argument("--issue")
    init.add_argument("--kind", choices=sorted(SCHEMAS), default="sdd")
    add("get", cmd_get).add_argument("key", nargs="?")
    add("set", cmd_set).add_argument("pairs", nargs="+")
    add("log", cmd_log).add_argument("message")
    add("phase", cmd_phase)
    status = add("status", cmd_status)
    status.add_argument("--format", choices=["markdown", "json"], default="markdown")
    status.set_defaults(execution=execution)
    add("check", cmd_check).add_argument("--require", choices=["any", "merge"], default="any")
    add("progress", cmd_progress).add_argument("--format", choices=["text", "json"], default="text")
    add("converge-limit", cmd_converge_limit)
    budget = sub.add_parser("budget")
    budget.add_argument("--feature-dir")
    budget.add_argument("--event", action="append", default=[])
    budget.add_argument("--pending", action="append", default=[], metavar="SHA")
    budget.add_argument("--duration-seconds", type=int)
    budget.add_argument("--outcome", choices=("pending", "failed", "unknown"), default="pending")
    budget.add_argument("--reserve", type=int, default=DEFAULT_RESERVE_MINUTES)
    budget.add_argument("--format", choices=["text", "json", "hook"], default="text")
    budget.set_defaults(func=cmd_budget, execution=execution)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

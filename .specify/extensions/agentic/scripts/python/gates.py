#!/usr/bin/env python3
"""Gate ledger helper for the agentic SDD harness (stdlib only).

Every feature directory (specs/<NNN>-<slug>/) carries a ``gates.md`` file whose
flat ``key: value`` front matter records the state of each human-gated loop.
Agents update it through this script (or by editing the front matter), and CI
calls ``check`` to enforce the process deterministically before merge.

Usage:
  gates.py init     --feature-dir DIR [--issue N]
  gates.py get      --feature-dir DIR [KEY]
  gates.py set      --feature-dir DIR KEY=VALUE [KEY=VALUE ...]
  gates.py log      --feature-dir DIR MESSAGE
  gates.py phase    --feature-dir DIR
  gates.py status   --feature-dir DIR [--format markdown|json]
  gates.py check    --feature-dir DIR [--require any|merge]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

LEDGER = "gates.md"

ALLOWED = {
    "awaiting": {"human", "agent", "none"},
    "clarify": {"pending", "in-progress", "passed"},
    "plan": {"pending", "done"},
    "tasks": {"pending", "done"},
    "analyze": {"pending", "in-progress", "passed"},
    "approval": {"pending", "approved"},
    "implement": {"pending", "in-progress", "done"},
    "converge": {"pending", "in-progress", "converged"},
}

INT_KEYS = {"clarify_rounds", "analyze_passes", "accepted_risks", "converge_passes", "review_rounds"}

DEFAULTS = {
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
    "review_rounds": "0",
    "updated": "",
}

KEY_ORDER = list(DEFAULTS.keys())

PHASE_LABELS = {
    "specify": "sdd:specify",
    "clarify": "sdd:clarify",
    "plan": "sdd:plan",
    "analyze": "sdd:analyze",
    "approval": "sdd:approval",
    "implement": "sdd:implement",
    "review": "sdd:review",
}

FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
LINE_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*$")


def _today() -> str:
    return _dt.date.today().isoformat()


def _template_path() -> Path:
    # Installed layout: .specify/extensions/agentic/scripts/python/gates.py
    return Path(__file__).resolve().parents[2] / "templates" / "gates-template.md"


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
    keys = KEY_ORDER + sorted(k for k in data if k not in KEY_ORDER)
    lines = [f"{k}: {data.get(k, DEFAULTS.get(k, ''))}".rstrip() for k in keys]
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + body, encoding="utf-8", newline="\n")


def _validate(data: dict[str, str]) -> list[str]:
    errors = []
    for key, allowed in ALLOWED.items():
        value = data.get(key, DEFAULTS[key])
        if value not in allowed:
            errors.append(f"{key}={value!r} (allowed: {', '.join(sorted(allowed))})")
    for key in INT_KEYS:
        value = data.get(key, DEFAULTS[key])
        if not value.isdigit():
            errors.append(f"{key}={value!r} must be a non-negative integer")
    return errors


def _ledger(feature_dir: str) -> Path:
    return Path(feature_dir) / LEDGER


def compute_phase(feature_dir: Path, data: dict[str, str]) -> str:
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


def merge_problems(feature_dir: Path, data: dict[str, str]) -> list[str]:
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
    if data.get("awaiting") == "human":
        problems.append("ledger says the feature is still awaiting human input")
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
    if _open_questions(feature_dir):
        problems.append("questions.md still has open questions")
    return problems


def render_status(feature_dir: Path, data: dict[str, str]) -> str:
    phase = compute_phase(feature_dir, data)
    icon = {"passed": "✅", "done": "✅", "approved": "✅", "converged": "✅",
            "in-progress": "🔄", "pending": "⏳"}
    rows = [
        ("Clarify loop", data.get("clarify"), f"{data.get('clarify_rounds')} round(s)"),
        ("Plan", data.get("plan"), ""),
        ("Tasks", data.get("tasks"), ""),
        ("Analyze loop", data.get("analyze"),
         f"{data.get('analyze_passes')} pass(es), {data.get('accepted_risks')} accepted risk(s)"),
        ("Approval to implement", data.get("approval"),
         f"@{data['approved_by'].lstrip('@')}" if data.get("approved_by") else ""),
        ("Implement", data.get("implement"), ""),
        ("Converge loop", data.get("converge"), f"{data.get('converge_passes')} pass(es)"),
    ]
    if data.get("review_rounds", "0") not in ("", "0"):
        rows.append(("Review triage", "", f"{data.get('review_rounds')} round(s); see the PR summary comments"))
    issue = data.get("issue", "none")
    out = [
        f"**Feature** `{data.get('feature') or feature_dir.name}` · "
        f"**Issue** {'#' + issue if issue.isdigit() else 'none'} · "
        f"**Phase** `{phase}` · **Waiting on** `{data.get('awaiting')}`",
        "",
        "| Gate | State | Notes |",
        "| --- | --- | --- |",
    ]
    for name, state, note in rows:
        out.append(f"| {name} | {icon.get(state or '', '•')} {state} | {note} |")
    open_q = _open_questions(feature_dir)
    if open_q:
        out += ["", f"❓ **{open_q} open question(s)** in `{feature_dir.as_posix()}/questions.md` — "
                "answer them in a PR comment that starts with `@copilot`."]
    return "\n".join(out)


def cmd_init(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    path = _ledger(args.feature_dir)
    if path.exists():
        print(f"exists: {path.as_posix()}")
        return 0
    feature_dir.mkdir(parents=True, exist_ok=True)
    template = _template_path()
    body = "\n# Gate ledger\n\n## History\n\n"
    if template.exists():
        _, body = _read(template)
    data = dict(DEFAULTS)
    data["feature"] = feature_dir.name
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
        print(data.get(args.key, DEFAULTS.get(args.key, "")))
    else:
        print(json.dumps(data, indent=2))
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    path = _ledger(args.feature_dir)
    data, body = _read(path)
    for pair in args.pairs:
        if "=" not in pair:
            raise SystemExit(f"error: expected KEY=VALUE, got {pair!r}")
        key, value = pair.split("=", 1)
        key, value = key.strip(), value.strip()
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
    phase = compute_phase(feature_dir, data)
    print(json.dumps({
        "phase": phase,
        "label": PHASE_LABELS[phase],
        "needs_input": data.get("awaiting") == "human",
    }))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    data, _ = _read(_ledger(args.feature_dir))
    if args.format == "json":
        payload = dict(data)
        payload["phase"] = compute_phase(feature_dir, data)
        payload["open_questions"] = _open_questions(feature_dir)
        print(json.dumps(payload, indent=2))
    else:
        print(render_status(feature_dir, data))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    feature_dir = Path(args.feature_dir)
    path = _ledger(args.feature_dir)
    if not path.exists():
        print(f"FAIL {feature_dir.as_posix()}: missing {LEDGER}")
        return 1
    data, _ = _read(path)
    problems = [f"invalid value {e}" for e in _validate(data)]
    if not (feature_dir / "spec.md").exists():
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


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, func) -> argparse.ArgumentParser:
        p = sub.add_parser(name)
        p.add_argument("--feature-dir", required=True)
        p.set_defaults(func=func)
        return p

    add("init", cmd_init).add_argument("--issue")
    add("get", cmd_get).add_argument("key", nargs="?")
    add("set", cmd_set).add_argument("pairs", nargs="+")
    add("log", cmd_log).add_argument("message")
    add("phase", cmd_phase)
    add("status", cmd_status).add_argument("--format", choices=["markdown", "json"], default="markdown")
    add("check", cmd_check).add_argument("--require", choices=["any", "merge"], default="any")

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

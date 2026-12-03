#!/usr/bin/env python3
"""Evaluate SDD gates for a pull request (used by .github/workflows/sdd-gates.yml).

Rules:
  * A pull request that changes behavior (any file outside the non-behavioral
    paths below) must own exactly one feature directory under specs/, unless
    it carries the ``sdd:exempt`` label. The directory must be new on the
    branch, or its ledger issue must be one the pull request closes, so an
    old, already-merged feature can't vouch for unrelated changes.
  * Each feature directory touched must have a valid gates.md. Draft pull
    requests only need a valid ledger; ready pull requests need every gate
    passed (``gates.py check --require merge``).
  * Ready pull requests (exempt ones included) need every review thread
    resolved and no review triage in progress. The SDD review triage resolves
    the threads it applies or rejects; escalated threads wait for a human.

Environment: BASE_SHA, HEAD_SHA, IS_DRAFT ("true"/"false"), EXEMPT
("true"/"false"), PR_BODY, UNRESOLVED_THREADS, ESCALATED_THREADS,
TRIAGE_RUNNING ("true"/"false"), optional GITHUB_STEP_SUMMARY and
GITHUB_OUTPUT.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional

GATES = Path(".specify/extensions/agentic/scripts/python/gates.py")
CLOSING_RE = re.compile(r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#(\d+)")

NON_BEHAVIORAL = [
    "docs/*",
    "specs/*",
    ".github/*",
    ".specify/*",
    ".vscode/*",
    "tooling/*",
    "*.md",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    "LICENSE",
]


def is_behavioral(path: str) -> bool:
    return not any(fnmatch.fnmatch(path, pattern) for pattern in NON_BEHAVIORAL)


def feature_dirs(paths: list[str]) -> list[str]:
    dirs = set()
    for path in paths:
        parts = path.split("/")
        if len(parts) > 2 and parts[0] == "specs" and Path("specs", parts[1]).is_dir():
            dirs.add(f"specs/{parts[1]}")
    return sorted(dirs)


def changed_files(base: str, head: str) -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    return [line for line in out.splitlines() if line.strip()]


def closing_issues(body: str) -> set[int]:
    return {int(n) for n in CLOSING_RE.findall(body or "")}


def existed_at(base: str) -> Callable[[str], bool]:
    def check(feature_dir: str) -> bool:
        proc = subprocess.run(["git", "cat-file", "-e", f"{base}:{feature_dir}/gates.md"],
                              capture_output=True)
        return proc.returncode == 0
    return check


def run_gates(*args: str) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(GATES), *args], capture_output=True, text=True,
                          encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def review_problems(draft: bool, unresolved: int, escalated: int, triage_running: bool) -> list[str]:
    if draft:
        return []
    problems = []
    if triage_running:
        problems.append(
            "Review triage is in progress (`sdd:review-triage` label). If no triage run is active, "
            "remove the label and add `sdd:re-triage`."
        )
    if unresolved:
        waiting = unresolved - escalated
        parts = []
        if escalated:
            parts.append(f"{escalated} escalated to a human: reply in the thread with "
                         "`triage: apply` or `triage: reject <reason>`")
        if waiting:
            parts.append(f"{waiting} not yet triaged: the SDD review triage handles them, or add `sdd:re-triage`")
        problems.append(f"{unresolved} unresolved review thread(s) ({'; '.join(parts)}).")
    return problems


def evaluate(paths: list[str], draft: bool, exempt: bool,
             closes: Optional[set[int]] = None,
             existed_before: Optional[Callable[[str], bool]] = None,
             unresolved: int = 0, escalated: int = 0, triage_running: bool = False) -> dict:
    result = {"ok": True, "messages": [], "features": [], "phase": "", "label": "",
              "needs_input": escalated > 0, "issue": "", "status_md": ""}
    behavioral = [p for p in paths if is_behavioral(p)]
    dirs = feature_dirs(paths)
    result["features"] = dirs

    for problem in review_problems(draft, unresolved, escalated, triage_running):
        result["ok"] = False
        result["messages"].append(problem)

    if exempt:
        result["messages"].append("`sdd:exempt`: spec requirements are skipped for this pull request.")
        if dirs:
            result["messages"].append("Note: the pull request is exempt but still changes " + ", ".join(dirs) + ".")
        return result

    if not dirs:
        if behavioral:
            result["ok"] = False
            shown = ", ".join(f"`{p}`" for p in behavioral[:10])
            result["messages"].append(
                f"Behavior changes without a feature spec: {shown}. Link an issue and run "
                "`/speckit-agentic-start <issue>`, or add the `sdd:exempt` label with a reason."
            )
        else:
            result["messages"].append("No behavior changes and no feature directory: nothing to gate.")
        return result

    if len(dirs) > 1:
        result["ok"] = False
        result["messages"].append(
            "One pull request must own exactly one feature directory; found " + ", ".join(dirs) + "."
        )

    require = "any" if draft else "merge"
    for d in dirs:
        code, output = run_gates("check", "--feature-dir", d, "--require", require)
        result["messages"].append(f"```text\n{output}\n```")
        if code != 0:
            result["ok"] = False
        if (Path(d) / "gates.md").exists():
            _, status_md = run_gates("status", "--feature-dir", d)
            result["status_md"] += status_md + "\n"
            code, phase_json = run_gates("phase", "--feature-dir", d)
            if code == 0:
                phase = json.loads(phase_json)
                result.update(phase=phase["phase"], label=phase["label"],
                              needs_input=result["needs_input"] or phase["needs_input"])
            code, issue = run_gates("get", "--feature-dir", d, "issue")
            if code == 0 and issue.strip().isdigit():
                result["issue"] = issue.strip()
            if behavioral and closes is not None and existed_before is not None and existed_before(d):
                owner = int(issue.strip()) if code == 0 and issue.strip().isdigit() else None
                if owner not in closes:
                    result["ok"] = False
                    result["messages"].append(
                        f"`{d}` belongs to issue #{owner if owner else '?'}, which this pull request "
                        "doesn't close, so it can't cover these behavior changes. Add "
                        f"`Closes #{owner}` if this PR continues that feature, or open a new issue "
                        "and feature for the change."
                    )
    if draft and result["ok"]:
        result["messages"].append(
            "Draft pull request: only ledger validity is enforced. Mark it ready to enforce every gate."
        )
    return result


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    base, head = os.environ["BASE_SHA"], os.environ["HEAD_SHA"]
    draft = os.environ.get("IS_DRAFT", "false").lower() == "true"
    exempt = os.environ.get("EXEMPT", "false").lower() == "true"
    closes = closing_issues(os.environ.get("PR_BODY", ""))
    result = evaluate(changed_files(base, head), draft, exempt, closes, existed_at(base),
                      unresolved=int(os.environ.get("UNRESOLVED_THREADS") or 0),
                      escalated=int(os.environ.get("ESCALATED_THREADS") or 0),
                      triage_running=os.environ.get("TRIAGE_RUNNING", "false").lower() == "true")

    summary = ["## SDD gates", "", "✅ Passed" if result["ok"] else "❌ Failed", ""]
    if result["status_md"]:
        summary += [result["status_md"], ""]
    summary += [m + "\n" for m in result["messages"]]
    text = "\n".join(summary)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"phase={result['phase']}\nlabel={result['label']}\n")
            fh.write(f"needs_input={'true' if result['needs_input'] else 'false'}\n")
            fh.write(f"issue={result['issue']}\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

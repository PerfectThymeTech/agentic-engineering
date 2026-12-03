#!/usr/bin/env python3
"""Evaluate SDD gates for a pull request (used by .github/workflows/sdd-gates.yml).

Rules:
  * A pull request that changes behavior (any file outside the non-behavioral
    paths below) must own exactly one feature directory under specs/, unless
    it carries the ``sdd:exempt`` label.
  * Each feature directory touched must have a valid gates.md. Draft pull
    requests only need a valid ledger; ready pull requests need every gate
    passed (``gates.py check --require merge``).

Environment: BASE_SHA, HEAD_SHA, IS_DRAFT ("true"/"false"), EXEMPT
("true"/"false"), optional GITHUB_STEP_SUMMARY and GITHUB_OUTPUT.
"""

from __future__ import annotations

import fnmatch
import json
import os
import subprocess
import sys
from pathlib import Path

GATES = Path(".specify/extensions/agentic/scripts/python/gates.py")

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


def run_gates(*args: str) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(GATES), *args], capture_output=True, text=True,
                          encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def evaluate(paths: list[str], draft: bool, exempt: bool) -> dict:
    result = {"ok": True, "messages": [], "features": [], "phase": "", "label": "",
              "needs_input": False, "issue": "", "status_md": ""}
    behavioral = [p for p in paths if is_behavioral(p)]
    dirs = feature_dirs(paths)
    result["features"] = dirs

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
                result.update(phase=phase["phase"], label=phase["label"], needs_input=phase["needs_input"])
            code, issue = run_gates("get", "--feature-dir", d, "issue")
            if code == 0 and issue.strip().isdigit():
                result["issue"] = issue.strip()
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
    result = evaluate(changed_files(base, head), draft, exempt)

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

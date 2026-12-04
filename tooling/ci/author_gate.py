#!/usr/bin/env python3
"""Author gate for the intake agentic workflows (SDD intake, Assess intake).

The workflows' `roles` check covers only the person who added the ready label.
Agents treat the issue text as their instructions, so this gate also checks who
wrote the issue. Only issues written by an owner, member, or collaborator (or
opened by this repository's own workflows, such as the Assessment outcome
handoff) may start an agent.

When the gate blocks an issue, it removes the ready label and asks a
maintainer to re-file the request in their own words.

Runs in the workflows' pre-activation job, before any AI. Environment:
GITHUB_EVENT_PATH, GITHUB_REPOSITORY, GITHUB_OUTPUT, GH_TOKEN, LABEL (the ready
label), optional DRY_RUN=1. Output: allowed=true|false.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
# Issues opened by this repository's own workflows with GITHUB_TOKEN, for
# example the feature issue that the Assessment outcome workflow opens from a
# human-accepted `go` verdict.
TRUSTED_AUTHORS = frozenset({"github-actions[bot]"})
MARKER = "<!-- sdd-author-gate -->"


def decide(issue: dict) -> tuple[bool, str]:
    """Whether the issue's author may start an agent, and why."""
    login = (issue.get("user") or {}).get("login") or ""
    association = str(issue.get("author_association") or "NONE").upper()
    if association in TRUSTED_ASSOCIATIONS:
        return True, f"@{login} is {association}"
    if login in TRUSTED_AUTHORS:
        return True, f"{login} is this repository's automation"
    return False, f"@{login or 'unknown'} is {association}, not an owner, member, or collaborator"


def refusal_comment(label: str, login: str) -> str:
    return (
        f"{MARKER}\n"
        f"Thanks for the request{', @' + login if login else ''}. Agents in this repository start only on issues "
        "written by an owner, member, or collaborator, because they treat the issue text as their "
        f"instructions. I removed `{label}`.\n\n"
        "**Maintainers:** to pursue this, open a new issue with the same form, describe the request in "
        "your own words, link this issue for context, and add the label there."
    )


def plan(event: dict, label: str) -> tuple[bool, str, list[list[str]]]:
    """Gate decision and the gh commands that carry it out. Pure: no I/O."""
    issue = event.get("issue") or {}
    number = issue.get("number")
    if not number:
        return False, "the event has no issue", []
    allowed, reason = decide(issue)
    if allowed:
        return True, reason, []
    n = str(number)
    login = (issue.get("user") or {}).get("login") or ""
    return False, reason, [
        ["issue", "edit", n, "--repo", "{repo}", "--remove-label", label],
        ["issue", "comment", n, "--repo", "{repo}", "--body", refusal_comment(label, login)],
    ]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        event = json.load(fh)
    repo = os.environ["GITHUB_REPOSITORY"]
    label = os.environ["LABEL"]
    dry_run = os.environ.get("DRY_RUN", "") in ("1", "true")
    allowed, reason, commands = plan(event, label)
    print(f"{'Allowed' if allowed else 'Blocked'}: {reason}.")
    for command in commands:
        args = [part.replace("{repo}", repo) for part in command]
        if dry_run:
            print("DRY RUN: gh " + " ".join(args))
        else:
            subprocess.run(["gh", *args], check=True)
    if not allowed:
        print(f"::notice title=Author gate::Removed {label}: {reason}. A maintainer can re-file the request.")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as fh:
            fh.write(f"allowed={'true' if allowed else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

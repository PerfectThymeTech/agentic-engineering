#!/usr/bin/env python3
"""Tell people when SDD work starts waiting on them (sdd-gates.yml and the intake workflows).

Commands:
  waiting --number N --label LABEL [--requester LOGIN] [--issue N] [--phase LABEL]
          [--awaiting-human] [--escalated N] [--needs-info] [--round-label LABEL]
      Post one comment that @mentions the requester and the maintainers, once
      per waiting round. LABEL is the waiting label (`sdd:needs-input`,
      `sdd:needs-info`, `assess:needs-info`); a round ends when LABEL is
      removed (or when --round-label, the intake's ready label, is added
      again), so the next round notifies again.
  ready --number N --author LOGIN [--requester LOGIN] [--issue N] [--copilot]
      Request reviews from the maintainers other than the pull request's
      author. When Copilot did the work (`--copilot`), also mention the
      requester and any maintainer who couldn't be requested (GitHub can't
      request the author), once per ready round (reset by converting the pull
      request to a draft).

Maintainers come from the SDD_MAINTAINERS variable (logins separated by
spaces or commas), or else from the people in .github/CODEOWNERS. Only
comments by github-actions[bot] that carry the marker count as earlier
notifications. Environment: GH_TOKEN, GITHUB_REPOSITORY, SDD_MAINTAINERS.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

CODEOWNERS = Path(".github/CODEOWNERS")
NOTIFIER = "github-actions[bot]"
NOT_PEOPLE = {"copilot", "copilot-swe-agent", "github-actions", "ghost"}
MAX_MENTIONS = 10
LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")

PROCESS = "docs/process.md"
ANSWERS = {
    "sdd:specify": ("the clarify questions", "@copilot Q1: B, Q2: yes",
                    f"{PROCESS}#4-clarify-loop-human"),
    "sdd:clarify": ("the clarify questions", "@copilot Q1: B, Q2: yes",
                    f"{PROCESS}#4-clarify-loop-human"),
    "sdd:plan": ("the analyze findings", "@copilot Q1: A, accept Q3: <reason>",
                 f"{PROCESS}#6-analyze-loop-and-approval-human"),
    "sdd:analyze": ("the analyze findings", "@copilot Q1: A, accept Q3: <reason>",
                    f"{PROCESS}#6-analyze-loop-and-approval-human"),
    "sdd:approval": ("the approval question", "@copilot approve",
                     f"{PROCESS}#6-analyze-loop-and-approval-human"),
}
ASSESS_ANSWER = ("the assessment's questions or verdict", "@copilot Q1: B, Q2: accept",
                 "docs/assessment.md#4-answer-questions-human-loop")


def parse_logins(text: str) -> list[str]:
    """Logins from a list separated by spaces or commas; `@` is optional, teams are skipped."""
    out = []
    for token in re.split(r"[\s,]+", text or ""):
        login = token.strip().lstrip("@")
        if login and LOGIN_RE.match(login):
            out.append(login)
    return out


def codeowners_people(text: str) -> list[str]:
    """People named in a CODEOWNERS file, in order (teams and emails are skipped)."""
    people = []
    for line in (text or "").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        for owner in line.split()[1:]:
            if owner.startswith("@") and "/" not in owner:
                people.append(owner[1:])
    return people


def is_person(login: str) -> bool:
    login = (login or "").strip()
    return bool(login) and not login.endswith("[bot]") and login.lower() not in NOT_PEOPLE


def unique_people(logins) -> list[str]:
    seen, out = set(), []
    for login in logins:
        if is_person(login) and login.lower() not in seen:
            seen.add(login.lower())
            out.append(login)
    return out


def maintainers(variable: str, codeowners: str) -> list[str]:
    return unique_people(parse_logins(variable) or codeowners_people(codeowners))


def marker(kind: str) -> str:
    return f"<!-- sdd-notify:{kind} -->"


def notified_this_round(events: list[dict], comments: list[dict], kind: str,
                        reset: Callable[[dict], bool]) -> bool:
    """Whether a notification for `kind` was posted after the latest reset event."""
    resets = [e.get("created_at") or "" for e in events if reset(e)]
    since = max(resets, default="")
    tag = marker(kind)
    return any((c.get("user") or {}).get("login") == NOTIFIER and tag in (c.get("body") or "")
               and (c.get("created_at") or "") > since for c in comments)


def label_removed(label: str, round_label: str = ""):
    """A waiting round ends when `label` is removed, or when `round_label` (the
    intake's ready label) is added again, which starts a new intake round."""
    def reset(e: dict) -> bool:
        name = (e.get("label") or {}).get("name")
        return ((e.get("event") == "unlabeled" and name == label)
                or (bool(round_label) and e.get("event") == "labeled" and name == round_label))
    return reset


def converted_to_draft(e: dict) -> bool:
    return e.get("event") == "convert_to_draft"


def waiting_reasons(phase: str, awaiting_human: bool, escalated: int, needs_info: bool,
                    docs: str = "") -> list[str]:
    """Why people are needed. `docs` is the base URL for links into the repository's docs."""
    reasons = []
    if needs_info:
        reasons.append("The intake's questions in the comment above. Edit the issue to answer them, "
                       "then add the ready label again")
    if awaiting_human:
        what, example, doc = ASSESS_ANSWER if phase.startswith("assess:") else ANSWERS.get(
            phase, ("the agent's questions", "@copilot Q1: B", PROCESS))
        reasons.append(f"{what[0].upper()}{what[1:]} in this pull request. Answer them with one comment, "
                       f"for example `{example}` ([how to answer]({docs}{doc}))")
    if escalated:
        reasons.append(f"{escalated} escalated review thread(s). Answer each in its thread with "
                       "`triage: apply`, `triage: reject <reason>`, or `triage: <instructions>`")
    return reasons


def docs_base(repo: str) -> str:
    """Absolute links: relative links in comments resolve against the comment's page."""
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    return f"{server}/{repo}/blob/HEAD/"


def mention_line(people: list[str]) -> str:
    return " ".join(f"@{p}" for p in people[:MAX_MENTIONS])


def waiting_body(people: list[str], reasons: list[str], label: str) -> str:
    lines = [f"🔔 {mention_line(people)}: this is waiting on you."]
    lines += [f"- {r}." for r in reasons]
    lines += ["", marker(f"waiting:{label}")]
    return "\n".join(lines)


def ready_body(people: list[str]) -> str:
    return "\n".join([f"🔔 {mention_line(people)}: Copilot marked this pull request ready for review.",
                      "Review it, answer any escalated threads, and select **Merge when ready** "
                      "when you're satisfied.", "", marker("ready")])


# --- GitHub I/O -------------------------------------------------------------

def gh(*args: str, input_text: str | None = None) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True,
                          encoding="utf-8", input=input_text).stdout


def gh_list(path: str) -> list[dict]:
    out = gh("api", "--paginate", "--slurp", path)
    return [item for page in json.loads(out or "[]") for item in page]


def issue_author(repo: str, number: str) -> str:
    return json.loads(gh("api", f"repos/{repo}/issues/{number}")).get("user", {}).get("login", "")


def already(repo: str, number: str, kind: str, reset) -> bool:
    events = gh_list(f"repos/{repo}/issues/{number}/events?per_page=100")
    comments = gh_list(f"repos/{repo}/issues/{number}/comments?per_page=100")
    return notified_this_round(events, comments, kind, reset)


def post(repo: str, number: str, body: str) -> None:
    gh("api", "--method", "POST", f"repos/{repo}/issues/{number}/comments", "-F", "body=@-", input_text=body)


def load_maintainers() -> list[str]:
    text = CODEOWNERS.read_text(encoding="utf-8") if CODEOWNERS.exists() else ""
    return maintainers(os.environ.get("SDD_MAINTAINERS", ""), text)


def requester_of(repo: str, args: argparse.Namespace) -> str:
    """The issue's author when --issue is given and readable, else --requester."""
    if args.issue:
        try:
            return issue_author(repo, args.issue) or args.requester
        except subprocess.CalledProcessError:
            print(f"::warning::Couldn't read issue #{args.issue}; using --requester instead.")
    return args.requester


def cmd_waiting(repo: str, args: argparse.Namespace) -> int:
    reasons = waiting_reasons(args.phase or "", args.awaiting_human, args.escalated, args.needs_info,
                              docs_base(repo))
    if not reasons:
        print("Nothing is waiting on a person.")
        return 0
    kind = f"waiting:{args.label}"
    if already(repo, args.number, kind, label_removed(args.label, args.round_label)):
        print(f"Already notified for this `{args.label}` round.")
        return 0
    people = unique_people([requester_of(repo, args), *load_maintainers()])
    if not people:
        print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
        return 0
    post(repo, args.number, waiting_body(people, reasons, args.label))
    print(f"Notified {', '.join(people)}.")
    return 0


def cmd_ready(repo: str, args: argparse.Namespace) -> int:
    team = load_maintainers()
    reviewers = [m for m in team if m.lower() != args.author.lower()]
    if reviewers:
        try:
            gh("pr", "edit", args.number, "--repo", repo, "--add-reviewer", ",".join(reviewers))
            print(f"Requested reviews from {', '.join(reviewers)}.")
        except subprocess.CalledProcessError as err:
            print(f"::warning::Couldn't request reviews from {', '.join(reviewers)}: {err.stderr.strip()}")
            reviewers = []
    if not args.copilot:
        return 0
    people = [p for p in unique_people([requester_of(repo, args), *team])
              if p.lower() not in {r.lower() for r in reviewers}]
    if not people:
        return 0
    if already(repo, args.number, "ready", converted_to_draft):
        print("Already notified for this ready round.")
        return 0
    post(repo, args.number, ready_body(people))
    print(f"Notified {', '.join(people)}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    waiting = sub.add_parser("waiting")
    waiting.add_argument("--number", required=True)
    waiting.add_argument("--label", required=True)
    waiting.add_argument("--requester", default="")
    waiting.add_argument("--issue", default="")
    waiting.add_argument("--phase", default="")
    waiting.add_argument("--awaiting-human", action="store_true")
    waiting.add_argument("--escalated", type=int, default=0)
    waiting.add_argument("--needs-info", action="store_true")
    waiting.add_argument("--round-label", default="",
                         help="adding this label (the intake's ready label) also starts a new round")
    ready = sub.add_parser("ready")
    ready.add_argument("--number", required=True)
    ready.add_argument("--author", required=True)
    ready.add_argument("--requester", default="")
    ready.add_argument("--issue", default="")
    ready.add_argument("--copilot", action="store_true")
    args = parser.parse_args(argv)
    repo = os.environ["GITHUB_REPOSITORY"]
    return cmd_waiting(repo, args) if args.command == "waiting" else cmd_ready(repo, args)


if __name__ == "__main__":
    sys.exit(main())

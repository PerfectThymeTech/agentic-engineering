#!/usr/bin/env python3
"""Tell people when SDD work starts waiting on them (sdd-gates.yml and the intake workflows).

Commands:
  waiting --number N --label LABEL [--requester LOGIN] [--issue N] [--phase LABEL]
          [--awaiting-human --round KEY] [--threads ID,ID] [--needs-info]
          [--round-label LABEL]
      Post one comment that @mentions the requester and the maintainers when
      something new waits on them: a new question round (KEY identifies it,
      for example the phase and the ledger's round counters), a newly
      escalated review thread, or an intake's request for more information.
      LABEL is the waiting label (`sdd:needs-input`, `sdd:needs-info`,
      `assess:needs-info`). Removing LABEL starts over, and so does adding
      --round-label (the intake's ready label) again.
  ready --number N [--requester LOGIN] [--issue N]
      For a pull request that isn't a draft: request reviews from the
      maintainers other than its author who haven't been asked or reviewed
      since it became ready. For Copilot's pull requests (`copilot/*`
      branches), also mention the requester and the maintainers it couldn't
      request (GitHub can't request the author), once per ready round. Runs on
      every SDD gates run, so a cancelled run never loses the notification.
      For Copilot's draft whose ledger is ready to merge (PHASE is
      `sdd:review` and `gates.py check --require merge` passes for
      LEDGER_DIR): the enabled sweep owns the handoff notice. Otherwise
      mention them once per draft round if the evaluated head is still live.
      PHASE and LEDGER_DIR come from the environment, so an older
      checked-out notify.py ignores them.
  conflict [--number N | --branch=REF]
      For open pull requests from this repository, drafts excluded, that
      conflict with their base branch (the one numbered N, those from or
      into the exact branch REF, or all when neither selector is given):
      mention the requester and the maintainers once per head
      commit, and say how to resolve it. GitHub doesn't run pull_request
      workflows on a conflicted pull request, so CI and SDD gates stay silent
      until then (sdd-conflicts.yml). Incomplete scans fail with instructions
      for running a full check manually. The workflow sets SDD_CONFLICT_DEADLINE
      before checkout to include checkout and push settling in the same budget.
  harness [--number N]
      For open, mergeable pull requests from this repository into the default
      branch, drafts excluded, whose merge commit lacks a latest change
      to a workflow that pull request events run from it (HARNESS_WORKFLOWS:
      review triage, the spec-conformance review, the triage sweep): mention
      the requester and the maintainers once per such change and ask them to
      update the branch, or, while a Copilot session works on the pull
      request, to ask Copilot to merge the default branch
      (sdd-conflicts.yml, on pushes to the default branch).
  held --number N --sha SHA [--agent-token true|false]
      After review triage pushed SHA: while it's still the head of the open
      pull request and GitHub holds pull request runs for it (approval
      required), mention the requester and the maintainers once per commit to
      approve them. The merge box counts only those runs, so a dispatched
      rerun can't replace them (sdd-review-triage.md, finish job). With
      `--agent-token false` (GH_AW_AGENT_TOKEN isn't set, so triage pushed
      with GITHUB_TOKEN) and no pull request run at all for SHA (a private
      repository starts none), ask instead for a push or a reopen, and for
      the secret.
  continue-stopped --number N --key KEY --reason TEXT
      Automatic continuation (auto_continue.py, SDD_AUTO_CONTINUE) stopped on
      the pull request: it hit its cap, the last session made no progress, or
      Copilot didn't start a session. Mention the requester and the
      maintainers once per KEY.
  diverted --number N
      After a review triage round that pushed nothing: when threat detection
      flagged triage's patch, gh-aw opens a review pull request (`[review] ...`,
      label `needs-review`) into the pull request's branch instead of pushing,
      while triage's replies still say `Applied in ...`. Mention the requester
      and the maintainers once per such open review pull request.
  denied --number N --file PATH
      After a review triage round: PATH is the agent job's scan of what the
      Copilot CLI denied because nobody can approve it in an unattended run
      (`{"commands": [...], "hosts": [...]}`): a shell command outside
      `tools.bash`, or a URL. Mention the requester and the maintainers with
      the fix, once per command or host on the pull request. Shell built-ins
      and file or text utilities (`cd`, `rm`, ...) only go to the job log:
      they aren't project checks. A refused comment fails with the request's
      method, path, HTTP status, and GitHub's reason, never its body.

Maintainers come from the SDD_MAINTAINERS variable (logins separated by
spaces or commas), or else from the people in .github/CODEOWNERS. Only
comments by github-actions[bot] that carry a marker count as earlier
notifications. Environment: GH_TOKEN, GITHUB_REPOSITORY, SDD_MAINTAINERS,
and for `ready` the optional PHASE and LEDGER_DIR.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path
from typing import Callable, NamedTuple
from urllib.parse import quote

CODEOWNERS = Path(".github/CODEOWNERS")
GATES = Path(__file__).resolve().parents[2] / ".specify/extensions/agentic/scripts/python/gates.py"
NOTIFIER = "github-actions[bot]"
COMMENT_LIMIT = 65536
# SDD gates' job has five minutes; review enrichment must leave time for the waiting post itself.
ENRICH_SECONDS = 60
REVIEW_READ_ERRORS = (subprocess.SubprocessError, OSError, ValueError, LookupError, TypeError, AttributeError)
NOT_PEOPLE = {"copilot", "copilot-swe-agent", "github-actions", "ghost"}
LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
MARKER_RE = re.compile(r"<!-- sdd-notify:(?P<kind>\S+)(?P<attrs>(?: [a-z]+=\S*)*) -->")
SAFE_VALUE_RE = re.compile(r"[^A-Za-z0-9:._|,=+-]")
CLOSES_RE = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)(?:\s*:)?\s+#(\d+)\b", re.I)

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
# The approval starts implementation. Only the comment's model picker sets its
# effort (GitHub ignores the effort an API assignment asks for); the model is
# the sdd-developer profile's (tests check that).
HINTS = {
    "sdd:approval": "On GitHub.com, choose Claude Opus 5.5 and High in the comment box's model picker "
                    "before you send it, so implementation runs at high effort",
}
# SDD_INTAKE_ASSIGN=manual: the intake asks a person to assign Copilot with the
# agent, its profile's model (tests check that), and High effort.
AGENT_MODELS = {"sdd-developer": "Claude Opus 5.5", "idea-assessor": "Claude Opus 5.5"}
ASSIGN_DOC = "docs/setup.md#intake-assignment"
ASSESS_ANSWER = ("the assessment's questions or verdict", "@copilot Q1: B, Q2: accept",
                 "docs/assessment.md#4-answer-questions-human-loop")


# --- People -------------------------------------------------------------------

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


# --- Markers and rounds -----------------------------------------------------

def clean(value: str) -> str:
    """Marker attribute values keep only safe characters; compare them the same way."""
    return SAFE_VALUE_RE.sub("", value or "")


def marker(kind: str, **attrs: str) -> str:
    extra = "".join(f" {key}={clean(value)}" for key, value in attrs.items() if clean(value))
    return f"<!-- sdd-notify:{kind}{extra} -->"


def earlier(comments: list[dict], kind: str, since: str) -> list[dict]:
    """The attributes of every `kind` marker that github-actions[bot] posted after `since`."""
    found = []
    for c in comments:
        if (c.get("user") or {}).get("login") != NOTIFIER or (c.get("created_at") or "") <= since:
            continue
        for m in MARKER_RE.finditer(c.get("body") or ""):
            if m.group("kind") == kind:
                found.append(dict(pair.split("=", 1) for pair in m.group("attrs").split()))
    return found


def latest(events: list[dict], match: Callable[[dict], bool]) -> str:
    return max((e.get("created_at") or "" for e in events if match(e)), default="")


def label_removed(label: str, round_label: str = "") -> Callable[[dict], bool]:
    """A waiting round ends when `label` is removed, or when `round_label` (the
    intake's ready label) is added again, which starts a new intake round."""
    def reset(e: dict) -> bool:
        name = (e.get("label") or {}).get("name")
        return ((e.get("event") == "unlabeled" and name == label)
                or (bool(round_label) and e.get("event") == "labeled" and name == round_label))
    return reset


def something_new(prior: list[dict], awaiting_human: bool, round_key: str, threads: list[str]) -> bool:
    """Whether anything waits that the earlier notifications of this round didn't announce."""
    if not prior:
        return True
    if awaiting_human and clean(round_key) not in {p.get("round", "") for p in prior}:
        return True
    announced = {t for p in prior for t in p.get("threads", "").split(",") if t}
    return bool({clean(t) for t in threads} - announced - {""})


def ready_since(pr: dict, events: list[dict]) -> str:
    """When the pull request last became ready: its latest ready_for_review, or its creation."""
    return latest(events, lambda e: e.get("event") == "ready_for_review") or pr.get("created_at") or ""


def handled_reviewers(events: list[dict], reviews: list[dict], since: str) -> set[str]:
    """People who were asked for a review, or reviewed, since `since`."""
    asked = {((e.get("requested_reviewer") or {}).get("login") or "").lower() for e in events
             if e.get("event") == "review_requested" and (e.get("created_at") or "") >= since}
    reviewed = {((r.get("user") or {}).get("login") or "").lower() for r in reviews
                if (r.get("submitted_at") or "") >= since}
    return (asked | reviewed) - {""}


# --- Messages ------------------------------------------------------------------

def valid_comment_id(value: object) -> bool:
    return type(value) is int and value > 0


def visible_index(index: dict) -> bool:
    """The REST timeline alone doesn't tell us whether the comment is minimized."""
    import triage_sweep as sweep

    query = """query($id: ID!) { node(id: $id) { ... on IssueComment { isMinimized updatedAt body } } }"""
    data = json.loads(gh("api", "graphql", "-f", f"query={query}", "-f", f"id={index['node_id']}",
                         timeout=sweep.remaining_read_time()))
    node = data["data"]["node"]
    return bool(node and node["isMinimized"] is False and node["updatedAt"] == index["updated_at"]
                and node["body"] == index["body"])


def grouped_guidance(repo: str, number: int, notified: list[str], threads: list[dict],
                     timeline: list[dict]) -> tuple[str, set[str], dict[str, str]]:
    """Return grouped instructions, eligible thread IDs and independently verified thread states."""
    import triage_sweep as sweep

    states = {}
    unavailable = "", set(), states
    try:
        if not notified or len({thread["id"] for thread in threads}) != len(threads):
            return unavailable
        pr, = sweep.select_prs(repo, str(number), "")
        decides = sweep.decision_checker(repo)
        # The code depends on every entry, including threads outside this notification.
        checked = sweep.with_group_history(repo, number, threads, timeline, decides)
        # Duplicate indexes prevent constructing a View. Keep lock events for inline status.
        if len(sweep.triage_decisions.index_comments(timeline)) > 1:
            timeline = [event for event in timeline if event.get("event") != "commented"]
        view = sweep.decision_view(repo, pr, checked, decides, timeline)
        states.update((thread["id"], state) for thread, _, state in view.entries.values())
        # A decision can finish between the gate count and the notice. Resolution alone isn't a decision.
        if view.complete:
            for thread in checked:
                if thread["id"] not in states and any(
                        sweep.is_triage_reply(c) and sweep.ESCALATION.match(c.get("body") or "")
                        for c in thread["comments"][1:]):
                    states[thread["id"]] = "decision recorded"
        index = view.index
        if not index:
            return unavailable
        if view.claim or sweep.has_response_attempt(view, timeline, decides):
            selected = view.choose(timeline, decides)
            if selected and sweep.original_response(timeline, selected):
                for key in selected.ids:
                    states[view.entries[key][0]["id"]] = "submitted"
            return unavailable
        if (sweep.precheck(pr) or pr["number"] != number or pr["state"] != "open"
                or pr["head"]["repo"]["full_name"] != repo
                or not view.complete or index.get("minimized")
                or not valid_comment_id(index["id"]) or not index.get("node_id")
                or any(not valid_comment_id(t["comments"][0]["databaseId"]) for t, _, _ in view.entries.values())
                or not view.issued or view.render() != index["body"]):
            return unavailable
        timestamp = "%Y-%m-%dT%H:%M:%SZ"
        if datetime.strptime(view.issued, timestamp) < datetime.strptime(index["created_at"], timestamp):
            return unavailable
        eligible = set(notified).intersection(view.entries[key][0]["id"] for key in view.selectable)
        if not eligible or not visible_index(index) or sweep.target_blocker(repo, pr):
            return unavailable
    except (sweep.PermissionUnavailable, *REVIEW_READ_ERRORS):
        # Malformed data and failed reads cannot establish a current choice.
        return unavailable

    return (f"Open [Review decisions]({view.url}#issuecomment-{index['id']}). "
            "Post one new top-level PR comment with `triage:`, one action, 1–30 distinct eligible IDs you choose "
            "and the current single-use code from the index. `apply` requests a fix; `resolve` verifies a landed fix; "
            "`reject` requires ` -- reason` after the code, shared by those IDs. "
            "Use separate inline replies for different rejection reasons.", eligible, states)


def escalation_reason(repo: str, number: int, notified: list[str], threads: list[dict],
                      timeline: list[dict] | None) -> str:
    """One waiting reason, in gate order, with links to the original review comments."""
    if timeline is None:
        guidance, eligible, states = "", set(), {}
    else:
        guidance, eligible, states = grouped_guidance(repo, number, notified, threads, timeline)
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    by_id = {}
    root_counts = Counter()
    for thread in threads:
        key = thread.get("id")
        root = (thread.get("comments") or [{}])[0]
        if valid_comment_id(root.get("databaseId")):
            root_counts[root["databaseId"]] += 1
        by_id[key] = (root, thread.get("isResolved")) if key not in by_id else ({}, False)
    if any(count > 1 for count in root_counts.values()):
        guidance, eligible = "", set()

    count = len(notified)
    lines = [f"{count} escalated review thread{'s' if count != 1 else ''}."]
    if guidance:
        lines[0] += " " + guidance
    lines.append("")
    needs_help = False
    for position, key in enumerate(notified, 1):
        root, resolved = by_id.get(key, ({}, False))
        root_id = root.get("databaseId")
        target = f"Thread {position}"
        if valid_comment_id(root_id) and root_counts[root_id] == 1:
            target = f"[E{root_id}]({server}/{repo}/pull/{number}#discussion_r{root_id})"
        login = (root.get("author") or {}).get("login")
        if not isinstance(login, str) or not LOGIN_RE.fullmatch(login.removesuffix("[bot]")):
            login = "unknown reviewer"

        state = states.get(key)
        if state == "handoff":
            action = "blocked fix · **Inline only** — reply `triage: apply` after the fix lands"
            needs_help = True
        elif state:
            status = state if state in ("resolution pending", "decision recorded") else "awaiting triage"
            action = f"{status} · **No reply needed**"
        else:
            status = "undecided" if state == "" else "check current status"
            if resolved and state == "":
                status = "resolved, still undecided"
            options = "Grouped or inline" if key in eligible else "Inline only"
            action = f"{status} · **{options}**"
            needs_help = True
        lines.append(f"  - {target} · {login} · {action}")
    if needs_help:
        lines += ["", "  For undecided threads or a different decision on a blocked fix, reply inline with "
                  "`triage: apply`, `triage: reject <reason>` or `triage: <instructions>`. "
                  "Ask `triage: explain <question>` for detail without deciding"]
    return "\n".join(lines)


def waiting_reasons(phase: str, awaiting_human: bool, escalated: int, needs_info: bool,
                    docs: str = "", assign: str = "") -> list[str]:
    """Why people are needed. `docs` is the base URL for links into the repository's docs. `assign` is the
    custom agent a person should assign Copilot with (the intake found the issue ready but doesn't assign)."""
    reasons = []
    if assign:
        reasons.append(f"Ready: assign Copilot from the issue (**Assign** → **Copilot**) with the `{assign}` agent, "
                       f"{AGENT_MODELS.get(assign, 'its profile model')}, and High ([how]({docs}{ASSIGN_DOC}))")
    if needs_info:
        reasons.append("The intake's questions in the comment above. Edit the issue to answer them, "
                       "then add the ready label again")
    if awaiting_human:
        what, example, doc = ASSESS_ANSWER if phase.startswith("assess:") else ANSWERS.get(
            phase, ("the agent's questions", "@copilot Q1: B", PROCESS))
        if phase in ("sdd:specify", "sdd:clarify", "sdd:plan", "sdd:analyze"):
            reasons.append(f"{what[0].upper()}{what[1:]} in this pull request. Copy the presentation ID and "
                           f"reply example from the PR status block ([how to answer]({docs}{doc}))")
        else:
            reasons.append(f"{what[0].upper()}{what[1:]} in this pull request. Answer them with one comment, "
                           f"for example `{example}` ([how to answer]({docs}{doc}))")
        if phase in HINTS:
            reasons.append(HINTS[phase])
    if escalated:
        reasons.append(f"{escalated} escalated review thread(s). Open the PR's escalated conversations. "
                       "For an undecided thread, reply inline with "
                       "`triage: apply`, `triage: reject <reason>`, or `triage: <instructions>` "
                       "(`triage: explain <question>` for more detail first)")
    return reasons


def docs_base(repo: str) -> str:
    """Absolute links: relative links in comments resolve against the comment's page."""
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    return f"{server}/{repo}/blob/HEAD/"


def mention_line(people: list[str]) -> str:
    return " ".join(f"@{p}" for p in people)


def waiting_body(people: list[str], reasons: list[str], label: str, round_key: str = "",
                 threads: list[str] = (), notice: str = "") -> str:
    lines = [f"🔔 {mention_line(people)}: this is waiting on you."]
    lines += [f"- {r}." for r in reasons]
    if notice:
        lines += ["", notice]
    lines += ["", marker(f"waiting:{label}", round=round_key, threads=",".join(threads))]
    return "\n".join(lines)


def ready_body(people: list[str]) -> str:
    return "\n".join([f"🔔 {mention_line(people)}: Copilot marked this pull request ready for review.",
                      "Review it, answer any escalated threads, and select **Merge when ready** "
                      "when you're satisfied.", "", marker("ready")])


def done_body(people: list[str]) -> str:
    return "\n".join([f"🔔 {mention_line(people)}: Copilot finished, and every gate in the ledger passed.",
                      "Select **Ready for review** (one tap in GitHub Mobile) to start Copilot code review "
                      "and the spec-conformance review.", "", marker("done")])


class StartRow(NamedTuple):
    state: str
    links: tuple[str, ...]


class Handoff(NamedTuple):
    head: str
    round_id: str
    kind: str
    actual: str = "draft"
    ready_event: int | None = None
    starts: tuple[StartRow, ...] = ()
    scripts: tuple[str, ...] = ()


START_GUIDANCE = (
    ("Code review", "Request Copilot review if none is active."),
    ("Spec review", "Check workflow policy and apply `sdd:re-review` if idle."),
    ("Full validation", "Inspect the reserved CI run and jobs or refresh SDD gates. Reconcile manually; do not resend."),
)
START_LINK = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/(?:actions/runs/[1-9]\d*/job/[1-9]\d*"
                        r"|pull/[1-9]\d*#pullrequestreview-[1-9]\d*)")


def start_details(item: Handoff) -> str:
    if not item.starts and item.ready_event is None:
        return ""
    if item.kind != "ready" or not valid_comment_id(item.ready_event) or len(item.starts) != 3:
        raise ValueError("Invalid ready event")
    lines = [f"<!-- sdd-starts:{item.ready_event} -->"]
    for (label, recovery), row in zip(START_GUIDANCE, item.starts):
        if (row.state not in ("pending", "started", "missing", "suppressed")
                or (row.state == "started") != bool(row.links)
                or any(not START_LINK.fullmatch(url) for url in row.links)):
            raise ValueError("Invalid start evidence")
        names = ("Harness", "Dependencies", "Project", "Gates") if label == "Full validation" else ("Evidence",)
        if row.links and len(row.links) != len(names):
            raise ValueError("Incomplete start evidence")
        detail = " · ".join(f"[{name}]({url})" for name, url in zip(names, row.links))
        if row.state in ("missing", "suppressed"):
            detail = "Maintainer: " + recovery
        lines.append(f"- **{label}**: {row.state}" + (f" — {detail}" if detail else ""))
    return "\n" + "\n".join(lines)


MANUAL_REASONS = {
    "fork": "The branch belongs to a fork.",
    "branch": "This branch is outside automatic readiness policy.",
    "author": "The author is not eligible for automatic readiness.",
    "policy": "Repository policy requires a manual handoff.",
    "denied": "GitHub denied the automatic ready change.",
    "access": "The writer's existing permissions could not be verified.",
    "session": "Copilot involvement could not be verified.",
    "evidence": "The mandatory checks or workflow sources need manual verification.",
    "scripts": "Gate scripts differ from the trusted default branch.",
    "status": "The status block is missing or ambiguous.",
    "issue": "The closing issue isn't an eligible SDD request type. Give it the `sdd:feature` or `bug` label "
             "without `assess:idea` so the next sweep rechecks.",
}
HANDOFF_GUIDANCE = {
    "hold": ("Held", "Maintainer: leave the draft in place until the `sdd:hold-ready` hold is released."),
    "return": ("Held", "Maintainer: keep this PR on hold. It was returned to draft; only a person can release it."),
    "checks": ("Waiting for evidence", "Author: restore successful mandatory checks on this revision."),
    "approval": ("Waiting for evidence", "Author: confirm approval, completed tasks and convergence."),
    "activity": ("Waiting for evidence", "Agent: recheck after author activity and the cloud session finish."),
    "record": ("Manual action required", "Maintainer: reconcile missing or conflicting tracking history. "
               "Do not recreate the record."),
    "uncertain": ("Manual action required", "Maintainer: verify the ready change in the PR timeline. "
                  "The result is uncertain; do not repeat the operation."),
    "disputed": ("Manual action required", "Maintainer: inspect the PR timeline for a racing change. "
                 "Do not retry or dispatch validation."),
    "ready": ("Ready", "Reviewers: check independent review and validation starts. Readiness is not approval."),
}


GATE_DIRECTORIES = ("tooling/ci", ".specify/extensions/agentic/scripts/python")
SCRIPT_PREFIX = "**Changed gate scripts:** "
SCRIPT_LIMIT = 5
SCRIPT_OVERFLOW = "…"


def valid_script_path(path: str) -> bool:
    if path in (root + "/" for root in GATE_DIRECTORIES):
        return True
    return (len(path) <= 160 and any(path.startswith(root + "/") for root in GATE_DIRECTORIES)
            and all(part not in (".", "..") and re.fullmatch(r"[A-Za-z0-9_.-]+", part)
                    for part in path.split("/")))


def script_details(scripts: tuple[str, ...]) -> str:
    overflow = scripts[-1:] == (SCRIPT_OVERFLOW,)
    names = scripts[:-1] if overflow else scripts
    if (not 1 <= len(names) <= SCRIPT_LIMIT or overflow and len(names) != SCRIPT_LIMIT
            or tuple(sorted(set(names))) != names or not all(map(valid_script_path, names))):
        raise ValueError("Invalid gate script detail")
    suffix = " " + SCRIPT_OVERFLOW if overflow else ""
    return "\n\n" + SCRIPT_PREFIX + ", ".join(f"`{name}`" for name in names) + suffix


def handoff_body(item: Handoff) -> str:
    """Only fixed guidance and validated identities enter a notice or the compact status."""
    if (not re.fullmatch(r"[0-9a-f]{40}", item.head)
            or not re.fullmatch(r"created:[\w=-]+:[\dT:.+Z-]+|returned:[1-9]\d*", item.round_id)
            or item.actual not in ("draft", "ready", "unknown", "closed")):
        raise ValueError("Invalid handoff identity")
    if item.kind in MANUAL_REASONS:
        state = "Manual action required"
        action = ("Maintainer: verify all prerequisites are met and no holds remain, then select **Ready for review**. "
                  + MANUAL_REASONS[item.kind])
    elif item.kind in HANDOFF_GUIDANCE:
        state, action = HANDOFF_GUIDANCE[item.kind]
    else:
        raise ValueError("Unknown handoff reason")
    if item.kind in ("disputed", "uncertain", "record"):
        action += f" GitHub shows **{item.actual}**." if item.actual != "unknown" else "GitHub state is unknown."
    elif item.actual != ("ready" if item.kind == "ready" else "draft"):
        raise ValueError("Handoff disagrees with the PR state")
    if any(row.state in ("missing", "suppressed") for row in item.starts):
        action = "Maintainer: check the missing starts below before requesting any work."
    if bool(item.scripts) != (item.kind == "scripts"):
        raise ValueError("Gate script detail disagrees with handoff")
    detail = script_details(item.scripts) if item.scripts else ""
    return (f"**{state}** · `{item.head[:12]}` · {action}{start_details(item)}{detail}\n"
            f"<!-- sdd-readiness-observation {item.head} {item.round_id} {item.kind} {item.actual} -->")


def saved_handoff(text: str, head: str, round_id: str, draft: bool) -> Handoff | None:
    """Reconstruct only a canonical current observation, never replay arbitrary comment text."""
    if type(draft) is not bool:
        return None
    match = re.search(r"<!-- sdd-readiness-observation \S+ \S+ ([a-z]+) [a-z]+ -->\Z", text)
    if match:
        item = Handoff(head, round_id, match[1], "draft" if draft else "ready")
        if item.kind == "scripts":
            detail = text.partition("\n\n" + SCRIPT_PREFIX)[2].partition("\n")[0]
            names = tuple(re.findall(r"`([^`]+)`", detail))
            if detail.endswith(" " + SCRIPT_OVERFLOW):
                names += (SCRIPT_OVERFLOW,)
            item = item._replace(scripts=names)
        event = re.search(r"<!-- sdd-starts:([1-9]\d*) -->", text)
        if event:
            rows = re.findall(r"(?m)^- \*\*[^*\n]+\*\*: (\w+)(.*)$", text)
            item = item._replace(ready_event=int(event[1]),
                                 starts=tuple(StartRow(state, tuple(START_LINK.findall(detail)))
                                              for state, detail in rows))
        try:
            if handoff_body(item) == text:
                return item
        except ValueError:
            return None
    return None


def conflict_body(people: list[str], base: str, head_ref: str, head_sha: str) -> str:
    lines = [f"🔔 {mention_line(people)}: this pull request conflicts with `{base}`, so GitHub doesn't "
             "run its checks (CI and SDD gates) until the conflict is resolved."]
    if head_ref.startswith("copilot/"):
        lines += [f"Ask Copilot with one comment: `@copilot merge {base} into this branch and resolve the "
                  "conflicts`. If Copilot is waiting on your answers, add that request to the same comment."]
    else:
        lines += [f"Merge `{base}` into the branch and resolve the conflicts, or select **Resolve conflicts** "
                  "on the pull request."]
    return "\n".join([*lines, "", marker("conflict", head=head_sha)])


def closing_issue(body: str) -> str:
    """The first issue the PR body closes (`Closes #N` or `Closes: #N`), or ''."""
    match = CLOSES_RE.search(body or "")
    return match.group(1) if match else ""


# --- GitHub I/O -------------------------------------------------------------

def gh(*args: str, input_text: str | None = None, timeout: float | None = None) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True,
                          encoding="utf-8", input=input_text, timeout=timeout).stdout


def gh_json(path: str, *, timeout: float | None = None) -> dict:
    return json.loads(gh("api", path, timeout=timeout))


def gh_list(path: str) -> list[dict]:
    out = gh("api", "--paginate", "--slurp", path)
    return [item for page in json.loads(out or "[]") for item in page]


def post(repo: str, number: str, body: str, *, timeout: float | None = None) -> str:
    # --include keeps the response's status and headers for api_failure().
    return gh("api", "--method", "POST", f"repos/{repo}/issues/{number}/comments", "-F", "body=@-", "--include",
              input_text=body, timeout=timeout)


TOKEN_RE = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})|(?i:bearer|token)\s+[A-Za-z0-9_.-]{20,}")
# Response headers worth naming: which token permissions the endpoint accepts, and the ID for GitHub support.
FAILURE_HEADERS = ("x-accepted-github-permissions", "x-github-request-id")


def one_line(text: str, limit: int = 200) -> str:
    """Single-line, printable, length-limited text with token-like strings removed, safe in an annotation."""
    text = TOKEN_RE.sub("[redacted]", " ".join(str(text or "").split()))
    text = "".join(c for c in text if c.isprintable()).replace("%", "%25")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def api_failure(err: subprocess.CalledProcessError) -> str:
    """Why a `gh api ... --include` call failed: method, path, HTTP status, GitHub's message, the token
    permissions the endpoint accepts, and the request ID. Never the request body or the full response."""
    cmd = [str(a) for a in (err.cmd or [])]
    method = cmd[cmd.index("--method") + 1] if "--method" in cmd[:-1] else "GET"
    path = next((a for a in cmd[2:] if "/" in a and "=" not in a and not a.startswith("-")), "")
    out, stderr = (err.output or "").replace("\r\n", "\n"), (err.stderr or "").strip()
    status = re.match(r"HTTP/\S+ (\d{3})", out) or re.search(r"\(HTTP (\d{3})\)", stderr)
    head, _, rest = out.partition("\n\n") if out.startswith("HTTP/") else ("", "", out)
    headers = {}
    for line in head.splitlines()[1:]:
        name, sep, value = line.partition(":")
        if sep and name.strip().lower() in FAILURE_HEADERS:
            headers[name.strip().lower()] = value.strip()
    try:
        reply = json.loads(rest) if rest.strip() else {}
    except ValueError:
        reply = {}
    reply = reply if isinstance(reply, dict) else {}
    message = reply.get("message") or ""
    if not message and stderr:
        last = stderr.splitlines()[-1]
        found = re.fullmatch(r"gh: (.*?)(?: \(HTTP \d{3}\))?", last)
        message = found.group(1) if found else last
    text = f"{method} {path or '(no path)'} failed"
    text += f": HTTP {status.group(1)}" if status else f" (exit {err.returncode})"
    if message:
        text += f" {one_line(message)}"
    if headers.get("x-accepted-github-permissions"):
        text += f". The endpoint accepts these token permissions: {one_line(headers['x-accepted-github-permissions'])}"
    if reply.get("documentation_url"):
        text += f". Docs: {one_line(reply['documentation_url'])}"
    if headers.get("x-github-request-id"):
        text += f". Request ID: {one_line(headers['x-github-request-id'], 64)}"
    return text + "."


def load_maintainers() -> list[str]:
    text = CODEOWNERS.read_text(encoding="utf-8") if CODEOWNERS.exists() else ""
    return maintainers(os.environ.get("SDD_MAINTAINERS", ""), text)


def requester_of(repo: str, args: argparse.Namespace | ConflictState, *, timeout: float | None = None) -> str:
    """The issue's author when --issue is given and readable, else --requester."""
    if args.issue:
        try:
            issue = gh_json(f"repos/{repo}/issues/{args.issue}", timeout=timeout)
            login = issue.get("user", {}).get("login")
            if isinstance(login, str) and login.strip():
                return login
        except (subprocess.CalledProcessError, ValueError, AttributeError):
            print(f"::warning::Couldn't read issue #{args.issue}; using --requester instead.")
    return args.requester


# --- Commands -----------------------------------------------------------------

def approval_question(verifier, directory: Path, repo: str, number: str, head: str):
    """Resolve a display link only. This is not an approval or a retention decision.

    `verifier` is the staged approval module, passed in only by isolated fixtures. The mandatory route
    never imports or probes it, so installing it can't change live notifications or status blocks."""
    if verifier is None:
        return None
    try:
        return verifier.pending_request(verifier.feature_id(directory), repo, int(number), head)
    except (KeyError, ValueError):
        print("Could not verify the pending approval question.", file=sys.stderr)
        return None


def cmd_waiting(repo: str, args: argparse.Namespace, verifier=None) -> int:
    threads = [t for t in (args.threads or "").split(",") if t]
    escalated = len(threads) or args.escalated
    if not (args.awaiting_human or escalated or args.needs_info or args.assign):
        print("Nothing is waiting on a person.")
        return 0
    events = gh_list(f"repos/{repo}/issues/{args.number}/events?per_page=100")
    comments = gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100")
    since = latest(events, label_removed(args.label, args.round_label))
    prior = earlier(comments, f"waiting:{args.label}", since)
    awaiting = args.awaiting_human
    # Without the injected staged verifier (the mandatory route), approval waits notify as before.
    approval_due = verifier is not None and awaiting and args.phase == "sdd:approval"
    round_key = args.round
    request = None
    if approval_due:
        head = os.environ.get("HEAD_SHA", "")
        request = approval_question(verifier, Path(os.environ.get("LEDGER_DIR", "")), repo, args.number, head)
        if request:
            matching = [c for c in comments if (c.get("user") or {}).get("login") == NOTIFIER
                        and request.notice() in (c.get("body") or "")]
            if any(verifier.intact_notice(c, request) for c in matching):
                request = None
                awaiting = False
                if not (escalated or args.needs_info or args.assign):
                    return 0
            elif matching or any(item.get("round") == request.question for item in prior):
                print("::warning::Approval notice is invalid or edited. Use the full question revision.")
                # An invalid notice's marker cannot suppress the corrective notification.
                prior = [item for item in prior if item.get("round") != request.question]
    reasons = waiting_reasons(args.phase or "", awaiting, escalated, args.needs_info,
                              docs_base(repo), args.assign)
    if approval_due and awaiting:
        if request:
            round_key = request.question
            base = f"https://github.com/{repo}"
            reasons[0] = (f"Review [the question]({base}/blob/{request.question}/{request.feature}/questions.md) "
                          f"and [the design]({base}/tree/{request.design}/{request.feature}). "
                          f"To approve, comment `@copilot approve {request.question}`")
        else:
            reasons[0] = "Ask the author to publish a verifiable approval question before answering"
    if not something_new(prior, awaiting, round_key, threads):
        print(f"Already notified for this `{args.label}` round.")
        return 0
    people = unique_people([requester_of(repo, args), *load_maintainers()])
    if not people:
        print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
        return 0
    notice = request.notice() if request else ""
    body = waiting_body(people, reasons, args.label, round_key, threads, notice)
    if threads:
        import triage_sweep as sweep

        # Only the last reason (escalations) is optional to enrich. Never retry or delay a due post:
        # one deadline bounds every enrichment read, and an expired read falls back to inline guidance.
        try:
            number = int(args.number)
            with sweep.read_deadline(ENRICH_SECONDS):
                reviews = sweep.fetch_threads(repo, number)
                try:
                    timeline = sweep.fetch_timeline(repo, number)
                except REVIEW_READ_ERRORS:
                    timeline = None  # Keep verified links and authors without guessing decision state.
                reason = escalation_reason(repo, number, threads, reviews, timeline)
            enriched = waiting_body(people, [*reasons[:-1], reason], args.label, round_key, threads, notice)
            if len(enriched.encode()) <= COMMENT_LIMIT:
                body = enriched
        except REVIEW_READ_ERRORS:
            print("::warning::Review details unavailable; sending inline guidance.")
    if approval_due and awaiting:
        pr = gh_json(f"repos/{repo}/pulls/{args.number}")
        if (not head or pr["head"]["sha"] != head or pr["head"]["repo"]["full_name"] != repo
                or str(pr["number"]) != args.number or (request and
                    str(request.issue) != closing_issue(pr["body"]))):
            print("::warning::Stale approval request; skipping notification.")
            return 0
    post(repo, args.number, body)
    print(f"Notified {', '.join(people)}.")
    return 0


def _suppress_reminder(pr: dict, events: list[dict]) -> bool:
    """A temporary label affects this reminder, not the independent return and tracking history."""
    held = False
    for event in events:
        if event.get("event") in ("convert_to_draft", "converted_to_draft"):
            return True
        name = (event.get("label") or {}).get("name", "").casefold()
        if name == "sdd:ready-tracked":
            return True
        if name == "sdd:hold-ready":
            held = event.get("event") != "unlabeled"
    if "labels" not in pr:
        return held
    return any(label["name"].casefold() in ("sdd:hold-ready", "sdd:ready-tracked") for label in pr["labels"])


def cmd_done(repo: str, args: argparse.Namespace, pr: dict) -> int:
    """Manual fallback when the serialized sweep isn't running."""
    events_path = f"repos/{repo}/issues/{args.number}/events?per_page=100"
    events = gh_list(events_path)
    # Older callers don't pass the switch. Keep their original draft-round behavior.
    disabled = "AGENTIC_WORKFLOWS" in os.environ
    if disabled and _suppress_reminder(pr, events):
        print("Check the existing readiness record and holds. Do not repeat a handoff.")
        return 0
    since = latest(events, lambda e: e.get("event") == "convert_to_draft") or pr.get("created_at") or ""
    if earlier(gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100"), "done", since):
        print("Already asked to mark this draft ready.")
        return 0
    args.requester = args.requester or (pr.get("user") or {}).get("login", "")
    people = unique_people([requester_of(repo, args), *load_maintainers()])
    if people:
        head_sha = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"],
                                           text=True, encoding="utf-8").strip()
        if disabled:
            events = gh_list(events_path)
        live_pr = gh_json(f"repos/{repo}/pulls/{args.number}")
        if (live_pr.get("head") or {}).get("sha") != head_sha:
            print(f"Skipping draft-ready notice for #{args.number}: the pull request head changed.")
            return 0
        if live_pr.get("state") != "open" or not live_pr.get("draft"):
            print(f"Skipping draft-ready notice for #{args.number}: it is no longer an open draft.")
            return 0
        body = done_body(people)
        if disabled:
            if _suppress_reminder(live_pr, events):
                print("Check the existing readiness record and holds. Do not repeat a handoff.")
                return 0
            body = (f"🔔 {mention_line(people)}: **Manual action required** · `{head_sha[:12]}` · "
                    "Automation is disabled. Maintainer: verify prerequisites and holds, then select "
                    f"**Ready for review**.\n\n{marker('done')}")
        post(repo, args.number, body)
        print(f"Asked {', '.join(people)} to mark the draft ready.")
    return 0


def merge_ready(ledger_dir: str) -> bool:
    """Whether the ledger passes the merge check: every gate, every task, no open question."""
    if not ledger_dir:
        return False
    import sdd_gates

    with sdd_gates.ledger_script(GATES) as script:
        proc = subprocess.run([sys.executable, "-I", str(script), "check", "--feature-dir", ledger_dir,
                               "--require", "merge"], capture_output=True, text=True, encoding="utf-8")
    return proc.returncode == 0


def cmd_ready(repo: str, args: argparse.Namespace) -> int:
    pr = gh_json(f"repos/{repo}/pulls/{args.number}")
    copilot = ((pr.get("head") or {}).get("ref") or "").startswith("copilot/")
    cloud = (copilot and os.environ.get("PHASE") == "sdd:review"
             and os.environ.get("LEDGER_DIR", "").startswith("specs/"))
    sweep = cloud and os.environ.get("AGENTIC_WORKFLOWS") == "on"
    if (pr.get("state") == "open" and pr.get("draft") and copilot
            and os.environ.get("PHASE") == "sdd:review" and merge_ready(os.environ.get("LEDGER_DIR", ""))):
        if sweep:
            print("Cloud readiness and its notice are reconciled after this check by the triage sweep.")
            return 0
        return cmd_done(repo, args, pr)
    if pr.get("draft") or pr.get("state") != "open":
        print("The pull request isn't open and ready.")
        return 0
    author = (pr.get("user") or {}).get("login", "")
    events = gh_list(f"repos/{repo}/issues/{args.number}/events?per_page=100")
    since = ready_since(pr, events)
    team = load_maintainers()
    handled = handled_reviewers(events, gh_list(f"repos/{repo}/pulls/{args.number}/reviews?per_page=100"), since)
    reviewers = [m for m in team if m.lower() != author.lower() and m.lower() not in handled]
    if reviewers:
        try:
            gh("pr", "edit", args.number, "--repo", repo, "--add-reviewer", ",".join(reviewers))
            print(f"Requested reviews from {', '.join(reviewers)}.")
            handled |= {r.lower() for r in reviewers}
        except subprocess.CalledProcessError as err:
            print(f"::warning::Couldn't request reviews from {', '.join(reviewers)}: {err.stderr.strip()}")
    if not copilot or sweep:
        return 0
    if earlier(gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100"), "ready", since):
        print("Already notified for this ready round.")
        return 0
    args.requester = args.requester or author
    people = [p for p in unique_people([requester_of(repo, args), *team]) if p.lower() not in handled]
    if people:
        post(repo, args.number, ready_body(people))
        print(f"Notified {', '.join(people)}.")
    return 0


def known_mergeability(repo: str, number: str, tries: int = 6, wait: float = 5.0) -> dict:
    """The pull request once GitHub knows whether it merges cleanly: it computes
    that in the background after a push, and reports `mergeable: null` until then."""
    pr = gh_json(f"repos/{repo}/pulls/{number}")
    for _ in range(tries - 1):
        if pr.get("mergeable") is not None or pr.get("state") != "open":
            break
        time.sleep(wait)
        pr = gh_json(f"repos/{repo}/pulls/{number}")
    return pr


REPO_NAME = re.compile(r"[\w-]+/(?!\.{1,2}$)[\w.-]+", re.ASCII)


def valid_branch_ref(ref: object) -> bool:
    """Validate the short name as data under refs/heads/, not a revision expression."""
    return (isinstance(ref, str) and bool(ref) and not ref.endswith(".")
            and ".." not in ref and "@{" not in ref
            and not re.search(r"[\x00-\x20\x7f\ud800-\udfff~^:?*\[\\]", ref)
            and all(part and not part.startswith(".") and not part.endswith(".lock") for part in ref.split("/")))


def conflict_eligible(repo: str, pr: dict, branch: str | None) -> bool | None:
    """Only explicit exclusions can skip a PR without a fresh read."""
    if pr.get("state") == "closed" or pr.get("draft") is True:
        return False
    head = pr.get("head")
    source = head.get("repo") if isinstance(head, dict) else None
    name = source.get("full_name") if isinstance(source, dict) else None
    if not isinstance(name, str) or not REPO_NAME.fullmatch(name):
        return None
    if name.lower() != repo.lower():
        return False
    if branch is not None:
        base = pr.get("base")
        head_ref = head.get("ref")
        base_ref = base.get("ref") if isinstance(base, dict) else None
        if not valid_branch_ref(head_ref) or not valid_branch_ref(base_ref):
            return None
        if branch not in (head_ref, base_ref):
            return False
    if pr.get("state") == "open" and pr.get("draft") is False:
        return True
    return None


def readable_comment(comment: dict) -> bool:
    user = comment.get("user")
    login = user.get("login") if isinstance(user, dict) else None
    return (isinstance(login, str) and bool(login.strip())
            and isinstance(comment.get("created_at"), str) and bool(comment["created_at"].strip())
            and isinstance(comment.get("body"), str))


class ConflictState(NamedTuple):
    head_ref: str
    head_sha: str
    base_ref: str
    base_sha: str
    issue: str
    requester: str


class ConflictScan:
    """One budget for discovery, shared polling rounds and publication."""

    def __init__(self, repo: str, branch: str | None = None):
        self.repo = repo
        self.branch = branch
        self.deadline = time.monotonic() + 480
        self.failed = False
        self.team = None
        self.pending: dict[str, int] = {}  # PR number → publication preparations

    def remaining(self) -> float:
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired("gh", 0)
        return left

    def incomplete(self, stage: str, number: str = "") -> None:
        self.failed = True
        target = f" for #{number}" if number else ""
        print(f"::warning::Incomplete conflict scan: {stage}{target}.")

    def pages(self, path: str) -> tuple[list[dict], bool]:
        """Keep usable discovery rows, but never trust a partial notice history."""
        complete = True
        try:
            raw = gh("api", "--paginate", "--slurp", path, timeout=self.remaining())
        except subprocess.CalledProcessError as err:
            raw, complete = err.stdout or "", False
        pages = json.loads(raw)
        if not isinstance(pages, list) or not pages:
            return [], False
        rows = []
        for page in pages:
            if not isinstance(page, list):
                complete = False
                continue
            for row in page:
                if isinstance(row, dict):
                    rows.append(row)
                else:
                    complete = False
        return rows, complete

    def discover(self, path: str, stage: str = "discovery") -> None:
        for _ in range(2):
            try:
                rows, complete = self.pages(path)
            except (OSError, ValueError):
                continue
            for pr in rows:
                number = pr.get("number")
                if type(number) is not int or number <= 0:
                    complete = False
                elif conflict_eligible(self.repo, pr, self.branch) is not False:
                    self.pending[str(number)] = 0
            if complete:
                return
        self.incomplete(stage)

    def current(self, number: str) -> ConflictState | None:
        """None means definitively excluded or clean. Inconclusive reads must not resolve a poll."""
        pr = gh_json(f"repos/{self.repo}/pulls/{number}", timeout=self.remaining())
        if not isinstance(pr, dict) or type(pr.get("number")) is not int or str(pr["number"]) != number:
            raise ValueError
        eligible = conflict_eligible(self.repo, pr, self.branch)
        if eligible is False:
            return None
        if eligible is None:
            raise ValueError
        state = pr.get("mergeable_state")
        if pr.get("mergeable") is True and state in ("clean", "blocked", "behind", "unstable", "has_hooks"):
            return None
        if pr.get("mergeable") is not False or state != "dirty":
            raise ValueError
        head, base = pr["head"], pr.get("base")
        for revision in (head, base):
            if (not isinstance(revision, dict) or not valid_branch_ref(revision.get("ref"))
                    or not isinstance(revision.get("sha"), str) or not re.fullmatch(r"[0-9a-f]{40}", revision["sha"])):
                raise ValueError
        author = (pr.get("user") or {}).get("login", "")
        if not isinstance(author, str) or not author.strip() or "body" not in pr:
            raise ValueError
        if pr["body"] is not None and not isinstance(pr["body"], str):
            raise ValueError
        return ConflictState(head["ref"], head["sha"], base["ref"], base["sha"],
                             closing_issue(pr["body"] or ""), author)

    def poll(self, number: str) -> bool:
        """Retry unresolved reads and changed preparations, never an attempted write."""
        try:
            conflict = self.current(number)
        except (subprocess.CalledProcessError, OSError, ValueError, TypeError, AttributeError):
            return False
        if conflict is None:
            return True
        self.pending[number] += 1
        stage = "notice history"
        try:
            comments, complete = self.pages(f"repos/{self.repo}/issues/{number}/comments?per_page=100")
            if not complete or not all(map(readable_comment, comments)):
                raise ValueError
            if any(p.get("head") == conflict.head_sha for p in earlier(comments, "conflict", "")):
                print(f"#{number}: already notified about this conflict.")
                return True
            stage = "recipients"
            if self.team is None:
                self.team = load_maintainers()
            people = unique_people([requester_of(self.repo, conflict, timeout=self.remaining()), *self.team])
            if not people:
                raise ValueError
            body = conflict_body(people, conflict.base_ref, conflict.head_ref, conflict.head_sha)
        except (subprocess.CalledProcessError, OSError, ValueError, TypeError, AttributeError):
            self.incomplete(stage, number)
            return True

        try:
            latest = self.current(number)
            if latest is None:
                return True
            if latest != conflict:
                raise ValueError
        except (subprocess.CalledProcessError, OSError, ValueError, TypeError, AttributeError):
            if self.pending[number] < 2:
                return False
            self.incomplete("final validation", number)
            return True

        try:
            reply = post(self.repo, number, body, timeout=self.remaining())
            headers, _, response = reply.replace("\r\n", "\n").partition("\n\n")
            if not re.match(r"HTTP/\S+ 201\b", headers) or not valid_comment_id(json.loads(response).get("id")):
                raise ValueError
            print(f"#{number}: posted conflict notice.")
        except (subprocess.CalledProcessError, OSError, ValueError, TypeError, AttributeError):
            self.incomplete("publication", number)
        return True

    def run(self, number: str | None) -> int:
        try:
            if "SDD_CONFLICT_DEADLINE" in os.environ:
                try:
                    cutoff = float(os.environ["SDD_CONFLICT_DEADLINE"])
                except ValueError:
                    cutoff = 0
                if not 0 < cutoff <= self.deadline:
                    raise subprocess.TimeoutExpired("invalid conflict deadline", 0)
                self.deadline = cutoff
                # GitHub recomputes mergeability in the background after a push.
                if os.environ.get("GITHUB_EVENT_NAME") == "push":
                    if self.remaining() <= 15:
                        raise subprocess.TimeoutExpired("push settling", 0)
                    time.sleep(15)
            if (not REPO_NAME.fullmatch(self.repo)
                    or (number is not None and not re.fullmatch(r"[1-9][0-9]*", number))
                    or (self.branch is not None and not valid_branch_ref(self.branch))):
                self.incomplete("invalid scan scope")
            elif number is not None:
                self.pending[number] = 0
            elif self.branch is not None:
                owner = self.repo.split("/", 1)[0]
                pulls = f"repos/{self.repo}/pulls?state=open"
                head = quote(f"{owner}:{self.branch}", safe="")
                self.discover(f"{pulls}&head={head}&per_page=100", "head discovery")
                self.discover(f"{pulls}&base={quote(self.branch, safe='')}&per_page=100", "base discovery")
            else:
                self.discover(f"repos/{self.repo}/pulls?state=open&per_page=100")
            for attempt in range(6):
                for candidate in list(self.pending):
                    if self.poll(candidate):
                        del self.pending[candidate]
                if not self.pending or attempt == 5:
                    break
                if self.remaining() <= 5:
                    self.incomplete("deadline too close for another polling round")
                    break
                time.sleep(5)
            for candidate in self.pending:
                self.incomplete("PR read or mergeability", candidate)
        except subprocess.TimeoutExpired:
            self.incomplete("deadline exhausted")
            for candidate in self.pending:
                self.incomplete("unfinished check", candidate)
        if self.failed:
            print("::error::Retry via Actions → SDD conflicts → Run workflow on the default branch.")
            return 1
        return 0


def cmd_conflict(repo: str, args: argparse.Namespace) -> int:
    return ConflictScan(repo, args.branch).run(args.number)


# --- Older review automation (`harness`) ---------------------------------------

# Workflows that pull request events run from the pull request's merge commit.
# GitHub rebuilds it when the pull request's head changes, but not reliably when
# the base branch moves (#63 kept a five-hour-old one through two merges), so a
# change to one of them may reach a pull request only after its branch is
# updated. The check reads the actual merge commit, so a rebuilt one counts. (SDD gates takes its scripts from the default
# branch, so its fixes reach every pull request at once.)
HARNESS_WORKFLOWS = (
    ".github/workflows/sdd-review-triage.lock.yml",
    ".github/workflows/sdd-spec-review.lock.yml",
    ".github/workflows/sdd-triage-sweep.yml",
)


def copilot_working(events: list[dict]) -> bool:
    """Whether a Copilot cloud agent session on the pull request is still running."""
    started = latest(events, lambda e: e.get("event") == "copilot_work_started")
    finished = latest(events, lambda e: (e.get("event") or "").startswith("copilot_work_finished"))
    return bool(started) and started > finished


def harness_body(people: list[str], base: str, changes: list[str], working: bool) -> str:
    commits = ", ".join(f"`{sha[:7]}`" for sha in changes)
    lines = [f"🔔 {mention_line(people)}: this pull request still runs an older copy of the review automation. "
             "GitHub runs review triage, the spec-conformance review, and the triage sweep's review waiter from the "
             f"pull request's merge commit, which does not include {commits} from `{base}`, so they can follow outdated "
             "rules until the branch is updated."]
    if working:
        lines += [f"Copilot is still working on this pull request, so don't push to its branch now. Comment "
                  f"`@copilot merge {base} into this branch` instead, or add it to your next answer."]
    else:
        lines += [f"Select **Update branch** on the pull request, or merge `{base}` into the branch."]
    return "\n".join([*lines, "", *(marker("harness", sha=sha) for sha in changes)])


def compare_status(repo: str, base: str, head: str) -> str:
    return gh_json(f"repos/{repo}/compare/{base}...{head}?per_page=1")["status"]


def latest_harness_changes(repo: str, base: str) -> list[str]:
    """Latest watched changes, omitting ancestors already covered by another watched change."""
    changes: dict[str, None] = {}
    for path in HARNESS_WORKFLOWS:
        commits = json.loads(gh("api", f"repos/{repo}/commits?sha={base}&path={path}&per_page=1") or "[]")
        if commits:
            changes[commits[0]["sha"]] = None
    # Commit dates do not imply ancestry. Diverged changes must both be checked.
    superseded = set()
    for first, second in combinations(changes, 2):
        status = compare_status(repo, first, second)
        if status == "ahead":
            superseded.add(first)
        elif status == "behind":
            superseded.add(second)
    return [sha for sha in changes if sha not in superseded]


def missing_harness_changes(repo: str, number: str, changes: list[str]) -> list[str] | None:
    """Which changes the pull request's merge commit lacks; None on a merge-ref HTTP 404."""
    try:
        merge = gh_json(f"repos/{repo}/git/ref/pull/{number}/merge")["object"]["sha"]
    except subprocess.CalledProcessError as err:
        if re.fullmatch(r"gh: [^\r\n]* \(HTTP 404\)", (err.stderr or "").strip()):
            return None
        raise
    return [sha for sha in changes if compare_status(repo, sha, merge) in ("behind", "diverged")]


def cmd_harness(repo: str, args: argparse.Namespace) -> int:
    """Ask once per harness change to update pull requests that still run an older copy of it."""
    base = gh_json(f"repos/{repo}").get("default_branch") or "main"
    changes = latest_harness_changes(repo, base)
    if not changes:
        print("No change to the review automation found.")
        return 0
    if args.number:
        numbers = [args.number]
    else:
        numbers = [str(p["number"]) for p in gh_list(f"repos/{repo}/pulls?state=open&base={base}&per_page=100")
                   if ((p.get("head") or {}).get("repo") or {}).get("full_name") == repo and not p.get("draft")]
    team, failed = None, []
    for number in numbers:
        try:
            pr = known_mergeability(repo, number)
            head = pr.get("head") or {}
            if (pr.get("state") != "open" or pr.get("draft") or (head.get("repo") or {}).get("full_name") != repo
                    or (pr.get("base") or {}).get("ref") != base):
                print(f"#{number}: not an open, ready pull request from this repository into {base}; skipped.")
                continue
            if pr.get("mergeable") is not True:
                # A conflict gets its own notice (conflict), and an unknown state is checked on the next push.
                print(f"#{number}: mergeability is {pr.get('mergeable_state') or 'unknown'}; skipped.")
                continue
            comments = gh_list(f"repos/{repo}/issues/{number}/comments?per_page=100")
            announced = {p.get("sha") for p in earlier(comments, "harness", "")}
            unannounced = [sha for sha in changes if clean(sha) not in announced]
            if not unannounced:
                print(f"#{number}: already asked to update for the latest changes.")
                continue
            missing = missing_harness_changes(repo, number, unannounced)
            if missing is None:
                print(f"#{number}: has no merge commit.")
                continue
            if not missing:
                print(f"#{number}: no new review automation changes to notify about.")
                continue
            working = (head.get("ref") or "").startswith("copilot/") and copilot_working(
                gh_list(f"repos/{repo}/issues/{number}/timeline?per_page=100"))
            team = load_maintainers() if team is None else team
            who = argparse.Namespace(issue=closing_issue(pr.get("body") or ""),
                                     requester=(pr.get("user") or {}).get("login", ""))
            people = unique_people([requester_of(repo, who), *team])
            if not people:
                print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
                return 0
            post(repo, number, harness_body(people, base, missing, working))
        except subprocess.CalledProcessError as err:
            print(f"::warning::Couldn't check or comment on #{number}: {(err.stderr or '').strip()}")
            failed.append(number)
            continue
        print(f"#{number}: asked {', '.join(people)} to update the branch for {', '.join(sha[:7] for sha in missing)}.")
    return 1 if failed else 0



def held_body(people: list[str], sha: str, runs: list[dict]) -> str:
    names = ", ".join(f"[{r.get('name') or r.get('id')}]({r.get('html_url')})" for r in runs)
    return "\n".join([
        f"🔔 {mention_line(people)}: GitHub holds the checks that review triage's push `{sha[:7]}` started "
        f"({names}) until someone with write access approves them, and the merge box counts only those runs.",
        "Select **Approve workflows to run** in the merge box. If it isn't offered, close and reopen the pull "
        "request, or push a commit, to start them again.", "", marker("held", head=sha)])


def unstarted_body(people: list[str], sha: str, docs: str) -> str:
    return "\n".join([
        f"🔔 {mention_line(people)}: review triage pushed `{sha[:7]}` with `GITHUB_TOKEN` because the "
        "`GH_AW_AGENT_TOKEN` secret isn't set, and that push started no pull request checks. The round's last job "
        "dispatches `CI` and `SDD gates` on it when it can (see its run), so their results show in the **Actions** "
        "tab, but the merge box counts only the pull request's own runs.",
        "Close and reopen the pull request, or push a commit, to start them. Set `GH_AW_AGENT_TOKEN` "
        f"([setup]({docs}docs/setup.md#secrets-for-the-agentic-workflows)) so triage's pushes start checks like "
        "a person's.", "", marker("held", head=sha)])


def _own_runs(repo: str, path: str) -> list[dict]:
    return [r for r in gh_json(path).get("workflow_runs", [])
            if ((r.get("head_repository") or {}).get("full_name") or "") == repo]


def cmd_held(repo: str, args: argparse.Namespace) -> int:
    """Mention people once per pushed commit whose pull request runs wait for approval, or, when triage
    pushed with GITHUB_TOKEN, never started."""
    pr = gh_json(f"repos/{repo}/pulls/{args.number}")
    if pr.get("state") != "open" or (pr.get("head") or {}).get("sha") != args.sha:
        print(f"#{args.number} isn't open at {args.sha[:7]} anymore; nothing to check.")
        return 0
    runs = _own_runs(repo, f"repos/{repo}/actions/runs?head_sha={args.sha}&event=pull_request"
                           "&status=action_required&per_page=100")
    unstarted = (not runs and args.agent_token == "false"
                 and not _own_runs(repo, f"repos/{repo}/actions/runs?head_sha={args.sha}&event=pull_request"
                                         "&per_page=100"))
    if not runs and not unstarted:
        print(f"No pull request run for {args.sha[:7]} waits for approval.")
        return 0
    comments = gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100")
    if clean(args.sha) in {p.get("head") for p in earlier(comments, "held", "")}:
        print(f"Already asked to approve the runs for {args.sha[:7]}.")
        return 0
    who = argparse.Namespace(issue=closing_issue(pr.get("body") or ""), requester=(pr.get("user") or {}).get("login", ""))
    people = unique_people([requester_of(repo, who), *load_maintainers()])
    if not people:
        print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
        return 0
    post(repo, args.number, unstarted_body(people, args.sha, docs_base(repo)) if unstarted
         else held_body(people, args.sha, runs))
    print(f"Asked {', '.join(people)} to " + (f"start the checks for {args.sha[:7]}." if unstarted
                                              else f"approve {len(runs)} held run(s) for {args.sha[:7]}."))
    return 0



def continue_stopped_body(people: list[str], reason: str, key: str) -> str:
    return "\n".join([
        f"🔔 {mention_line(people)}: automatic continuation stopped: {reason}.",
        "Check the latest session and the status block, then comment `@copilot continue` to go on. After a "
        "session that ticks tasks, automatic continuation picks up again until its cap.", "",
        marker("continue-stopped", key=key)])


def cmd_continue_stopped(repo: str, args: argparse.Namespace) -> int:
    """Mention people once per stop of automatic continuation."""
    pr = gh_json(f"repos/{repo}/pulls/{args.number}")
    if pr.get("state") != "open":
        print(f"#{args.number} isn't open; nothing to report.")
        return 0
    comments = gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100")
    if clean(args.key) in {p.get("key") for p in earlier(comments, "continue-stopped", "")}:
        print(f"Already reported this stop ({args.key}).")
        return 0
    who = argparse.Namespace(issue=closing_issue(pr.get("body") or ""), requester=(pr.get("user") or {}).get("login", ""))
    people = unique_people([requester_of(repo, who), *load_maintainers()])
    if not people:
        print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
        return 0
    post(repo, args.number, continue_stopped_body(people, args.reason, args.key))
    print(f"Told {', '.join(people)} that automatic continuation stopped ({args.key}).")
    return 0


REVIEW_LABEL = "needs-review"


def diverted_body(people: list[str], reviews: list[dict]) -> str:
    links = ", ".join(f"#{r['number']}" for r in reviews)
    return "\n".join([
        f"🔔 {mention_line(people)}: review triage's fixes weren't pushed to this branch. Threat detection "
        f"flagged the patch, so gh-aw opened {links} into this branch for a person to review instead.",
        "Replies from review triage that say `Applied in ...` describe changes that are only there, and the "
        "threads they answer stay open. Review the changes: merge the review pull request into this branch if "
        "they're right, or close it and answer the threads again with `triage:`.", "",
        *(marker("diverted", review=str(r["number"])) for r in reviews)])


def cmd_diverted(repo: str, args: argparse.Namespace) -> int:
    """Announce gh-aw's review pull requests into this pull request's branch once each."""
    pr = gh_json(f"repos/{repo}/pulls/{args.number}")
    head_ref = (pr.get("head") or {}).get("ref") or ""
    if pr.get("state") != "open" or not head_ref:
        print(f"#{args.number} isn't open; nothing to check.")
        return 0
    reviews = [p for p in gh_list(f"repos/{repo}/pulls?state=open&base={quote(head_ref, safe='')}&per_page=100")
               if (p.get("title") or "").startswith("[review] ")
               and any(label.get("name") == REVIEW_LABEL for label in p.get("labels") or [])]
    comments = gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100") if reviews else []
    announced = {p.get("review") for p in earlier(comments, "diverted", "")}
    new = [r for r in reviews if clean(str(r["number"])) not in announced]
    if not new:
        print("No new review pull request into this branch.")
        return 0
    who = argparse.Namespace(issue=closing_issue(pr.get("body") or ""), requester=(pr.get("user") or {}).get("login", ""))
    people = unique_people([requester_of(repo, who), *load_maintainers()])
    if not people:
        print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
        return 0
    post(repo, args.number, diverted_body(people, new))
    print(f"Told {', '.join(people)} about " + ", ".join(f"#{r['number']}" for r in new) + ".")
    return 0


TRIAGE_WORKFLOW = ".github/workflows/sdd-review-triage.md"
TRIAGE_ACCESS_DOC = "docs/setup.md#let-review-triage-run-your-checks-and-read-sources"
DENIED_COMMAND_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
DENIED_HOST_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?)+$")
# Commands to replace rather than allow: web access goes through web-fetch, and the sandbox has no GitHub token.
FETCH_COMMANDS = {"curl", "wget"}
NO_TOKEN_COMMANDS = {"gh"}
# Shell built-ins and file or text utilities. The CLI names them when it denies a compound command
# (`cd dir && ...`) or a cleanup step (#148). They aren't project checks, and triage has its own file
# tools, so the notice never suggests allowing them; the job log still lists them.
NOT_CHECKS = frozenset(
    "alias awk base64 basename cat cd chmod chown cmp column comm command cp cut date df diff dirname dirs du "
    "echo egrep env eval exec exit export false fgrep file find fold grep gunzip gzip head hexdump id kill less "
    "ln ls md5sum mkdir more mv nl nohup od paste popd printf ps pushd pwd read readlink realpath rev rg rm "
    "rmdir sed seq set sha1sum sha256sum sleep sort source stat strings tail tar tee test time timeout touch "
    "tr trap tree true type umask uname uniq unset unzip wait wc which whoami xargs xxd yes zip".split())


def denied_items(data: dict) -> tuple[list[str], list[str], list[str]]:
    """The valid command names to announce, the hosts, and the commands that aren't project checks
    (NOT_CHECKS), in order, at most 10 each."""
    commands = [c for c in data.get("commands") or [] if isinstance(c, str) and DENIED_COMMAND_RE.match(c)]
    hosts = [h for h in data.get("hosts") or [] if isinstance(h, str) and DENIED_HOST_RE.match(h)]
    commands = list(dict.fromkeys(commands))
    others = [c for c in commands if c in NOT_CHECKS]
    commands = [c for c in commands if c not in NOT_CHECKS]
    return commands[:10], list(dict.fromkeys(hosts))[:10], others[:10]


def denied_body(people: list[str], commands: list[str], hosts: list[str], docs: str) -> str:
    workflow = f"`{TRIAGE_WORKFLOW}`"
    lines = [f"🔔 {mention_line(people)}: review triage was denied something it tried in this round, because "
             "nobody can approve a command or URL in an unattended run. It escalates fixes it can't verify, so:"]
    for name in commands:
        if name in FETCH_COMMANDS:
            lines.append(f"- `{name}`: don't allow it; it can also send data. To let triage read web pages, add "
                         f"their hosts to `network.allowed` and uncomment `web-fetch:` in {workflow}.")
        elif name in NO_TOKEN_COMMANDS:
            lines.append(f"- `{name}`: don't allow it. The sandbox has no GitHub token; triage reads GitHub "
                         "through its own tools.")
        else:
            lines.append(f"- `{name}`: if it runs one of your project checks, add `\"{name}:*\"` to `tools.bash` in "
                         f"{workflow}. The Copilot CLI matches the command name only, so this allows any `{name}` "
                         "command, no more than `python3:*` already allows in the sandbox. If the check installs "
                         "packages, also add their ecosystem (for example `node` or `dotnet`) to `network.allowed`.")
    for host in hosts:
        lines.append(f"- A URL on `{host}`: if triage should check sources there, add `{host}` to "
                     f"`network.allowed` and uncomment `web-fetch:` in {workflow} (a GET-only tool). "
                     "Don't allow `curl` instead.")
    lines += [f"Then run `gh aw compile` and commit both workflow files ([how]({docs}{TRIAGE_ACCESS_DOC})).", "",
              *(marker("denied", command=c) for c in commands), *(marker("denied", host=h) for h in hosts)]
    return "\n".join(lines)


def cmd_denied(repo: str, args: argparse.Namespace) -> int:
    """Name the fix for each command or host review triage was denied, once per pull request."""
    try:
        with open(args.file, encoding="utf-8") as f:
            commands, hosts, others = denied_items(json.load(f))
    except (OSError, ValueError, AttributeError) as err:
        print(f"No readable denial scan ({err}); nothing to report.")
        return 0
    if others:
        print("Not announced, because they aren't project checks (shell built-ins and file or text utilities, "
              "usually part of a compound command): " + ", ".join(others) + ".")
    if not commands and not hosts:
        print("Review triage wasn't denied anything to announce.")
        return 0
    pr = gh_json(f"repos/{repo}/pulls/{args.number}")
    if pr.get("state") != "open":
        print(f"#{args.number} isn't open; nothing to report.")
        return 0
    comments = gh_list(f"repos/{repo}/issues/{args.number}/comments?per_page=100")
    prior = earlier(comments, "denied", "")
    commands = [c for c in commands if clean(c) not in {p.get("command") for p in prior}]
    hosts = [h for h in hosts if clean(h) not in {p.get("host") for p in prior}]
    if not commands and not hosts:
        print("Already reported every command and host triage was denied.")
        return 0
    who = argparse.Namespace(issue=closing_issue(pr.get("body") or ""), requester=(pr.get("user") or {}).get("login", ""))
    people = unique_people([requester_of(repo, who), *load_maintainers()])
    if not people:
        print("::warning::No one to notify: set the SDD_MAINTAINERS variable or list people in .github/CODEOWNERS.")
        return 0
    try:
        post(repo, args.number, denied_body(people, commands, hosts, docs_base(repo)))
    except subprocess.CalledProcessError as err:
        print(f"::error::Couldn't post the denial notice on #{args.number}: {api_failure(err)}")
        return 1
    print(f"Told {', '.join(people)} that triage was denied " + ", ".join([*commands, *hosts]) + ".")
    return 0


def main(argv: list[str] | None = None, *, verifier=None) -> int:
    """`verifier` is for isolated staged fixtures only; no argument, label or file selects it."""
    runner = os.environ.get("RUNNER_TEMP")
    here = Path(__file__).resolve().parent
    if runner and here == Path(runner).resolve() / "harness/tooling/ci":
        sys.dont_write_bytecode = True  # no cache may shadow the verified source
        if os.path.lexists(here / "__pycache__"):
            sys.exit("Extracted gate scripts do not match the trusted default branch")
        sys.path.insert(0, str(here))
        import sdd_gates  # only an old workflow's extracted harness: check it before loading other siblings

        sdd_gates.verify_harness()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    waiting = sub.add_parser("waiting")
    waiting.add_argument("--number", required=True)
    waiting.add_argument("--label", required=True)
    waiting.add_argument("--requester", default="")
    waiting.add_argument("--issue", default="")
    waiting.add_argument("--phase", default="")
    waiting.add_argument("--awaiting-human", action="store_true")
    waiting.add_argument("--round", default="", help="identifies the question round that's waiting")
    waiting.add_argument("--threads", default="", help="IDs of the escalated review threads, comma-separated")
    waiting.add_argument("--escalated", type=int, default=0)
    waiting.add_argument("--needs-info", action="store_true")
    waiting.add_argument("--assign", default="", choices=["", *AGENT_MODELS],
                         help="the intake found the issue ready: ask for Copilot with this custom agent")
    waiting.add_argument("--round-label", default="",
                         help="adding this label (the intake's ready label) also starts a new round")
    ready = sub.add_parser("ready")
    ready.add_argument("--number", required=True)
    ready.add_argument("--requester", default="")
    ready.add_argument("--issue", default="")
    conflict = sub.add_parser("conflict")
    scope = conflict.add_mutually_exclusive_group()
    scope.add_argument("--number", help="check only this pull request")
    scope.add_argument("--branch", help="check pull requests from or into this exact branch")
    harness = sub.add_parser("harness", help="ask to update pull requests that run an older review automation")
    harness.add_argument("--number", default="", help="check only this pull request")
    held = sub.add_parser("held", help="ask to approve the held pull request runs of review triage's push")
    held.add_argument("--number", required=True)
    held.add_argument("--sha", required=True, help="the commit review triage pushed")
    held.add_argument("--agent-token", choices=("true", "false"), default="true",
                      help="whether GH_AW_AGENT_TOKEN is set (false: triage pushed with GITHUB_TOKEN)")
    diverted = sub.add_parser("diverted", help="announce triage fixes that gh-aw diverted to a review pull request")
    diverted.add_argument("--number", required=True)
    denied = sub.add_parser("denied", help="name the fix for commands and URLs review triage was denied")
    denied.add_argument("--number", required=True)
    denied.add_argument("--file", required=True, help="the agent job's denial scan (JSON)")
    stopped = sub.add_parser("continue-stopped", help="say once that automatic continuation stopped")
    stopped.add_argument("--number", required=True)
    stopped.add_argument("--key", required=True, help="identifies this stop, for example cap-1 or stall-<run id>")
    stopped.add_argument("--reason", required=True)
    args = parser.parse_args(argv)
    if args.command == "conflict":
        return cmd_conflict(os.environ.get("GITHUB_REPOSITORY", ""), args)
    repo = os.environ["GITHUB_REPOSITORY"]
    commands = {"waiting": cmd_waiting, "ready": cmd_ready, "harness": cmd_harness,
                "held": cmd_held, "diverted": cmd_diverted, "denied": cmd_denied,
                "continue-stopped": cmd_continue_stopped}
    if args.command == "waiting":
        return cmd_waiting(repo, args, verifier)
    return commands[args.command](repo, args)


if __name__ == "__main__":
    sys.exit(main())

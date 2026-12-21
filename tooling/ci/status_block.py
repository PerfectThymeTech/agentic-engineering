#!/usr/bin/env python3
"""Generate or refresh an SDD pull request's owned metadata.

The block sits between `<!-- sdd-status:start -->` and `<!-- sdd-status:end -->`
in the pull request description, and it's what people read on GitHub Mobile.
Agents refresh it with /speckit-agentic-pr, but a cloud agent session can end
without doing so. Older descriptions only grant ownership of that block.
New feature PRs also mark a final issue reference so it can follow a suffix.

Usage: status_block.py --ledger-dir DIR (--number N [--preview] | --new feat|fix [--offline])
Environment: GH_TOKEN, GITHUB_REPOSITORY, optional GITHUB_SERVER_URL.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Callable, TextIO
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_continue  # noqa: E402  (tooling/ci, next to this script)
import notify  # noqa: E402
import sdd_gates  # noqa: E402

if TYPE_CHECKING:
    from readiness import Holds, ReadyHandoff, Start

GATES = Path(".specify/extensions/agentic/scripts/python/gates.py")
START, END = "<!-- sdd-status:start -->", "<!-- sdd-status:end -->"
HANDOFF_START, HANDOFF_END = "<!-- sdd-handoff:start -->", "<!-- sdd-handoff:end -->"
REFS = "<!-- sdd-refs -->"
TEMPLATE = Path(".github/pull_request_template.md")
BLOCK_RE = re.compile(r"^" + re.escape(START) + r"\r?\n.*?^" + re.escape(END) + r"(?=\r?$)", re.M | re.S)
FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)
QUESTION_RE = re.compile(r"## (Q\d+):[ \t]*(\S.*?)\s*")
QUESTION_FIELD_RE = re.compile(r"\*\*(Question|Recommended):\*\*(.*)", re.S)
APPROVAL_TOPICS = {"approval", "approval to implement", "implementation approval",
                   "do you approve the spec, plan, and tasks for implementation?"}
TEST_PATH = re.compile(r"(?:^|/)(?:tests?/|test_[^/]+$|[^/]+[._](?:test|spec)\.[^/]+$)", re.I)
QUESTION_ESCAPES = {ord(c): f"&#{ord(c)};" for c in r"\[]`@#/*_~"}
MAX_QUESTION_CHARS = 12000
PRIORITY_CHECKS = ("SDD gates", "Harness checks", "Project checks", "Dependency review")
MAX_CHECK_LINKS = 4
FEATURE_FILES = ["spec.md", "plan.md", "tasks.md", "gates.md", "questions.md"]
ASSESSMENT_FILES = ["intake.md", "research.md", "problem.md", "concept.md", "decision.md", "gates.md",
                    "questions.md"]
DRAFT_MAPPING_PATH = "tooling/repo/actions_latency.py"
DRAFT_MAPPING_REVISION = "179-validation-tiers-v1"
REGULAR_FILE_MODES = frozenset(("100644", "100755"))
CHECK_SNAPSHOT_OBSERVED_AT: dict[tuple[str, str, str], str] = {}


def open_questions(ledger_dir: Path) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Return the active gate and round with their (Qn, summary) pairs."""
    path = ledger_dir / "questions.md"
    if not path.exists():
        return {}, []
    text = path.read_text(encoding="utf-8")
    front = FRONT_RE.match(text)
    if not (front and re.search(r"^status:\s*open\s*$", front.group(1), re.M)):
        return {}, []
    metadata = dict(re.findall(r"^(gate|round):[ \t]*(\w+)[ \t]*$", front.group(1), re.M))
    presentation = re.search(r"^presentation_id:[ \t]*([A-Za-z0-9][A-Za-z0-9._:-]{0,127})[ \t]*$",
                             front.group(1), re.M)
    if presentation:
        metadata["presentation_id"] = presentation[1]
    # The template includes a sample question inside an HTML comment.
    markdown = re.sub(r"<!--.*?-->|<!--.*\Z", "", text[front.end():], flags=re.S)
    questions = []
    group = "ready"
    for section in re.split(r"(?=^#{1,2}[ \t])", markdown, flags=re.M):
        heading, _, body = section.partition("\n")
        if metadata.get("gate") in ("clarify", "analyze"):
            section_name = re.match(r"^## (Ready|Blocked|Settled|Superseded)\b", heading, re.I)
            if section_name:
                group = section_name[1].lower()
            if group == "blocked" and re.search(r"\bQ\d+\b", section):
                metadata["blocked"] = "true"
            if group != "ready":
                continue
        match = QUESTION_RE.fullmatch(heading)
        if not match:
            continue
        number, topic = match.groups()
        if metadata.get("gate") == "analyze" and topic.lower() in APPROVAL_TOPICS:
            metadata["approval"] = (metadata.get("approval", "") + " " + number).strip()
        fields = {}
        for paragraph in re.split(r"\n[ \t]*\n", body.strip()):
            field = QUESTION_FIELD_RE.match(paragraph)
            if field:
                name, value = field.groups()
                fields[name] = " ".join(line.strip() for line in value.splitlines()).strip()
        summary = fields.get("Question") or topic
        if fields.get("Recommended"):
            summary += f" (recommended: {fields['Recommended']})"
        # A question is text, not an issue command, mention or Markdown link.
        plain = html.escape(summary, quote=False).translate(QUESTION_ESCAPES)
        questions.append((number, plain))
    return metadata, questions


def decision_list(questions: list[tuple[str, str]], gate: str, url: str, approval: bool,
                  presentation_id: str = "") -> list[str]:
    lines = []
    size = 5 if gate == "clarify" else 10
    for index, (number, summary) in enumerate(questions):
        if len(questions) > size and index % size == 0:
            last = min(index + size, len(questions))
            label = f"{index + 1}–{last}" if last > index + 1 else str(last)
            lines += ["", f"**Ready {label}**", ""]
        lines.append(f"- **{number}**: {summary}")
    if len("\n".join(lines)) > MAX_QUESTION_CHARS:
        lines = [f"[Full approval question]({url})" if approval else
                 "The questions are too long to display here. See the complete record below."]
    if approval:
        return lines + ["", "Comment `@copilot approve` to start implementation or describe the requested changes."]
    lines += ["", f"[Full decision list]({url}) · Ready, blocked and settled choices with sources."]
    if questions:
        if presentation_id:
            example = ", ".join(f"{number}: <answer>" for number, _ in questions[:2])
            lines += ["", f"Answer in one pull request comment, for example `@copilot {presentation_id} {example}`. "
                      "You can name any ready items across groups."]
        else:
            lines += ["", "This list has no valid presentation ID. Ask `@copilot` to republish it before answering; "
                      "then you can name any ready items across groups."]
    return lines


def changed_paths(base: str, head: str) -> list[str] | None:
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base):
        print("Change scope unavailable: missing or invalid base revision.", file=sys.stderr)
        return None
    try:
        # Count both sides of a rename, including moves into the spec directory.
        paths = subprocess.check_output(["git", "diff", "--name-only", "-z", "--no-renames", f"{base}...{head}"],
                                        text=True, encoding="utf-8", errors="replace")
    except subprocess.CalledProcessError as error:
        print(f"Change scope unavailable: git diff exited {error.returncode}.", file=sys.stderr)
        return None
    return [path for path in paths.split("\0") if path]


def changed_path_metadata(base: str, head: str, path: str) -> tuple[str | None, str | None, str | None]:
    """Return trusted raw status and old/new modes for one complete diff path."""
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base):
        return None, None, None
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", head):
        return None, None, None
    try:
        raw = subprocess.check_output(
            ["git", "diff", "--raw", "--no-renames", f"{base}...{head}", "--", path],
            text=True, encoding="utf-8", errors="replace")
    except subprocess.CalledProcessError:
        return None, None, None
    match = re.fullmatch(
        r":([0-7]{6}) ([0-7]{6}) [0-9a-f]+ [0-9a-f]+ ([A-Z])\t(.+)\n?",
        raw.strip("\n"))
    if not match or match[4] != path:
        return None, None, None
    status_code = match[3]
    status = "modified" if status_code == "M" else {
        "A": "added", "D": "removed", "R": "renamed", "C": "copied", "T": "changed",
    }.get(status_code)
    return status, match[1], match[2]


def change_scope(ledger_dir: Path, paths: list[str] | None) -> str:
    if paths is None:
        return "unavailable"
    if not paths:
        return "No changed paths"
    other = [path for path in paths if not path.startswith(f"specs/{ledger_dir.name}/")]
    if not other:
        return f"Feature artifacts only ({len(paths)})"
    tests = sum(bool(TEST_PATH.search(path)) for path in other)
    artifacts = len(paths) - len(other)
    return (f"{artifacts} feature artifact{'s' if artifacts != 1 else ''} · "
            f"{tests} test path{'s' if tests != 1 else ''} · "
            f"{len(other) - tests} other path{'s' if len(other) - tests != 1 else ''}")


def classify_draft(
    repository: str | None, expected_repository: str, pull_request: int | None,
    draft_state: bool | None, base: str | None, head: str | None,
    changed_paths: list[str] | None, changed_paths_complete: bool,
    mapping_revision: str | None, change_status: str | None,
    old_file_mode: str | None, new_file_mode: str | None,
) -> dict[str, object]:
    """Return display-only advice for a trusted, complete draft change snapshot."""
    result: dict[str, object] = {
        "repository": repository,
        "pull_request": pull_request,
        "draft_state": draft_state,
        "base": base,
        "head": head,
        "changed_paths": changed_paths,
        "mapping_revision": mapping_revision,
        "change_status": change_status,
        "old_file_mode": old_file_mode,
        "new_file_mode": new_file_mode,
        "advice": "unavailable",
        "reason": "incomplete-input",
    }

    def finish(advice: str, reason: str) -> dict[str, object]:
        result["advice"] = advice
        result["reason"] = reason
        return result

    repo_pattern = r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
    revision_pattern = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"
    if (not isinstance(repository, str) or not re.fullmatch(repo_pattern, repository)
            or not isinstance(expected_repository, str) or repository != expected_repository
            or type(pull_request) is not int or pull_request <= 0
            or type(draft_state) is not bool or not isinstance(base, str)
            or not re.fullmatch(revision_pattern, base) or not isinstance(head, str)
            or not re.fullmatch(revision_pattern, head) or base == head):
        return finish("unavailable", "incomplete-input")
    if not draft_state:
        return finish("not-a-draft", "not-a-draft")
    if not isinstance(mapping_revision, str) or not mapping_revision:
        return finish("unavailable", "incomplete-input")
    if mapping_revision != DRAFT_MAPPING_REVISION:
        return finish("full-coverage", "unknown-mapping")
    if (changed_paths_complete is not True or not isinstance(changed_paths, list) or not changed_paths
            or any(not isinstance(path, str) or not path for path in changed_paths)
            or len(set(changed_paths)) != len(changed_paths)):
        return finish("unavailable", "incomplete-input")
    if len(changed_paths) != 1:
        return finish("full-coverage", "mixed-change")

    path = changed_paths[0]
    if path != DRAFT_MAPPING_PATH:
        shared_or_policy = path.startswith((".github/", ".specify/", "specs/",
                                        "tooling/ci/", "tooling/tests/"))
        reason = "shared-or-policy-path" if shared_or_policy else "unknown-path"
        return finish("full-coverage", reason)
    if change_status is None or not isinstance(change_status, str):
        return finish("full-coverage", "unknown-metadata")
    if change_status not in ("added", "modified", "removed", "renamed", "copied", "changed", "unchanged"):
        return finish("full-coverage", "unknown-metadata")
    if change_status != "modified":
        return finish("full-coverage", "not-content-modification")
    if not isinstance(old_file_mode, str) or not isinstance(new_file_mode, str):
        return finish("full-coverage", "unknown-metadata")
    if not re.fullmatch(r"[0-7]{6}", old_file_mode) or not re.fullmatch(r"[0-7]{6}", new_file_mode):
        return finish("full-coverage", "unknown-metadata")
    if old_file_mode not in REGULAR_FILE_MODES or new_file_mode not in REGULAR_FILE_MODES:
        return finish("full-coverage", "file-type-change")
    if old_file_mode != new_file_mode:
        return finish("full-coverage", "mode-change")
    return finish("focused-suggestion", "sole-mapped-path")


def render_draft_advice(result: dict[str, object] | None) -> str:
    """Render display-only draft advice without claiming validation authority."""
    if not isinstance(result, dict):
        return ""
    advice = result.get("advice")
    reason = result.get("reason")
    if advice not in ("focused-suggestion", "full-coverage", "unavailable", "not-a-draft"):
        advice = "unavailable"
    if not isinstance(reason, str) or not reason:
        reason = "incomplete-input"
    reason = html.escape(reason, quote=False)
    advice = html.escape(str(advice), quote=False)
    if advice == "not-a-draft":
        return ""
    return (f"**Advisory draft classification:** `{advice}` — {reason}. "
            "This is advice only; it does not select or suppress work and creates no check, "
            "readiness claim or validation evidence.")


def review_action(pr_url: str) -> str:
    unresolved = os.environ.get("UNRESOLVED_THREADS", "")
    escalated = os.environ.get("ESCALATED_THREADS", "")
    discussion = f"[review discussion]({pr_url})" if pr_url else "review discussion"
    if not (unresolved.isdecimal() and escalated.isdecimal()):
        return f"Reviewers: check the {discussion} (counts unavailable)"
    if int(escalated):
        return f"Maintainer: decide {escalated} escalated of {unresolved} unresolved · {discussion}"
    if int(unresolved):
        return f"Review triage: {unresolved} unresolved · {discussion}"
    return "Reviewers: review this revision"


def feature_summary(ledger_dir: Path, snapshot: dict, paths: list[str] | None, note: str, pr_url: str,
                    *, metadata: dict[str, str] | None = None, question_count: int = 0) -> str:
    phase = snapshot["phase"]
    if phase == "implement" and snapshot.get("implement") == "done":
        phase = "converge"
    stage = phase.capitalize()
    if phase in ("clarify", "analyze", "converge", "review"):
        unit = "pass" if phase in ("analyze", "converge") else "round"
        counter = "passes" if unit == "pass" else "rounds"
        count = snapshot.get(f"{phase}_{counter}", "0")
        # An analyze notification round can exceed the scan pass, so only rounds use it.
        if unit == "round" and metadata and metadata.get("gate") == phase:
            count = metadata.get("round", count)
        if str(count).isdecimal() and str(count) != "0":
            stage += f" · {unit} {count}"
    total = snapshot.get("tasks_total", 0)
    progress = f"{snapshot['tasks_done']}/{total}" if total else "No tasks listed"
    if question_count and metadata and metadata.get("gate") in ("clarify", "analyze") \
            and not metadata.get("presentation_id"):
        action = "Ask agent to republish the decision list"
    elif question_count:
        action = f"Answer {question_count} open question" + ("s" if question_count != 1 else "")
    elif phase == "approval" and not (metadata and metadata.get("blocked")):
        action = "Maintainer: approve or request changes"
    elif snapshot.get("awaiting") == "human":
        action = "Maintainer: see the open decision"
    elif phase == "review":
        action = review_action(pr_url)
    elif note.startswith(auto_continue.CONTINUES_MARK):
        action = "Agent continues automatically"
    elif snapshot.get("paused") or note.startswith("⏹️"):
        action = "Comment `@copilot continue`"
    else:
        action = "Agent continues the current stage"

    rows = [("Stage", stage), ("Tasks", progress), ("Next", action), ("Changes", change_scope(ledger_dir, paths))]
    lines = ["| Field | Status |", "| --- | --- |"]
    for label, value in rows:
        # Keep literal separators in the cell without escaping links or inline commands.
        cell = " ".join(value.splitlines()).replace("\\", "&#92;").replace("|", "&#124;")
        lines.append(f"| **{label}** | {cell} |")
    return "\n".join(lines)


def check_evidence(server: str, repo: str, head: str, *, offline: bool = False) -> str:
    """Show current-revision check runs without asserting required coverage."""
    base = f"{server}/{repo}"
    revision_link = f"Revision: [`{head[:7]}`]({base}/commit/{head})"
    snapshot_key = (server, repo, head)
    observed_at = CHECK_SNAPSHOT_OBSERVED_AT.setdefault(
        snapshot_key, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    metadata: dict[str, tuple[str, str, str, str, str, str]] = {}

    def render(label: str, links: dict[str, tuple[int, str, str, str]] | None = None,
               partial: bool = False) -> str:
        links = links or {}
        names = [name for name in PRIORITY_CHECKS if name in links]
        names.extend(sorted(links.keys() - set(PRIORITY_CHECKS)))
        shown = names[:MAX_CHECK_LINKS]
        if len(shown) != len(names):
            partial = True
        if partial:
            label = "Checks (partial)" if label == "Checks" else f"{label} (partial)"
        summary = f"{revision_link} · Snapshot (UTC {observed_at}) · {label}"
        if shown:
            summary += ": " + " · ".join(
                f"[{name}]({links[name][1]}) ({links[name][3]})" for name in shown)
        summary += " · Coverage: unavailable from check-run metadata"
        summary += " · **Still required:** verify full remote CI"
        if not shown:
            return summary
        details = ["<details>", "<summary>Check details</summary>", ""]
        details += ["| Check | Check head | Tested revision | Environment | Tree/base | Workflow run | Attempt | Status | Outcome | Evidence |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name in shown:
            identifier, _, status, outcome = links[name]
            evidence = f"#{identifier}" if identifier else "link in summary"
            check_head, tested_revision, environment, tree_base, workflow_run, attempt = metadata.get(
                name, ("unavailable", "unavailable", "unavailable", "unavailable", "unavailable", "unavailable"))
            details.append(
                f"| {name} | `{check_head}` | `{tested_revision}` | {environment} | `{tree_base}` | "
                f"{workflow_run} | {attempt} | {status} | {outcome} | {evidence} |")
        details += ["", "</details>"]
        return summary + "\n\n" + "\n".join(details)

    if offline:
        return render("Checks unavailable (offline)")
    try:
        page = json.loads(gh("api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"))
    except (FileNotFoundError, subprocess.CalledProcessError, json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"Check evidence unavailable: {type(error).__name__}.", file=sys.stderr)
        return render("Checks unavailable")
    runs = page.get("check_runs") if isinstance(page, dict) else None
    if not isinstance(runs, list):
        print("Check evidence unavailable: invalid check-run response.", file=sys.stderr)
        return render("Checks unavailable")
    if not runs:
        return render("Checks unavailable (no runs returned)")

    # Never use details_url: apps can send readers to arbitrary destinations.
    allowed = re.compile(re.escape(base) + rf"/(?:actions/runs/[0-9]+(?:/job/[0-9]+)?|runs/[0-9]+|"
                         rf"commit/{head}/checks/[0-9]+)", re.I)
    links: dict[str, tuple[int, str, str, str]] = {}
    for run in runs:
        if not isinstance(run, dict) or run.get("head_sha") != head:
            continue
        url, name = run.get("html_url"), run.get("name")
        if not isinstance(url, str) or not allowed.fullmatch(url):
            continue
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,39}", name):
            name = "Check " + url.rsplit("/", 1)[-1]
        # Several suites can report the same job. Prefer the newest check ID.
        identifier = run.get("id")
        identifier = identifier if type(identifier) is int and identifier > 0 else 0
        status = run.get("status")
        if status not in ("queued", "in_progress", "waiting", "requested", "pending", "completed"):
            status = "unavailable"
        conclusion = run.get("conclusion")
        if status == "completed" and conclusion in (
                "action_required", "cancelled", "failure", "neutral", "skipped", "stale", "success",
                "timed_out", "startup_failure"):
            outcome = conclusion
        elif status in ("queued", "in_progress", "waiting", "requested", "pending"):
            outcome = "pending"
        else:
            outcome = "unavailable"
        candidate = (identifier, url, status, outcome)
        if name not in links or candidate[0] > links[name][0]:
            links[name] = candidate
        check_head = run.get("head_sha")
        check_head = check_head if isinstance(check_head, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", check_head) else "unavailable"
        tested_revision = run.get("tested_revision")
        tested_revision = tested_revision if isinstance(tested_revision, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", tested_revision) else "unavailable"
        environment = run.get("environment")
        environment = environment if isinstance(environment, str) and environment else "unavailable"
        tree_base = run.get("tree_base")
        if not isinstance(tree_base, str):
            tree_base = "unavailable"
        workflow_match = re.search(r"/actions/runs/([0-9]+)", url)
        workflow_run = f"run {workflow_match[1]}" if workflow_match else "unavailable"
        attempt = run.get("attempt")
        if type(attempt) is not int or attempt < 1:
            attempt = run.get("attempt_number")
        attempt_value = str(attempt) if type(attempt) is int and attempt >= 1 else "unavailable"
        metadata[name] = (check_head, tested_revision, environment, tree_base, workflow_run, attempt_value)
    if not links:
        return render("Checks unavailable (no matching links)")
    partial = len(links) != len(runs) or page.get("total_count") != len(runs)
    return render("Checks", links, partial)


def render(status_md: str, ledger_dir: Path, blob_base: str, *, snapshot: dict | None = None,
           paths: list[str] | None = None, note: str = "", pr_url: str = "", evidence: str = "",
           legacy: bool = False, handoff: notify.Handoff | None = None,
           draft_advice: dict[str, object] | None = None) -> str:
    """The whole block, markers included. Links are absolute: relative links in a
    pull request description resolve against the pull request's page."""
    files = ASSESSMENT_FILES if (ledger_dir / "intake.md").exists() else FEATURE_FILES
    base = f"{blob_base}/{quote(ledger_dir.as_posix(), safe='/:')}"
    links = [f"[{name[:-3]}]({base}/{name})"
             for name in files if (ledger_dir / name).exists()]
    metadata, questions = open_questions(ledger_dir)
    lines = [START, "<!-- SDD gates rewrites this block from the ledger on every run. -->", "### SDD status", ""]
    feature = snapshot is not None and snapshot["kind"] == "sdd"
    gate = metadata.get("gate")
    approval_ids = metadata.get("approval", "").split()
    approval = (feature and snapshot["phase"] == "approval" and not metadata.get("blocked") and len(questions) == 1
                and approval_ids == [questions[0][0]])
    if feature and approval_ids and not approval:
        questions = [(number, text) for number, text in questions if number not in approval_ids]
    if feature:
        count = 0 if approval else len(questions)
        # The ledger's generic notice counts every Q heading, including approval.
        if gate in ("clarify", "analyze"):
            notice = re.search(r"^❓ \*\*(\d+) open question\(s\)\*\* .*$", status_md, re.M)
            if notice and notice[1] != str(count):
                status_md = status_md.replace(notice[0], "")
        lines.append(feature_summary(ledger_dir, snapshot, paths, note, pr_url,
                                     metadata=metadata, question_count=count))
        lines += ["", "<details open>", "<summary>Gate details</summary>", "", status_md.strip(), "", "</details>"]
        if evidence:
            lines += ["", evidence]
        advisory = render_draft_advice(draft_advice)
        if advisory:
            lines += ["", advisory]
    else:
        lines.append(status_md.strip())
    if links:
        lines += ["", "Artifacts: " + " · ".join(links)]
    if feature and gate in ("clarify", "analyze"):
        lines += [""] + decision_list(questions, gate, f"{base}/questions.md", approval,
                                      metadata.get("presentation_id", ""))
        if approval_ids and not approval:
            lines += ["", "Implementation approval must be requested separately after clean analysis."]
    elif questions:
        lines += [""] + [f"- **{number}**: {summary}" for number, summary in questions]
        lines += ["", "Answer in one pull request comment, for example `@copilot Q1: B, Q2: yes`."]
    if feature and legacy:
        title = html.escape(feature_title(ledger_dir, "feat"), quote=False).translate(QUESTION_ESCAPES)
        # Entities render literally inside a code span, so the escaped title stays outside one.
        lines += ["", f"**Squash preview** (advisory): {title} (use `fix` for a bug); "
                  f"end with `Refs #{snapshot['issue']}`."]
    block = "\n".join([*lines, END])
    return with_handoff(block, handoff) if feature and handoff else block


def continuation_note(repo: str, number: str, ledger_dir: Path, head_sha: str) -> str:
    """The status line about automatic continuation (SDD_AUTO_CONTINUE), or ''. It uses the triage
    sweep's own decision (auto_continue.decide) and trust rule, so it shows when continuation stopped."""
    mode = os.environ.get("SDD_AUTO_CONTINUE")
    # Without the blocklist (an older sdd-gates.yml), trust can't match the sweep's: keep manual guidance.
    if not auto_continue.enabled(mode) or "BLOCKED_USERS" not in os.environ:
        return ""
    read = lambda name: (ledger_dir / name).read_text(encoding="utf-8") if (ledger_dir / name).exists() else ""
    ledger = auto_continue.parse_ledger(read("gates.md"), read("tasks.md"), read("questions.md"))
    if auto_continue.waiting_reason(ledger):
        return ""
    pr = json.loads(gh("api", f"repos/{repo}/pulls/{number}"))
    if auto_continue.pr_skip_reason(repo, pr) or pr["head"].get("sha") != head_sha:
        return ""
    if auto_continue.ledger_dir(repo, int(number)) != ledger_dir.as_posix():
        return ""
    comments = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/issues/{number}/comments?per_page=100") or "[]")
    trusted = auto_continue.comment_trust(auto_continue.write_checker(repo, os.environ["BLOCKED_USERS"]))
    earlier = auto_continue.relays([c for page in comments for c in page], trusted)
    # Copilot's runs for the branch: needs `actions: read` (sdd-gates.yml).
    runs = auto_continue.branch_runs(repo, pr["head"]["ref"])
    decision = auto_continue.decide(ledger, runs, earlier, datetime.now(timezone.utc))
    return auto_continue.status_note(mode, ledger, earlier, decision)


def status_region(body: str) -> re.Match | None:
    if body.count(START) != 1 or body.count(END) != 1:
        return None
    return BLOCK_RE.search(body)


def replace_block(body: str, block: str) -> str | None:
    """The description with `block` in place of the current one, or None when it
    has no markers or already shows `block`."""
    region = status_region(body or "")
    if not region or region.group().replace("\r\n", "\n") == block:
        return None
    return body[:region.start()] + block + body[region.end():]


def gh(*args: str, input_text: str | None = None) -> str:
    # Binary stdin preserves the author's line endings even on Windows.
    return subprocess.run(["gh", *args], check=True, capture_output=True,
                          input=input_text.encode("utf-8") if input_text is not None else None).stdout.decode("utf-8")


def gate_status(ledger_dir: Path, *args: str) -> str:
    return subprocess.run([sys.executable, str(GATES), "status", "--feature-dir", str(ledger_dir), *args],
                          check=True, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout


def matches_issue(body: str, snapshot: dict) -> bool:
    issue = snapshot.get("issue", "")
    if not issue.isdecimal():
        return False
    authored = BLOCK_RE.sub("", body)
    closes = sdd_gates.closing_issues(authored)
    if snapshot["kind"] == "assess":
        # Cloud agent sessions append `Fixes #N` for the assessment's own issue; only other issues conflict.
        return closes <= {int(issue)} and int(issue) in sdd_gates.referenced_issues(authored)
    return closes == {int(issue)}


def revision(pr: dict) -> tuple:
    head, base = pr.get("head") or {}, pr.get("base") or {}
    return (pr.get("number"), pr.get("state"), pr.get("draft"), pr.get("labels"),
            pr.get("title"), pr.get("body"), pr.get("updated_at"),
            (head.get("repo") or {}).get("full_name"), head.get("sha"), base.get("sha"), base.get("ref"))


def with_handoff(body: str, item: notify.Handoff | None) -> str:
    """Change only the handoff at the front of the owned status, not the author's text or gate details."""
    region = status_region(body)
    if not region:
        raise ValueError("Missing status region")
    block = region.group()
    newline = "\r\n" if "\r\n" in block else "\n"
    heading = "### SDD status" + newline * 2
    before, separator, rest = block.partition(heading)
    if not separator or heading in rest:
        raise ValueError("Ambiguous status heading")
    if HANDOFF_START in body or HANDOFF_END in body:
        if (body.count(HANDOFF_START) != 1 or body.count(HANDOFF_END) != 1
                or not rest.startswith(HANDOFF_START + newline) or HANDOFF_END + newline * 2 not in rest):
            raise ValueError("Ambiguous handoff region")
        rest = rest.split(HANDOFF_END + newline * 2, 1)[1]
    if item:
        notice = notify.handoff_body(item).replace("\n", newline)
        rest = newline.join((HANDOFF_START, notice, HANDOFF_END, "", rest))
    return body[:region.start()] + before + heading + rest + body[region.end():]


def start_notice(event: ReadyHandoff, starts: tuple[Start, ...]) -> notify.Handoff:
    if tuple(row.kind for row in starts) != ("code", "spec", "validation"):
        raise ValueError("Missing independent handoff rows")
    base = f"https://github.com/{event.repo}"
    rows = []
    for row in starts:
        links = []
        for proof in row.proofs:
            if proof.handoff != event:
                raise ValueError("Stale execution evidence")
            if proof.review_id:
                links.append(f"{base}/pull/{event.number}#pullrequestreview-{proof.review_id}")
            else:
                links.extend(f"{base}/actions/runs/{proof.run_id}/job/{job}" for job in proof.jobs)
        rows.append(notify.StartRow(row.state, tuple(links)))
    return notify.Handoff(event.head, event.round_id, "ready", "ready", event.event.id, tuple(rows))


def current_handoff(item: notify.Handoff, holds: Holds) -> notify.Handoff:
    if holds.round_id != item.round_id:
        raise ValueError("Draft round changed")
    if item.ready_event and (not holds.ready_event or holds.ready_event.id != item.ready_event or not holds.clear):
        raise ValueError("Ready event changed")
    if item.actual == "draft" and item.kind not in ("disputed", "record", "uncertain"):
        if holds.return_held:
            return item._replace(kind="return", scripts=())
        if holds.label_held:
            return item._replace(kind="hold", scripts=())
    return item


def publish_handoff(item: notify.Handoff, *, repo: str, issue: str, pr: dict,
                    read_pr: Callable[[], dict], read_holds: Callable[[dict], Holds],
                    patch_body: Callable[[str], None], notice: Callable[[str, str], None],
                    summary: TextIO | None = None) -> bool:
    """Publish from the trusted sweep without running the PR's ledger or rewriting its summary."""
    text = notify.handoff_body(item)
    try:
        body = pr["body"]
        if (pr["state"] != "open" or pr["head"]["repo"]["full_name"] != repo
                or pr["head"]["sha"] != item.head or item.actual not in ("ready", "draft")
                or pr["draft"] is not (item.actual == "draft")
                or not matches_issue(body, {"kind": "sdd", "issue": issue})):
            raise ValueError("Not a current same-repository handoff")
        item = current_handoff(item, read_holds(pr))
        text = notify.handoff_body(item)
        updated = with_handoff(body, item)
        if revision(read_pr()) != revision(pr):
            raise ValueError("Concurrent PR change")
        if updated != body:
            patch_body(updated)
            live = read_pr()
            expected = {**pr, "body": updated, "updated_at": live.get("updated_at")}
            if revision(live) != revision(expected):
                raise ValueError("Handoff changed while publishing")
        else:
            live = pr
        current = current_handoff(item, read_holds(live))
        if current != item:
            text = notify.handoff_body(current)
            raise ValueError("Hold changed before notice")
        notice(item.round_id, text)
        return True
    except notify.REVIEW_READ_ERRORS:
        if summary is not None:
            print(text, file=summary)
        elif path := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(path, "a", encoding="utf-8") as output:
                print(text, file=output)
        else:
            print(text)
        return False


def tracked_notice(repo: str, pr: dict) -> notify.Handoff | None:
    """Read the bot-owned notice, not a potentially edited copy in the PR description."""
    import readiness_github
    import triage_sweep

    api = readiness_github.GitHub(repo, triage_sweep.gh_text, triage_sweep, timeout=30,
                                  blocked_users=os.environ.get("BLOCKED_USERS", ""))
    store = readiness_github.ReadinessStore(api, pr["base"]["repo"]["id"], pr["number"])
    state = store.existing()
    holds = readiness_github.read_holds(api, pr)
    if not state:
        return None
    item = notify.saved_handoff(state.notices.get(holds.round_id, ""), pr["head"]["sha"],
                                holds.round_id, pr["draft"])
    if item:
        if item.starts and any(not link.startswith(f"https://github.com/{repo}/")
                               for row in item.starts for link in row.links):
            return None
        # Manual-recovery notices exist because of an unresolved attempt; only other claims need an undisputed record.
        if item.kind not in ("disputed", "uncertain"):
            state.require_undisputed(item.head)
        if item.kind == "hold" and holds.clear:
            return None
        return current_handoff(item, holds)
    return None


def feature_title(ledger_dir: Path, kind: str) -> str:
    slug = re.sub(r"^(?:\d{8}-\d{6}|\d+)-", "", ledger_dir.name)
    scope = re.sub(r"[^a-z0-9]+", "-", slug.lower())[:64].strip("-") or "sdd"
    spec = ledger_dir / "spec.md"
    text = spec.read_text(encoding="utf-8") if spec.is_file() else ""
    heading = re.search(r"^#[ \t]+(.+)$", text, re.M)
    description = re.sub(r"^Feature Specification:\s*", "", heading[1], flags=re.I) if heading else ""
    description = re.sub(r"^\[(?:#\d+|Feature|Bug)\]:?\s*", "", description, flags=re.I)
    description = " ".join(description.split()) or scope.replace("-", " ")
    return f"{kind}({scope}): {description}"[:256].rstrip()


def new_body(issue: str, block: str) -> str:
    template = TEMPLATE.read_text(encoding="utf-8") if TEMPLATE.exists() else "## Summary"
    template = re.sub(r"\ACloses #[ \t]*(?:\n|$)", "", template).strip()
    if START in template or END in template:
        if not status_region(template):
            raise ValueError("ambiguous status markers in the PR template")
        template = replace_block(template, block) or template
    else:
        template += "\n\n" + block
    if REFS in template or sdd_gates.closing_issues(template):
        raise ValueError("conflicting issue metadata in the PR template")
    return f"Closes #{issue}\n\n{template}\n\n{REFS}\nRefs #{issue}"


def move_footer(body: str, issue: str) -> str:
    """Only a separately marked, exact reference after the status block belongs to us."""
    footer = re.search(rf"^{re.escape(REFS)}(\r?\n)Refs #{issue}(?=\r?$)", body, re.M)
    if (body.count(REFS) != 1 or not footer or footer.start() < body.index(END)
            or body.splitlines()[0] != f"Closes #{issue}"):
        raise ValueError("ambiguous managed issue reference")
    suffix = body[footer.end():]
    if not suffix.strip():
        return body
    before, separator = body[:footer.start()], footer[1] * 2
    if before.endswith(separator) and suffix.startswith(separator):
        before = before[:-len(separator)]
    return before + suffix + separator + footer[0]


def build_block(ledger_dir: Path, snapshot: dict, repo: str, head_sha: str, base_sha: str, *,
                number: str = "", legacy: bool = False, offline: bool = False,
                handoff: notify.Handoff | None = None,
                draft_advice: dict[str, object] | None = None) -> str:
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    note = continuation_note(repo, number, ledger_dir, head_sha) if number else ""
    status_md = auto_continue.apply_note(gate_status(ledger_dir), note)
    paths, evidence = None, ""
    if snapshot["kind"] == "sdd":
        paths = changed_paths(base_sha, head_sha)
        evidence = check_evidence(server, repo, head_sha, offline=offline)
    block = render(status_md, ledger_dir, f"{server}/{repo}/blob/{head_sha}", snapshot=snapshot,
                   paths=paths, note=note, pr_url=f"{server}/{repo}/pull/{number}" if number else "",
                   evidence=evidence, legacy=legacy, handoff=handoff, draft_advice=draft_advice)
    if not status_region(block) or REFS in block or sdd_gates.closing_issues(block):
        raise ValueError("the generated block contains conflicting metadata")
    return block


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--number")
    target.add_argument("--new", choices=("feat", "fix"), help="Print a new feature proposal as JSON; never write.")
    parser.add_argument("--preview", action="store_true", help="Print refreshed title and body as JSON without editing.")
    parser.add_argument("--offline", action="store_true", help="Skip GitHub reads for --new.")
    parser.add_argument("--ledger-dir", required=True)
    args = parser.parse_args(argv)
    if args.offline and not args.new:
        parser.error("--offline requires --new")
    if args.number is not None and not re.fullmatch(r"[1-9][0-9]*", args.number):
        parser.error("--number must be a positive PR number")
    repo = os.environ["GITHUB_REPOSITORY"]
    ledger_dir = Path(args.ledger_dir)
    head_sha = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"],
                                       text=True, encoding="utf-8").strip()
    if args.new:
        snapshot = json.loads(gate_status(ledger_dir, "--format", "json"))
        if snapshot["kind"] != "sdd" or not snapshot["issue"].isdecimal():
            parser.error("--new requires an issue-linked feature ledger")
        base_sha = os.environ.get("BASE_SHA") or subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "origin/HEAD"], capture_output=True, text=True).stdout.strip()
        try:
            block = build_block(ledger_dir, snapshot, repo, head_sha, base_sha, offline=args.offline)
            body = new_body(snapshot["issue"], block)
        except ValueError as error:
            parser.error(str(error))
        print(json.dumps({"title": feature_title(ledger_dir, args.new), "body": body}))
        return 0
    endpoint = f"repos/{repo}/pulls/{args.number}"
    pr = json.loads(gh("api", endpoint))
    head = pr.get("head") or {}
    if head.get("sha") != head_sha:
        print(f"Skipping status refresh for #{args.number}: the pull request head changed.")
        return 0
    if pr.get("state") != "open" or (head.get("repo") or {}).get("full_name") != repo:
        print(f"Skipping #{args.number}: not an open pull request in this repository.")
        return 0
    body = pr.get("body") or ""
    snapshot = json.loads(gate_status(ledger_dir, "--format", "json"))
    if not status_region(body) or not matches_issue(body, snapshot):
        print(f"Skipping #{args.number}: missing or ambiguous status markers or issue association.")
        return 0
    managed = snapshot["kind"] == "sdd" and REFS in body
    handoff = None
    if snapshot["kind"] == "sdd" and any(
            isinstance(label, dict) and str(label.get("name")).casefold() == "sdd:ready-tracked"
            for label in pr.get("labels") or []):
        try:
            handoff = tracked_notice(repo, pr)
        except notify.REVIEW_READ_ERRORS:
            print("Current handoff unavailable; omitting unverified observations.", file=sys.stderr)
    try:
        if snapshot["kind"] == "sdd" and (HANDOFF_START in body or HANDOFF_END in body):
            with_handoff(body, None)  # Reject ambiguous ownership before replacing the outer region.
        proposal = move_footer(body, snapshot["issue"]) if managed else body
        draft_advice = None
        if snapshot["kind"] == "sdd":
            paths = changed_paths(pr["base"].get("sha", ""), head_sha)
            change_status = old_mode = new_mode = None
            if paths is not None and len(paths) == 1:
                change_status, old_mode, new_mode = changed_path_metadata(
                    pr["base"].get("sha", ""), head_sha, paths[0])
            draft_advice = classify_draft(
                repo, repo, int(args.number), pr.get("draft"),
                pr["base"].get("sha", ""), head_sha, paths, paths is not None,
                DRAFT_MAPPING_REVISION, change_status, old_mode, new_mode)
        block = build_block(ledger_dir, snapshot, repo, head_sha, pr["base"].get("sha", ""),
                            number=args.number, legacy=not managed, handoff=handoff,
                            draft_advice=draft_advice)
    except ValueError as error:
        print(f"Skipping #{args.number}: {error}.", file=sys.stderr)
        return 0
    updated = replace_block(proposal, block) or proposal
    if updated == body and not args.preview:
        print("The status block is current.")
        return 0
    # GitHub's PR edit API has no expected-body parameter. Recheck immediately
    # before publishing; never replay an old proposal over a detected edit.
    if revision(json.loads(gh("api", endpoint))) != revision(pr):
        print(f"Skipping #{args.number}: the pull request changed during refresh.")
        return 0
    if args.preview:
        print(json.dumps({"title": pr["title"], "body": updated}))
        return 0
    gh("api", "--method", "PATCH", endpoint, "-F", "body=@-", input_text=updated)
    print(f"Refreshed the status block of #{args.number} from {ledger_dir.as_posix()}/gates.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
